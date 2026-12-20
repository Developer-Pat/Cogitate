"""THE AVAILABILITY SWEEP — the ladder from connectivity to a runnable agent, in ONE payload.

The consumer is Exa over HTTP (an endpoint plus a skill, never the tool registry): one call answers
"which agents are available right now?" for every row it can see. The ladder:

1. **connectivity** — the service answers (`availability.py`'s probe);
2. **provider availability** — it authenticates and lists/catalogues what it serves;
3. **model availability** — the agent's configured `model` is in that listing (`model_verdict`);
4. **agent availability** — runnable end to end: an active row, the capability switched on, the
   provider available (or a usable fallback), and the model not decisively absent.

**This module composes; it owns no second answer.** Level 4 is the app's OWN pre-turn refusal
predicate (`refusal.readiness`), run over the SAME availability pass the capability page and the
agent badges read, and the model check is `availability.model_verdict`. So the sweep cannot tell a
different story from a refused turn or the agent profile badge.

**The read is a Test-class one (`force=True`)**: a sweep is a deliberate act (like the Health
button), not a page load — cloud rows are probed only on purpose (the 2026-11-22 ruling), and a
cloud row's catalogue is what level 3 compares against.

**`probe=True` spends money, deliberately.** For every distinct `(provider, model)` among the
agents the preconditions say could run now, it makes ONE one-token completion through the app's
completion seam (`provider_completion_service` → LiteLLM, the same dialect the chat path speaks) —
and the verdict distinguishes an ANSWER from a blank HTTP-success (a starved reasoning model returns
200 with no content; a 200 is not proof).

**The result is the response only.** Nothing is persisted and there is no second surface; the side
effect that exists is the one any availability read has — the shared in-process memo is refreshed,
so the agent badges and the pre-turn refusal agree with what the sweep just found.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from sqlalchemy import select

from app.domain.providers import availability as av
from app.domain.providers.availability import (
    MODEL_NOT_LISTED,
    MODEL_PRESENT,
    MODEL_UNVERIFIED,
    Availability,
    ModelVerdict,
    model_verdict,
)
from app.domain.providers.refusal import (
    STATE_DISABLED,
    RunReadiness,
    chat_readiness_readings,
)

logger = logging.getLogger(__name__)

# The agent-level states. The blocking states reuse the readiness/availability vocabulary
# (`disabled`, `down`, `down-by-occupancy`, `unconfigured`, `unknown`) — the same words the agent
# badge and the refusal already speak — plus the three this sweep introduces:
AGENT_AVAILABLE = "available"            # every precondition holds
AGENT_INACTIVE = "inactive"              # the row is switched off
AGENT_MODEL_NOT_LISTED = "model_not_listed"  # the service answers, the catalogue does not carry it
AGENT_PROBE_FAILED = "probe_failed"      # the live probe (`probe=True`) failed

# The live-probe verdicts (`probe=True` only):
PROBE_ANSWERED = "answered"
PROBE_BLANK = "blank"      # HTTP-success with no content — NOT proof of an answer
PROBE_FAILED = "failed"
PROBE_UNKNOWN = "unknown"  # the probe could not run (no row, LiteLLM absent, exception)

PROBE_PROMPT = "ping"
PROBE_MAX_TOKENS = 1


@dataclass(frozen=True)
class ProbeVerdict:
    """One live one-token completion's outcome for a `(provider, model)` pair."""

    state: str
    reason: str
    completion_tokens: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "reason": self.reason,
            "completion_tokens": self.completion_tokens,
        }


@dataclass(frozen=True)
class AgentAvailability:
    """One agent's ladder verdict — the agent-level answer plus the levels it was read from."""

    agent_id: int
    name: str
    provider: str
    model: str
    active: bool
    state: str
    available: Optional[bool]
    reason: str
    checked_at: Optional[str] = None
    provider_state: Optional[str] = None
    provider_reason: str = ""
    model_state: Optional[str] = None
    model_reason: str = ""
    probe: Optional[ProbeVerdict] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "provider": self.provider,
            "model": self.model,
            "active": self.active,
            "state": self.state,
            "available": self.available,
            "reason": self.reason,
            "checked_at": self.checked_at,
            "provider_state": self.provider_state,
            "provider_reason": self.provider_reason,
            "model_state": self.model_state,
            "model_reason": self.model_reason,
            "probe": self.probe.to_dict() if self.probe else None,
        }


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# ── the per-agent verdict ────────────────────────────────────────────────────────────────────────

def _compose_state(
    agent: Any,
    readiness: Optional[RunReadiness],
    reading: Optional[Availability],
    model: ModelVerdict,
) -> tuple[str, Optional[bool], str]:
    """The runnable verdict — the pre-turn refusal's predicate FIRST, then the model check.

    The order is the refusal's own (capability → provider/fallback), so an agent the app would
    refuse is reported blocked for the refusal's reason, not a model reason it never reached.
    """
    if not bool(getattr(agent, "is_active", True)):
        return AGENT_INACTIVE, False, "the agent is inactive"
    if readiness is None:
        return av.STATE_UNKNOWN, None, "not checked"
    if readiness.state == STATE_DISABLED:
        return STATE_DISABLED, False, readiness.reason
    if readiness.available is False:
        return readiness.state, False, readiness.reason
    if readiness.available is None:
        return av.STATE_UNKNOWN, None, readiness.reason or "not checked"

    # Readiness says runnable. If the primary itself is not available, the readiness verdict is
    # resting on a configured fallback (`can_fail_over`) — the model check on the primary is
    # irrelevant there and must not turn a runnable agent into a blocked one.
    if reading is None or reading.state != av.STATE_AVAILABLE:
        return AGENT_AVAILABLE, True, readiness.reason or "a fallback is configured for this agent"

    if model.state == MODEL_NOT_LISTED:
        return AGENT_MODEL_NOT_LISTED, False, model.reason
    if model.state == MODEL_PRESENT:
        return AGENT_AVAILABLE, True, f"the service is available and {model.reason}"
    return (
        AGENT_AVAILABLE,
        True,
        f"the service is available; the model is unverified — {model.reason}",
    )


async def _model_check(
    provider_row: Optional[Mapping[str, Any]],
    reading: Optional[Availability],
    provider_name: str,
    model: str,
) -> ModelVerdict:
    """The level-3 verdict for one agent, tolerating a missing reading or row honestly."""
    if not model:
        return ModelVerdict(state=MODEL_UNVERIFIED, model="", reason="the agent names no model to check")
    if reading is None:
        return ModelVerdict(
            state=MODEL_UNVERIFIED,
            model=model,
            reason=f"not checked — no availability reading for {provider_name or 'the provider'}",
        )
    if provider_row is None:
        return ModelVerdict(
            state=MODEL_UNVERIFIED,
            model=model,
            reason=f"not checked — no active provider row is named {provider_name or '(none)'}",
        )
    return await model_verdict(provider_row, reading, model)


# ── the live probe (`probe=True`) ────────────────────────────────────────────────────────────────

async def _probe_pair(
    provider_row: Optional[Mapping[str, Any]],
    provider_name: str,
    model: str,
    api_key: Optional[str],
) -> ProbeVerdict:
    """ONE live one-token completion through the app's completion seam — spends ONE call."""
    if provider_row is None:
        return ProbeVerdict(
            state=PROBE_UNKNOWN,
            reason=f"the provider row {provider_name or '(none)'} is missing or inactive",
        )
    if not model:
        return ProbeVerdict(state=PROBE_UNKNOWN, reason="the agent names no model to probe")

    from app.domain.providers.completion_service import (
        CompletionRequest,
        provider_completion_service,
    )
    from app.domain.providers.llm_factory import placeholder_key_for

    endpoint = str(provider_row.get("base_url") or "") or None
    key = api_key or placeholder_key_for(
        endpoint, None, str(provider_row.get("provider_type") or "") or None
    )
    request = CompletionRequest(
        messages=[{"role": "user", "content": PROBE_PROMPT}],
        model=model,
        provider=provider_name,
        max_tokens=PROBE_MAX_TOKENS,
        api_key=key,
        endpoint=endpoint,
    )
    try:
        response = await provider_completion_service.complete(
            request,
            fallback_chain=None,
            max_retries=1,
            endpoints={provider_name: endpoint},
        )
    except Exception as exc:  # noqa: BLE001 — a probe failure is a verdict, not a crash
        return ProbeVerdict(state=PROBE_UNKNOWN, reason=f"the probe could not run: {exc}")

    if not response.success:
        message = (response.error_message or "the call failed").strip().splitlines()[0][:240]
        if "LiteLLM not initialized" in message:
            return ProbeVerdict(
                state=PROBE_UNKNOWN, reason="the probe could not run — LiteLLM is not available"
            )
        return ProbeVerdict(state=PROBE_FAILED, reason=f"the model call failed — {message}")

    tokens = int(response.completion_tokens or 0)
    if not (response.content or "").strip():
        return ProbeVerdict(
            state=PROBE_BLANK,
            reason=(
                f"the call returned no content (completion_tokens={tokens}) — a starved reasoning "
                "model can do that; a 200 is not proof of an answer"
            ),
            completion_tokens=tokens,
        )
    return ProbeVerdict(
        state=PROBE_ANSWERED,
        reason="the model answered a one-token ping",
        completion_tokens=tokens,
    )


async def _apply_probes(
    entries: Sequence[AgentAvailability],
    rows: Mapping[str, Mapping[str, Any]],
    service: Any,
    db: Any,
) -> List[AgentAvailability]:
    """One live call per DISTINCT `(provider, model)` among the agents that could run now."""
    targets: List[Tuple[str, str]] = []
    for entry in entries:
        if entry.state != AGENT_AVAILABLE:
            continue
        pair = (entry.provider, entry.model)
        if pair not in targets:
            targets.append(pair)
    if not targets:
        return list(entries)

    async def key_for(row: Optional[Mapping[str, Any]]) -> Optional[str]:
        if row is None:
            return None
        key: Optional[str] = None
        provider_id = row.get("id")
        if provider_id is not None:
            try:
                key = await service.get_api_key(db, int(provider_id))
            except Exception as exc:  # noqa: BLE001 — a key lookup failure is not a connectivity one
                logger.warning(
                    "availability sweep: key lookup failed for %s: %s", row.get("name"), exc
                )
        if not key:
            key = av.env_key(str(row.get("provider_type") or ""))
        return key

    async def probe_one(pair: Tuple[str, str]) -> ProbeVerdict:
        row = rows.get(pair[0])
        return await _probe_pair(row, pair[0], pair[1], await key_for(row))

    results = await asyncio.gather(*[probe_one(pair) for pair in targets])
    probe_map = dict(zip(targets, results))

    out: List[AgentAvailability] = []
    for entry in entries:
        verdict = probe_map.get((entry.provider, entry.model)) if entry.state == AGENT_AVAILABLE else None
        if verdict is None:
            out.append(entry)
            continue
        if verdict.state == PROBE_FAILED:
            out.append(
                replace(entry, state=AGENT_PROBE_FAILED, available=False, reason=verdict.reason, probe=verdict)
            )
        elif verdict.state == PROBE_ANSWERED:
            out.append(replace(entry, reason=f"{entry.reason}; {verdict.reason}", probe=verdict))
        else:  # blank / unknown — a caveat, not a block
            out.append(replace(entry, reason=f"{entry.reason}; probe: {verdict.reason}", probe=verdict))
    return out


# ── THE SWEEP ────────────────────────────────────────────────────────────────────────────────────

async def sweep_agents(db: Any, *, probe: bool = False) -> Dict[str, Any]:
    """The whole ladder, per agent, in ONE call — what Exa reads over HTTP.

    `probe=True` adds one live one-token completion per distinct `(provider, model)` among the
    agents whose preconditions hold (paid — the caller announces it first).
    """
    from app.domain.providers.config_service import ProviderConfigService
    from app.infrastructure.database.models import Agent

    service = ProviderConfigService()
    providers = await service.list_providers(db, include_inactive=False)
    rows: Dict[str, Dict[str, Any]] = {row["name"]: row for row in av.provider_rows(providers)}

    agents = list(
        (await db.execute(select(Agent).where(Agent.deleted_at.is_(None)).order_by(Agent.id)))
        .scalars()
        .all()
    )

    readiness_map, readings = await chat_readiness_readings(db, agents, force=True)

    model_cache: Dict[Tuple[str, str], ModelVerdict] = {}
    entries: List[AgentAvailability] = []
    for agent in agents:
        verdict = readiness_map.get(agent.id)
        provider_name = (verdict.provider if verdict else None) or str(
            getattr(agent, "provider", "") or ""
        )
        model = (verdict.model if verdict else None) or str(getattr(agent, "model", "") or "")
        reading = readings.get(provider_name) if provider_name else None
        provider_row = rows.get(provider_name)

        cache_key = (provider_name, model)
        model_v = model_cache.get(cache_key)
        if model_v is None:
            model_v = await _model_check(provider_row, reading, provider_name, model)
            model_cache[cache_key] = model_v

        state, available, reason = _compose_state(agent, verdict, reading, model_v)
        entries.append(
            AgentAvailability(
                agent_id=int(getattr(agent, "id", 0) or 0),
                name=str(getattr(agent, "name", "") or ""),
                provider=provider_name,
                model=model,
                active=bool(getattr(agent, "is_active", False)),
                state=state,
                available=available,
                reason=reason,
                checked_at=(reading.checked_at if reading else None) or None,
                provider_state=(reading.state if reading else None),
                provider_reason=(reading.reason if reading else ""),
                model_state=model_v.state,
                model_reason=model_v.reason,
            )
        )

    if probe:
        entries = await _apply_probes(entries, rows, service, db)

    return {
        "checked_at": _now_iso(),
        "probed": bool(probe),
        "agents": [entry.to_dict() for entry in entries],
    }
