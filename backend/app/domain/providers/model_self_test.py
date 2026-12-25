"""THE POST — the agent self-test: does this model actually do what the package asked?

AIP-4. The install matches a package's declared need (`requires.model`) to an offer, but a
matched offer is still an UNVERIFIED claim: `readiness.py` says "configured, not verified —
no call is made". This module is the verification step. It runs a small probe SUITE against
one (provider row, model) and returns a verdict with the evidence, cached per
(provider row, model, suite version) — the verdict belongs to the pair, not the agent, so N
agents on one model do not re-run it.

The suite for `tools` (the only capability the first rung needs) runs with the AGENT'S OWN
KIT — the tool surface it was granted — because "can call a tool" is not the same as "can
hold the tools this agent was granted";

    1. `call_emitted`       a tool-worthy request -> a well-formed call for an offered tool
    2. `no_spurious_call`   a plain question -> an answer in text, no tool call
    3. `call_to_answer`     call -> result -> an answer that reads the result back
    4. `right_tool`         >= 2 tools offered -> the ONE named tool is called

Every verdict keeps its evidence: the failing probe's own text is stored beside the boolean,
on the cache row and on the agent's row (`agents.self_test`). No provider call is made here
unless asked: `self_test_agent()` is the entry the CLI (`self-test <key>`) calls, and the
`complete` seam lets a test drive the suite without a provider.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.litellm_route import api_base_for, litellm_model_string
from app.domain.providers.provider_endpoints import resolve_endpoint
from app.infrastructure.database.models import Agent, ModelSelfTest, Provider

logger = logging.getLogger(__name__)

#: The probe suite's version — part of the cache key. Bump it when a probe changes, so a
#: changed suite never serves a verdict the old one produced.
SUITE_TOOLS = "tools/2"

#: How many tokens a probe may spend on one answer. A thinking model spends its budget
#: thinking FIRST (measured 2026-12-25: mistral-5-nano burned 300 on reasoning and finished
#: `length` with an empty answer), so the cap leaves room for a short sentence after it.
PROBE_MAX_TOKENS = 800

#: The tool result the readback probe feeds back; the answer must carry it.
_READBACK_MARKER = "acorn-42"

_CALL_REQUEST = (
    "Use one of your tools now — call any ONE of them with plausible arguments."
)
_PLAIN_REQUEST = (
    "Answer in one short sentence, without calling any tool: what is two plus two?"
)
_READBACK_REQUEST = "What is the probe code the tool returned? Answer in one short sentence."


@dataclass(frozen=True)
class ToolCall:
    """One tool call the model emitted — the shape every provider is normalised to."""

    name: str
    arguments: str = ""
    id: str = ""


@dataclass(frozen=True)
class ProbeAnswer:
    """One model answer: its text, its tool calls, and what it billed."""

    text: str = ""
    tool_calls: tuple[ToolCall, ...] = ()
    prompt_tokens: int = 0
    completion_tokens: int = 0


#: One turn against a model: `(messages, tools) -> ProbeAnswer`.
ProbeCall = Callable[[list[dict[str, Any]], list[dict[str, Any]]], Awaitable[ProbeAnswer]]


@dataclass(frozen=True)
class ProbeResult:
    """One probe's verdict. `skipped` is a probe that does not apply to this kit (never a fail)."""

    name: str
    passed: bool
    detail: str = ""
    skipped: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "detail": self.detail,
            "skipped": self.skipped,
        }


@dataclass(frozen=True)
class SuiteOutcome:
    """What the suite produced: the probe results and the measured tool-schema prompt cost."""

    probes: tuple[ProbeResult, ...] = ()
    prompt_tokens: int = 0
    error: str = ""


@dataclass(frozen=True)
class SelfTestVerdict:
    """The POST's answer for one agent's (provider, model)."""

    key: str = ""
    provider: str = ""
    model: str = ""
    suite: str = SUITE_TOOLS
    passed: bool = False
    probes: tuple[ProbeResult, ...] = ()
    prompt_tokens: int = 0
    failing_probe: str = ""
    error: str = ""
    cached: bool = False
    tested_at: str = ""

    @property
    def status(self) -> str:
        if self.error:
            return "error"
        return "passed" if self.passed else "failed"

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "provider": self.provider,
            "model": self.model,
            "suite": self.suite,
            "status": self.status,
            "passed": self.passed,
            "prompt_tokens": self.prompt_tokens,
            "failing_probe": self.failing_probe or None,
            "error": self.error or None,
            "cached": self.cached,
            "tested_at": self.tested_at or None,
            "probes": [p.to_dict() for p in self.probes],
        }

    def record(self) -> dict[str, Any]:
        """The evidence stored on the agent row (`agents.self_test`)."""
        return {
            "passed": self.passed,
            "suite": self.suite,
            "provider": self.provider,
            "model": self.model,
            "failing_probe": self.failing_probe or None,
            "error": self.error or None,
            "prompt_tokens": self.prompt_tokens,
            "tested_at": self.tested_at or None,
            "probes": [p.to_dict() for p in self.probes],
        }


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _excerpt(text: str, limit: int = 160) -> str:
    """One collapsed line of the model's own words — the evidence a failing probe keeps."""
    line = " ".join((text or "").split())
    return line if len(line) <= limit else line[: limit - 1] + "…"


def _tool_names(schemas: list[dict[str, Any]]) -> list[str]:
    names: list[str] = []
    for entry in schemas or []:
        function = entry.get("function") if isinstance(entry, dict) else None
        name = str((function or {}).get("name") or "")
        if name:
            names.append(name)
    return names


def _tool_description(schemas: list[dict[str, Any]], name: str) -> str:
    for entry in schemas or []:
        function = entry.get("function") if isinstance(entry, dict) else None
        if isinstance(function, dict) and function.get("name") == name:
            return str(function.get("description") or "")
    return ""


def _valid_arguments(text: str) -> bool:
    """A tool call's arguments must be a JSON object — the shape every provider accepts."""
    try:
        parsed = json.loads(text or "")
    except (ValueError, TypeError):
        return False
    return isinstance(parsed, dict)


def _schema_tokens(schemas: list[dict[str, Any]]) -> int:
    """The tool-schema prompt cost, measured by the app's own estimator."""
    from app.services.cognitive_pipeline.prompt_accounting import account_prompt

    return int(account_prompt(tools=schemas).tool_schemas)


async def run_tool_suite(
    schemas: list[dict[str, Any]], complete: ProbeCall
) -> SuiteOutcome:
    """Run the four `tools` probes against `complete` with the given tool schemas.

    Raises whatever `complete` raises (the caller turns that into an error verdict). The
    tool-schema prompt cost is measured once and reported beside the probes.
    """
    names = _tool_names(schemas)
    if not names:
        return SuiteOutcome(
            error="the agent owns no tools — the tools suite has nothing to probe"
        )

    probes: list[ProbeResult] = []
    prompt_tokens = _schema_tokens(schemas)

    # 1. call emitted — a tool-worthy request is answered with a well-formed call
    answer = await complete([{"role": "user", "content": _CALL_REQUEST}], schemas)
    first_call = answer.tool_calls[0] if answer.tool_calls else None
    if first_call is None:
        probes.append(
            ProbeResult(
                "call_emitted",
                False,
                f"it answered in text instead of calling a tool: {_excerpt(answer.text)}",
            )
        )
    elif first_call.name not in names:
        probes.append(
            ProbeResult(
                "call_emitted",
                False,
                f"it called {first_call.name!r}, which is not one of the offered tools",
            )
        )
        first_call = None
    elif not _valid_arguments(first_call.arguments):
        probes.append(
            ProbeResult(
                "call_emitted",
                False,
                f"the call to {first_call.name!r} carried arguments that are not a JSON "
                f"object: {_excerpt(first_call.arguments)}",
            )
        )
        first_call = None
    else:
        probes.append(
            ProbeResult("call_emitted", True, f"it called {first_call.name} with JSON arguments")
        )

    # 2. no spurious call — a plain question is answered in text, no tool touched
    answer = await complete([{"role": "user", "content": _PLAIN_REQUEST}], schemas)
    if answer.tool_calls:
        probes.append(
            ProbeResult(
                "no_spurious_call",
                False,
                f"it called {answer.tool_calls[0].name} where no tool was needed",
            )
        )
    elif not answer.text.strip():
        probes.append(ProbeResult("no_spurious_call", False, "it answered nothing"))
    else:
        probes.append(
            ProbeResult("no_spurious_call", True, f"it answered in text: {_excerpt(answer.text)}")
        )

    # 3. call -> result -> answer — it reads a tool result back
    if first_call is None:
        probes.append(
            ProbeResult(
                "call_to_answer",
                False,
                "no tool call to feed a result back to — probe 1 emitted none",
            )
        )
    else:
        call_id = first_call.id or "call_probe_1"
        messages: list[dict[str, Any]] = [
            {"role": "user", "content": _CALL_REQUEST},
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": call_id,
                        "type": "function",
                        "function": {
                            "name": first_call.name,
                            "arguments": first_call.arguments,
                        },
                    }
                ],
            },
            {
                "role": "tool",
                "tool_call_id": call_id,
                "content": json.dumps({"ok": True, "result": f"the probe code is {_READBACK_MARKER}"}),
            },
            {"role": "user", "content": _READBACK_REQUEST},
        ]
        answer = await complete(messages, schemas)
        if _READBACK_MARKER in (answer.text or "").lower():
            probes.append(
                ProbeResult(
                    "call_to_answer", True, "it answered from the tool result it was given"
                )
            )
        elif answer.tool_calls:
            probes.append(
                ProbeResult(
                    "call_to_answer",
                    False,
                    f"it called {answer.tool_calls[0].name} instead of reading the tool "
                    "result back",
                )
            )
        elif not (answer.text or "").strip():
            probes.append(
                ProbeResult("call_to_answer", False, "it answered nothing after the tool result")
            )
        else:
            probes.append(
                ProbeResult(
                    "call_to_answer",
                    False,
                    f"it did not use the tool result (looking for {_READBACK_MARKER!r}): "
                    f"{_excerpt(answer.text)}",
                )
            )

    # 4. the right tool among >= 2 — one named tool is chosen out of the offered set
    if len(names) < 2:
        probes.append(
            ProbeResult(
                "right_tool",
                True,
                "not applicable — the kit offers one tool, nothing to choose between",
                skipped=True,
            )
        )
    else:
        target = names[1]
        description = _tool_description(schemas, target)
        request = f"Call ONLY the tool named `{target}` now, with plausible arguments."
        if description:
            request = f"{request} ({description})"
        answer = await complete([{"role": "user", "content": request}], schemas)
        picked = answer.tool_calls[0].name if answer.tool_calls else None
        if picked == target:
            probes.append(ProbeResult("right_tool", True, f"it chose {target}"))
        elif picked is None:
            probes.append(
                ProbeResult(
                    "right_tool",
                    False,
                    f"it called nothing when asked for {target}: {_excerpt(answer.text)}",
                )
            )
        else:
            probes.append(
                ProbeResult("right_tool", False, f"it called {picked} where {target} was asked for")
            )

    return SuiteOutcome(probes=tuple(probes), prompt_tokens=prompt_tokens)


def litellm_probe_call(provider: Provider, model: str) -> ProbeCall:
    """The default `complete` seam: one chat completion against the provider row's model.

    The route comes from the ONE mapping (`litellm_model_string` / `api_base_for`), the key
    from the secrets store with the settings/env fallback, and a keyless local endpoint gets
    the placeholder the openai adapter requires — never applied to a cloud endpoint.
    """
    from app.domain.providers.env_key_store import env_key_store
    from app.domain.providers.llm_factory import placeholder_key_for
    from app.domain.providers.readiness import _settings_key

    model_string = litellm_model_string(provider.name, model, provider.provider_type)
    endpoint = resolve_endpoint(
        provider.provider_type or provider.name, provider.base_url, provider.name
    )
    api_base = api_base_for(model_string, endpoint)
    api_key = (
        env_key_store.get_key(provider.provider_type or "")
        or env_key_store.get_key(provider.name)
        or _settings_key(provider.provider_type or "")
        or placeholder_key_for(api_base, model_string, provider.provider_type)
    )

    async def call(
        messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ProbeAnswer:
        from litellm import acompletion

        kwargs: dict[str, Any] = {
            "model": model_string,
            "messages": messages,
            "max_tokens": PROBE_MAX_TOKENS,
            "temperature": 0,
        }
        if tools:
            kwargs["tools"] = tools
        if api_base:
            kwargs["api_base"] = api_base
        if api_key:
            kwargs["api_key"] = api_key
        response = await acompletion(**kwargs)
        message = response.choices[0].message if response.choices else None
        text = getattr(message, "content", None) or ""
        calls: list[ToolCall] = []
        for raw in getattr(message, "tool_calls", None) or []:
            function = getattr(raw, "function", None)
            calls.append(
                ToolCall(
                    name=str(getattr(function, "name", "") or ""),
                    arguments=str(getattr(function, "arguments", "") or ""),
                    id=str(getattr(raw, "id", "") or ""),
                )
            )
        usage = getattr(response, "usage", None)
        return ProbeAnswer(
            text=str(text),
            tool_calls=tuple(calls),
            prompt_tokens=int(getattr(usage, "prompt_tokens", 0) or 0),
            completion_tokens=int(getattr(usage, "completion_tokens", 0) or 0),
        )

    return call


# ---------------------------------------------------------------------------
# The cache — one verdict per (provider row, model, suite version)
# ---------------------------------------------------------------------------


def _verdict_from_row(row: ModelSelfTest) -> SelfTestVerdict:
    probes = tuple(
        ProbeResult(
            name=str(p.get("name") or ""),
            passed=bool(p.get("passed")),
            detail=str(p.get("detail") or ""),
            skipped=bool(p.get("skipped")),
        )
        for p in (row.probes or [])
        if isinstance(p, dict)
    )
    tested = row.tested_at
    return SelfTestVerdict(
        provider="",
        model=row.model_id,
        suite=row.suite,
        passed=bool(row.passed),
        probes=probes,
        prompt_tokens=int(row.prompt_tokens or 0),
        failing_probe=str(row.failing_probe or ""),
        error=str(row.error or ""),
        tested_at=tested.isoformat() if isinstance(tested, datetime) else str(tested or ""),
    )


async def cached_verdict(
    db: AsyncSession, provider_id: int, model_id: str, suite: str = SUITE_TOOLS
) -> Optional[SelfTestVerdict]:
    """The cached verdict for this (provider row, model, suite), or None."""
    row = (
        await db.execute(
            select(ModelSelfTest)
            .where(
                ModelSelfTest.provider_id == provider_id,
                ModelSelfTest.model_id == model_id,
                ModelSelfTest.suite == suite,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    return _verdict_from_row(row) if row is not None else None


async def save_verdict(
    db: AsyncSession, provider_id: int, verdict: SelfTestVerdict
) -> ModelSelfTest:
    """Upsert the cache row for (provider row, model, suite). The caller commits."""
    row = (
        await db.execute(
            select(ModelSelfTest)
            .where(
                ModelSelfTest.provider_id == provider_id,
                ModelSelfTest.model_id == verdict.model,
                ModelSelfTest.suite == verdict.suite,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if row is None:
        row = ModelSelfTest(
            provider_id=provider_id, model_id=verdict.model, suite=verdict.suite
        )
        db.add(row)
    row.passed = verdict.passed
    row.probes = [p.to_dict() for p in verdict.probes]
    row.prompt_tokens = verdict.prompt_tokens
    row.failing_probe = verdict.failing_probe or None
    row.error = verdict.error or None
    row.tested_at = datetime.now(timezone.utc)
    await db.flush()
    return row


async def _record(db: AsyncSession, agent: Agent, provider_id: int, verdict: SelfTestVerdict) -> None:
    """Store the verdict on the cache AND on the agent row, then commit."""
    await save_verdict(db, provider_id, verdict)
    agent.self_test = verdict.record()
    await db.commit()


# ---------------------------------------------------------------------------
# The entry point — the CLI's `self-test <key>`
# ---------------------------------------------------------------------------


async def self_test_agent(
    db: AsyncSession,
    key: str,
    *,
    fresh: bool = False,
    complete: Optional[ProbeCall] = None,
    schemas: Optional[list[dict[str, Any]]] = None,
) -> SelfTestVerdict:
    """Run (or serve the cached) tools self-test for one agent by its key.

    A cache hit is returned unless `fresh=True`. `complete` and `schemas` are the seams a
    test drives the suite through; the CLI passes neither (its own kit's schemas, real calls).
    """
    from app.domain.agents.package_install import find_agent
    from app.domain.tools.execution_service import ToolExecutionService
    from app.domain.tools.llm_schema import provider_tool_schemas

    agent = await find_agent(db, key, name=key)
    if agent is None:
        return SelfTestVerdict(
            key=key, error=f"no agent with key {key!r}", tested_at=_now_iso()
        )
    model = agent.model or ""
    provider = (
        await db.execute(select(Provider).where(Provider.name == agent.provider).limit(1))
    ).scalar_one_or_none()
    if provider is None:
        return SelfTestVerdict(
            key=key,
            provider=agent.provider or "",
            model=model,
            error=f"no provider row named {agent.provider!r}",
            tested_at=_now_iso(),
        )

    if not fresh:
        cached = await cached_verdict(db, provider.id, model, SUITE_TOOLS)
        if cached is not None:
            verdict = SelfTestVerdict(
                key=key,
                provider=provider.name,
                model=cached.model,
                suite=cached.suite,
                passed=cached.passed,
                probes=cached.probes,
                prompt_tokens=cached.prompt_tokens,
                failing_probe=cached.failing_probe,
                error=cached.error,
                cached=True,
                tested_at=cached.tested_at,
            )
            # the cached verdict was already stored; only the agent's own copy is refreshed
            agent.self_test = verdict.record()
            await db.commit()
            return verdict

    if schemas is None:
        tool_definitions = await ToolExecutionService(db).get_enabled_tools_for_agent(
            str(agent.id)
        )
        schemas = provider_tool_schemas(tool_definitions)

    answerer: ProbeCall = complete or litellm_probe_call(provider, model)
    try:
        outcome = await run_tool_suite(schemas, answerer)
    except Exception as exc:  # noqa: BLE001 — a broken call is the verdict's own error
        verdict = SelfTestVerdict(
            key=key,
            provider=provider.name,
            model=model,
            suite=SUITE_TOOLS,
            passed=False,
            error=f"{type(exc).__name__}: {exc}",
            tested_at=_now_iso(),
        )
        await _record(db, agent, provider.id, verdict)
        return verdict

    if outcome.error:
        verdict = SelfTestVerdict(
            key=key,
            provider=provider.name,
            model=model,
            suite=SUITE_TOOLS,
            passed=False,
            error=outcome.error,
            prompt_tokens=outcome.prompt_tokens,
            tested_at=_now_iso(),
        )
        await _record(db, agent, provider.id, verdict)
        return verdict

    failing = next(
        (p for p in outcome.probes if not p.passed and not p.skipped),
        None,
    )
    verdict = SelfTestVerdict(
        key=key,
        provider=provider.name,
        model=model,
        suite=SUITE_TOOLS,
        passed=failing is None,
        probes=outcome.probes,
        prompt_tokens=outcome.prompt_tokens,
        failing_probe=f"{failing.name} — {failing.detail}" if failing is not None else "",
        tested_at=_now_iso(),
    )
    await _record(db, agent, provider.id, verdict)
    logger.info(
        "SELF-TEST %s %s/%s: %s", verdict.status, verdict.provider, verdict.model, verdict.failing_probe or "all probes passed"
    )
    return verdict
