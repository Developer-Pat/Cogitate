"""A FAILED TURN'S USAGE RECORD IS THE FAILURE ROW, NOT THE APP'S NOTICE.

Measured 2026-12-19 (Bob on `openrouter/mistralai/mistral-5-nano` with `top_p: 0.9` — the 3051
refusal): each failed turn wrote TWO `usage_logs` rows — the 0-token failure row (`success=0`)
that `handle_streaming_error` writes, then the system's "<model> is not functioning properly — …"
notice (built by `build_failure_statement`, set as `accumulated_content`, finalized by the normal
`finalize_response`) as a PAID SUCCESS: estimated prompt tokens + the notice's own character
count as completion tokens (2,589 + 66 → $0.000146) for a call the provider refused and never
billed.

The rule: an answer the APP composed (a provider-failure statement, a failure sentence, the
nothing-to-show sentence) with NO provider-reported tokens in the turn's account is not billed
— the failure row already written is the turn's usage record. A turn that DID spend (reported
tokens in the account, e.g. earlier tool rounds) still records its row with those totals, and a
normal answer from a provider that reports nothing still logs the estimate.

Discriminators: each test fails when the skip is reverted (the notice row reappears at the
reported price) or when the skip is made a blanket rule (a real answer or a spending turn loses
its row).
"""

import json
import time
from contextlib import nullcontext
from types import SimpleNamespace

import pytest


# ---------------------------------------------------------------------------
# finalize-level
# ---------------------------------------------------------------------------

class _FakeDB:
    def __init__(self):
        self.added = []
        self.commits = 0

    def add(self, obj):
        self.added.append(obj)

    async def flush(self):
        pass

    async def commit(self):
        self.commits += 1


class _FakeLogger:
    def log_stream_started(self, *a, **k): pass
    def log_first_chunk(self, *a, **k): pass
    def log_stream_completed(self, *a, **k): pass
    def log_stream_open_failed(self, *a, **k): pass
    def log_final_response(self, *a, **k): pass
    def log_usage(self, *a, **k): pass


class _CapturingService:
    """Captures every `_log_usage` call — the usage row the finalize would write."""

    def __init__(self):
        self.usage_calls = []

    def _estimate_tokens(self, s): return len(s or "") // 4

    async def _log_usage(self, **kwargs):
        self.usage_calls.append(kwargs)


def _context():
    return SimpleNamespace(
        session_id=99,
        session=SimpleNamespace(id=99, title="Refused turn"),
        agent=SimpleNamespace(name="Bob", description="", workspace_key="bob"),
        agent_id=19,
        agent_name="Bob",
        model="openrouter/mistralai/mistral-5-nano",
        model_id="mistralai/mistral-5-nano",
        provider="openrouter",
        messages=[
            {"role": "system", "content": "You are Bob. " * 200},
            {"role": "user", "content": "Check the news."},
        ],
        messages_count=2,
    )


NOTICE = (
    "Mistral 5 Nano (openrouter) is not functioning properly — provider refused the request. "
    "Configure a fallback or ask Exa to diagnose the provider."
)


async def _finalize(service, *, content, tokens=(0, 0), notice_flag, nothing_said=None):
    from app.api.v1.chat.finalization import finalize_response
    from app.api.v1.chat.schemas import StreamResult

    db = _FakeDB()
    meta = await finalize_response(
        context=_context(),
        result=StreamResult(
            chunk_count=1, accumulated_content=content, tool_calls=[], has_content=True,
            prompt_tokens=tokens[0], completion_tokens=tokens[1],
        ),
        tool_results=[],
        request=SimpleNamespace(generate_title=False),
        service=service,
        db=db,
        logger_service=_FakeLogger(),
        start_time=time.time(),
        final_content=content,
        nothing_said=nothing_said,
        answer_is_notice=notice_flag,
    )
    return meta, db


@pytest.mark.anyio
async def test_the_failure_notice_is_not_logged_as_a_paid_success():
    """The reported case: a refused call, the notice as the answer, no reported tokens.

    No success usage row may be written — the failure row (`handle_streaming_error`) is the
    turn's usage record. The notice is still the saved message the user reads.
    """
    service = _CapturingService()
    meta, db = await _finalize(service, content=NOTICE, tokens=(0, 0), notice_flag=True)

    assert service.usage_calls == [], (
        "the app's own notice was billed as a paid success: "
        f"{service.usage_calls}"
    )
    # the turn still persists the message the user sees
    assert len(db.added) == 1
    assert db.added[0].content == NOTICE
    assert meta["metadata"]["model"] == "mistralai/mistral-5-nano"


@pytest.mark.anyio
async def test_a_notice_turn_that_did_spend_still_records_its_tokens():
    """A turn with earlier billed calls (reported in the account) keeps its row with the real
    totals — the skip is for a notice with nothing spent behind it, not every notice."""
    service = _CapturingService()
    await _finalize(service, content=NOTICE, tokens=(2589, 66), notice_flag=True)

    assert len(service.usage_calls) == 1
    call = service.usage_calls[0]
    assert (call["prompt_tokens"], call["completion_tokens"]) == (2589, 66)
    assert call["success"] is True


@pytest.mark.anyio
async def test_a_real_answer_without_reported_usage_still_logs_the_estimate():
    """The estimate fallback stays for a provider that ANSWERED but reported nothing — the
    skip must not become a blanket rule for zero-token results."""
    service = _CapturingService()
    await _finalize(service, content="A complete answer.", tokens=(0, 0), notice_flag=False)

    assert len(service.usage_calls) == 1
    call = service.usage_calls[0]
    assert call["prompt_tokens"] > 0
    assert call["completion_tokens"] > 0
    assert call["success"] is True


@pytest.mark.anyio
async def test_a_nothing_to_show_sentence_with_no_spend_is_not_billed():
    """The nothing-to-show sentence is the app's own copy too: with no reported tokens it is
    not billed."""
    service = _CapturingService()
    await _finalize(
        service,
        content="",
        tokens=(0, 0),
        notice_flag=False,
        nothing_said="No answer was produced this turn.",
    )

    assert service.usage_calls == []


# ---------------------------------------------------------------------------
# the REPORTED path end to end: a refusing provider through generate_stream
# ---------------------------------------------------------------------------

@pytest.mark.anyio
async def test_a_refused_turn_persists_one_failure_row_and_no_paid_notice(
    test_session, monkeypatch
):
    """Drive the REAL `generate_stream` with a provider that refuses at the open.

    The turn must end with the failure statement as its message and EXACTLY ONE `usage_logs`
    row: the 0-token failure row with success=False and cost 0. Before the fix the same path
    wrote a second, success=True row priced from the notice's own characters.
    """
    from sqlalchemy import select

    from app.api.v1.chat import llm_utils, router as mod
    from app.domain.chat.services import ChatService
    from app.infrastructure.database.models import Agent, ChatMessage, UsageLog
    from app.services.cognitive_pipeline import turn_config
    from app.workflows.observability import langfuse_config

    agent = Agent(
        name="Refused Agent", provider="deepseek", model="deepseek-v4-flash",
        system_prompt="You are a test agent.", is_active=True,
    )
    test_session.add(agent)
    await test_session.commit()
    await test_session.refresh(agent)

    async def refusing_provider(**kwargs):
        raise RuntimeError("400 Bad Request: provider refused the call (code 3051)")

    monkeypatch.setattr(llm_utils, "acompletion", refusing_provider)
    monkeypatch.setattr(turn_config, "retry_attempts", lambda: 1)
    monkeypatch.setattr(
        langfuse_config.LangfuseManager, "generation", staticmethod(lambda **kw: nullcontext(None))
    )

    request = SimpleNamespace(
        agent_id=agent.id, message="Check the news.", session_id=None,
        attachment_ids=None, generate_title=False,
    )
    service = ChatService(test_session)
    frames = [chunk async for chunk in mod.generate_stream(request, service)]

    rows = (
        await test_session.execute(select(UsageLog).where(UsageLog.agent_id == agent.id))
    ).scalars().all()
    summary = [(r.success, r.prompt_tokens, r.completion_tokens, r.cost_usd) for r in rows]
    assert len(rows) == 1, f"expected the failure row only, got: {summary}"
    failure = rows[0]
    assert failure.success is False
    assert (failure.prompt_tokens, failure.completion_tokens) == (0, 0)
    assert failure.cost_usd == 0.0

    # THE ANALYTICS TOTALS DO NOT COUNT THE NOTICE: the agent's row is the single 0-token
    # failure row — no tokens, no cost, one request.
    from app.domain.analytics.services import AnalyticsService

    stats = await AnalyticsService(test_session).get_usage_stats("7d")
    entry = {row["agent_id"]: row for row in stats["usage_by_agent"]}.get(agent.id)
    assert entry is not None and entry["requests"] == 1, entry
    assert (entry["tokens"], entry["cost_usd"]) == (0, 0.0), (
        f"the notice was counted in the analytics totals: {entry}"
    )

    # the user still sees the app's statement — it is the saved message and the done frame
    messages = (
        await test_session.execute(
            select(ChatMessage).where(ChatMessage.session_id == failure.session_id)
        )
    ).scalars().all()
    assistants = [m for m in messages if m.role == "assistant"]
    assert len(assistants) == 1
    assert "is not functioning properly" in assistants[0].content

    done_frames = [f for f in frames if '"done": true' in f]
    assert done_frames, f"no done frame in the stream: {frames[-5:]}"
    payload = json.loads(done_frames[-1].split("data: ", 1)[1].strip())
    assert payload["metadata"]["model"] == "deepseek-v4-flash"
