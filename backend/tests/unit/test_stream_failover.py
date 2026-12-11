"""The chat STREAM's failover — the turn's own request open walks the resolved chain (R3).

`_stream_llm_response` opens its OWN LLM request rather than going through the pipeline executor, so
the service-capability arc's phase 3 extended the chain to that open: a provider that REFUSES while
the attempt is opening (a dead endpoint, a model it does not serve, a rejected key) is failed over to
the next candidate. Once a chunk has arrived there is nothing to fail over — the user has read text —
which is why the walk covers the open and nothing else.

What these tests hold still:

* the answer arrives from the BACKUP, and the backup's request is built for THAT provider: the model
  string through the router's one mapping and the CANDIDATE's own `endpoint` (never the primary's
  endpoint or credentials);
* `fallback_enabled` keeps its meaning — OFF = the primary only, fail visibly;
* with no resolver reading on the context, the turn's request is the single attempt, exactly as
  before the arc (the pre-R3 behaviour every other caller still relies on).

Discriminators: each test fails when its behaviour is reverted.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.domain.providers.capabilities import SOURCE_AGENT, ServiceCandidate


def _chunk(content: str = ""):
    """One stream chunk, shaped like litellm's (`choices[0].delta`)."""
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                delta=SimpleNamespace(
                    content=content, tool_calls=None, reasoning="", reasoning_content=""
                )
            )
        ],
        usage=None,
    )


class _Stream:
    """A minimal async stream: yields the chunks it was handed."""

    def __init__(self, chunks):
        self._chunks = list(chunks)
        self._it = iter(self._chunks)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


class _Logger:
    """Every `log_*` method is inert."""

    def __getattr__(self, name):
        return lambda *a, **k: None


class _Service:
    def _estimate_tokens(self, s):
        return len(s or "") // 4

    async def _log_usage(self, **k):
        pass


def _context(*, candidates=None, fallback_enabled: bool = False):
    """A chat context with the fields the streamer touches."""
    return SimpleNamespace(
        session_id=195,
        session=SimpleNamespace(id=195, title="t"),
        agent=SimpleNamespace(
            name="Lois", description="", workspace_key="lois", fallback_enabled=fallback_enabled
        ),
        agent_id=56,
        agent_name="Lois",
        model="openrouter/zz-refused-model",
        provider="openrouter",
        messages=[{"role": "user", "content": "hi"}],
        messages_count=1,
        messages_preview="hi",
        tools=[],
        tools_count=0,
        parameters={},
        request_params={},
        llm_tools=None,
        api_base=None,
        api_key=None,
        candidates=candidates,
        tool_call_tracker=None,
        turn_state=None,
    )


def _chain(*specs, endpoints=None):
    """The chain a resolution would hand over. `endpoints` mirrors what the resolver fills from the
    rows it read (2026-10-12, stage 2) — a candidate carries its own address."""
    return tuple(
        ServiceCandidate(
            ordinal=index,
            provider=provider,
            model=model,
            endpoint=(endpoints or {}).get(provider),
            source=SOURCE_AGENT,
        )
        for index, (provider, model) in enumerate(specs)
    )


@pytest.mark.anyio
async def test_the_stream_open_fails_over_to_the_backup(monkeypatch):
    """The primary REFUSES at the open → the backup answers, with ITS model string and endpoint."""
    from app.api.v1.chat import llm_utils, router as mod

    calls: list[dict] = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise RuntimeError("zz-refused-model is not a valid model ID")
        return _Stream([_chunk("hello from the local backup")])

    monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

    context = _context(
        fallback_enabled=True,
        candidates=_chain(
            ("openrouter", "zz-refused-model"),
            ("llama", "local-model"),
            endpoints={"llama": "http://127.0.0.1:8080/v1"},
        ),
    )
    holder: dict = {"result": None}

    chunks = [
        c
        async for c in mod._stream_llm_response(
            {"messages": [], "model": "openrouter/zz-refused-model"},
            context,
            _Logger(),
            0.0,
            _Service(),
            holder,
        )
    ]

    assert len(calls) == 2, "one attempt per candidate"
    # the backup's request is built for the BACKUP: alias-mapped model + its own api_base + the
    # keyless placeholder the openai adapter needs
    assert calls[1]["model"] == "openai/local-model"
    assert calls[1]["api_base"] == "http://127.0.0.1:8080/v1"
    assert calls[1]["api_key"] == "local-llama"
    # the answer the user sees came from the backup
    assert chunks, "the backup's content was streamed to the user"
    assert holder["result"] is not None
    assert "hello from the local backup" in holder["result"].accumulated_content


@pytest.mark.anyio
async def test_the_failed_over_request_never_keeps_the_primarys_credentials(monkeypatch):
    """A backup on another provider must not be handed the primary's api_base / key / headers."""
    from app.api.v1.chat import llm_utils, router as mod

    calls: list[dict] = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise RuntimeError("refused")
        return _Stream([_chunk("ok")])

    monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

    context = _context(
        fallback_enabled=True,
        candidates=_chain(("openrouter", "zz-refused-model"), ("deepseek", "zz-backup")),
    )
    request = {
        "messages": [],
        "model": "openrouter/zz-refused-model",
        "api_base": "https://openrouter.ai/api/v1",
        "api_key": "PRIMARY-KEY",
        "extra_headers": {"Authorization": "Bearer PRIMARY-KEY"},
    }

    await mod._open_stream_with_failover(request, context, path="default")

    backup = calls[1]
    assert backup["model"] == "deepseek/zz-backup"
    assert "api_base" not in backup, "the primary's endpoint must not ride along"
    assert backup.get("api_key") != "PRIMARY-KEY"
    assert "extra_headers" not in backup, "the primary's auth header must not ride along"


@pytest.mark.anyio
async def test_the_open_does_not_fail_over_without_the_flag(monkeypatch):
    """`fallback_enabled=False` → the primary's error surfaces, and nothing else is attempted."""
    from app.api.v1.chat import llm_utils, router as mod

    calls: list[dict] = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        raise RuntimeError("refused")

    monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

    context = _context(
        fallback_enabled=False,
        candidates=_chain(("openrouter", "zz-refused-model"), ("llama", "local-model")),
    )

    with pytest.raises(RuntimeError, match="refused"):
        await mod._open_stream_with_failover(
            {"messages": [], "model": "openrouter/zz-refused-model"}, context, path="default"
        )

    assert len(calls) == 1, "the chain is not walked when the agent has not opted in"


@pytest.mark.anyio
async def test_no_resolver_reading_means_the_request_is_the_single_attempt(monkeypatch):
    """No chain on the context → one attempt, riding the request the turn already built."""
    from app.api.v1.chat import llm_utils, router as mod

    calls: list[dict] = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        return _Stream([_chunk("ok")])

    monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

    context = _context(candidates=None)
    request = {"messages": [], "model": "openrouter/zz-refused-model", "api_key": "its-own-key"}

    await mod._open_stream_with_failover(request, context, path="default")

    assert len(calls) == 1
    assert calls[0]["model"] == "openrouter/zz-refused-model"
    assert calls[0]["api_key"] == "its-own-key"


@pytest.mark.anyio
async def test_the_open_names_the_ROW_each_attempt_is_made_against(monkeypatch):
    """THE BRIDGE'S CARRIER (the availability bridge's third seam): the walk knows which candidate it
    is opening, and the bridge needs that row to name the service a failed call belongs to.

    Pinned because a call site that stops passing it leaves the provider half of the bridge complete,
    tested and INERT — the failure mode the wiring exists to avoid. Note the SECOND half: the request
    the turn already built carries no row of its own, so the walk must supply it per attempt.
    """
    from app.api.v1.chat import llm_utils, router as mod

    calls: list[dict] = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise RuntimeError("refused")
        return _Stream([_chunk("ok")])

    monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

    context = _context(
        fallback_enabled=True,
        candidates=_chain(("openrouter", "zz-refused-model"), ("llama", "local-model")),
    )

    await mod._open_stream_with_failover(
        {"messages": [], "model": "openrouter/zz-refused-model"}, context, path="default"
    )

    assert [call["provider"] for call in calls] == ["openrouter", "llama"], "each attempt names ITS row"


class _LazyStream(_Stream):
    """litellm's stream as it really behaves: the request is issued on the FIRST READ.

    Measured 2026-12-08 (`todo/master.md`, *A 429 ON THE PRIMARY KILLS THE TURN*): the provider's
    429 arrived while the consumer iterated, NOT at the open — so the chain had already returned a
    winner and nothing failed over. `fail_with` is raised once, on the first `__anext__`.
    """

    def __init__(self, chunks, fail_with: BaseException | None = None):
        super().__init__(chunks)
        self._fail_with = fail_with

    async def __anext__(self):
        if self._fail_with is not None:
            exc, self._fail_with = self._fail_with, None
            raise exc
        return await super().__anext__()


def _rate_limited() -> Exception:
    """The error a provider returns on a 429 — litellm's own class, which the wrapper retries."""
    from litellm.exceptions import RateLimitError

    return RateLimitError(
        message="429 rate-limited upstream", llm_provider="openrouter", model="zz-refused-model"
    )


@pytest.mark.anyio
async def test_a_429_on_the_FIRST_READ_is_retried(monkeypatch):
    """The wrapper's promise, for a stream: a streamed 429 is retried like a non-streamed one.

    The module's docstring says rate limits are retried "regardless of whether the underlying call
    is streaming or non-streaming" — measured false, because the stream was never read inside the
    attempt loop. This is the wrapper's half of the fix; the chain's half is the test below.
    """
    from app.api.v1.chat import llm_utils

    calls: list[dict] = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            return _LazyStream([], fail_with=_rate_limited())
        return _LazyStream([_chunk("ok")])

    monkeypatch.setattr(llm_utils, "acompletion", fake_acompletion)

    stream = await llm_utils.acompletion_with_retry(
        messages=[], model="openrouter/zz-refused-model", stream=True, max_retries=2, retry_delay=0
    )
    chunks = [chunk async for chunk in stream]

    assert len(calls) == 2, "the 429 was seen and the call retried"
    assert chunks and chunks[0].choices[0].delta.content == "ok"
    assert chunks[0] is not None, "the primed first chunk is replayed, not swallowed"


@pytest.mark.anyio
async def test_a_429_on_the_FIRST_READ_fails_over_to_the_backup(monkeypatch):
    """The turn's chain: a primary that answers 429 on the first chunk is failed over.

    This is the item's measured failure end to end — the primary opens (litellm returns a lazy
    iterator), the 429 arrives on the first read, and today the turn dies as `streaming_exception`
    with one candidate tried. The boundary is the FIRST chunk: after content has been read there is
    nothing to fail over to (the sibling item's mid-stream ruling).
    """
    from app.api.v1.chat import llm_utils, router as mod
    from app.services.cognitive_pipeline import turn_config

    calls: list[dict] = []

    async def fake_acompletion(**kwargs):
        calls.append(kwargs)
        if str(kwargs.get("model", "")).startswith("openrouter/"):
            return _LazyStream([], fail_with=_rate_limited())
        return _LazyStream([_chunk("hello from the local backup")])

    monkeypatch.setattr(llm_utils, "acompletion", fake_acompletion)
    # one attempt per candidate: the chain's half is the subject, not the back-off's duration
    monkeypatch.setattr(turn_config, "retry_attempts", lambda: 1)

    context = _context(
        fallback_enabled=True,
        candidates=_chain(("openrouter", "zz-refused-model"), ("llama", "local-model")),
    )
    holder: dict = {"result": None}

    chunks = [
        c
        async for c in mod._stream_llm_response(
            {"messages": [], "model": "openrouter/zz-refused-model", "stream": True},
            context,
            _Logger(),
            0.0,
            _Service(),
            holder,
        )
    ]

    assert [call["model"] for call in calls] == ["openrouter/zz-refused-model", "openai/local-model"]
    assert holder["result"] is not None, "the turn survived"
    assert "hello from the local backup" in holder["result"].accumulated_content
    assert chunks
    # THE RECORD NAMES WHAT ANSWERED: the row, the done frame and the usage row read this pair, so
    # a failed-over turn is not credited to the primary, which never answered.
    assert context.answered_by == ("local-model", "llama")


@pytest.mark.anyio
async def test_a_failed_chain_names_the_candidate_that_failed(monkeypatch):
    """When every candidate fails, the statement and the failure's usage row finger the LAST one.

    The walk is in order and exhausts the chain, so the error that ends the turn is the last
    candidate's — naming the primary there would send the reader to a model that was never the
    problem (the desk's rule: the resolution that chose the LLM is in one place, so the failure can
    name it).
    """
    import json

    from app.api.v1.chat import llm_utils, router as mod
    from app.api.v1.chat.error_handling import build_failure_statement
    from app.services.cognitive_pipeline import turn_config

    async def fake_acompletion(**kwargs):
        raise RuntimeError("refused")

    monkeypatch.setattr(llm_utils, "acompletion", fake_acompletion)
    monkeypatch.setattr(turn_config, "retry_attempts", lambda: 1)

    context = _context(
        fallback_enabled=True,
        candidates=_chain(("openrouter", "zz-refused-model"), ("llama", "local-model")),
    )

    frames = [
        c
        async for c in mod._stream_llm_response(
            {"messages": [], "model": "openrouter/zz-refused-model", "stream": True},
            context,
            _Logger(),
            0.0,
            _Service(),
            {},
        )
    ]

    assert context.failed_on == ("local-model", "llama"), "the last candidate tried"
    errors = [json.loads(f.split("data: ", 1)[1]) for f in frames if f.startswith("event: error")]
    assert errors and errors[0]["error"]["provider"] == "llama"
    assert errors[0]["error"]["model"] == "local-model"
    statement = build_failure_statement(RuntimeError("refused"), context)
    assert "Local Model (llama)" in statement

