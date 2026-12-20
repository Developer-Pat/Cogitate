"""The AVAILABILITY SWEEP — the whole ladder per agent, in one call.

What these tests pin:

* a cloud agent whose service answers and lists its model is RUNNABLE (`state=available`, the
  ladder's provider_state and model_state carried beside the verdict);
* a model the catalogue does not list BLOCKS the agent (`model_not_listed`) even though the
  provider itself is available;
* a service that did not answer blocks at the provider level (the readiness predicate's own state
  and sentence), and the model level is `unverified` — not a second, competing story;
* the `chat` capability switched off reads `disabled`;
* an inactive agent reads `inactive`;
* an agent with a usable fallback is runnable even when its primary is down (the refusal's own
  rule — the sweep must not contradict it);
* a local openai-compatible (llama.cpp) agent whose id is not in the served list is NOT blocked
  (the single-model echo: absence is unverified);
* `probe=True` makes ONE live one-token completion per DISTINCT `(provider, model)`, reports
  `answered` / `blank` (a caveat, not a block) / `failed` (blocks), and `probe=False` spends
  nothing.

The DB is the real test session (resolver + capability rows + provider rows), the network is
monkeypatched — no daemons, no vendors.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict, Optional, Tuple

import pytest
from sqlalchemy import select

from app.domain.providers import availability as av
from app.domain.providers.availability_sweep import (
    AGENT_AVAILABLE,
    AGENT_INACTIVE,
    AGENT_MODEL_NOT_LISTED,
    AGENT_PROBE_FAILED,
    PROBE_ANSWERED,
    PROBE_BLANK,
    PROBE_FAILED,
    sweep_agents,
)
from app.infrastructure.database.models import Agent, Capability, Provider

CLOUD_BASE = "https://sweep-cloud.example/v1"
BACKUP_BASE = "https://sweep-backup.example/v1"


@pytest.fixture(autouse=True)
def _cold_cache():
    av.clear_cache()
    av.clear_observations()
    av.clear_facts()
    yield
    av.clear_cache()
    av.clear_observations()
    av.clear_facts()


def _probe_from(answers: Dict[Tuple[str, str], Optional[Dict[str, Any]]]):
    async def probe(base_url: str, path: str, headers=None):
        return answers.get((base_url, path))

    return probe


async def _reset_chat_capability(session, *, enabled=None) -> None:
    existing = (
        await session.execute(select(Capability).where(Capability.key == "chat"))
    ).scalar_one_or_none()
    if existing is not None:
        await session.delete(existing)
        await session.flush()
    if enabled is not None:
        session.add(Capability(key="chat", label="Chat", kind="llm", enabled=enabled))
    await session.commit()


async def _make_provider(session, *, name: str, provider_type: str, base_url: str) -> Provider:
    provider = Provider(
        name=name,
        provider_type=provider_type,
        base_url=base_url,
        is_active=True,
        priority=50,
    )
    session.add(provider)
    await session.commit()
    await session.refresh(provider)
    return provider


async def _make_agent(
    session,
    *,
    name: str,
    provider: str,
    model: str = "vendor/model-a",
    fallback_enabled: bool = False,
    preferred_providers: Optional[list] = None,
    is_active: bool = True,
) -> Agent:
    agent = Agent(
        name=name,
        provider=provider,
        model=model,
        system_prompt="You are a test agent.",
        is_active=is_active,
        preferred_providers=preferred_providers or [],
        fallback_enabled=fallback_enabled,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


def _seed_cloud(monkeypatch, *, models=("vendor/model-a",), answers=None) -> None:
    """A cloud provider row answering with `models`; env keys are faked so no settings leak in."""
    listing = {"data": [{"id": m} for m in models]} if models is not None else None
    payload = {CLOUD_BASE: listing} if answers is None else answers
    table = {}
    for base, body in payload.items():
        table[(base, "/v1/models")] = body
    monkeypatch.setattr(av, "probe_json", _probe_from(table))
    monkeypatch.setattr(av, "env_key", lambda provider_type: "test-key" if provider_type == "openrouter" else None)


def _entry_for(result: Dict[str, Any], agent_id: int) -> Dict[str, Any]:
    for entry in result["agents"]:
        if entry["agent_id"] == agent_id:
            return entry
    raise AssertionError(f"agent {agent_id} not in the sweep payload")


# ── the ladder, level by level ───────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_sweep_reports_a_runnable_cloud_agent(test_session, monkeypatch) -> None:
    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(test_session, name="Sweep Cloud Agent", provider="sweep-cloud")
    _seed_cloud(monkeypatch)

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == AGENT_AVAILABLE
    assert entry["available"] is True
    assert entry["provider_state"] == "available"
    assert entry["model_state"] == av.MODEL_PRESENT
    assert "vendor/model-a" in entry["reason"]
    assert entry["checked_at"], "the sweep carries WHEN it looked"
    assert result["probed"] is False
    assert entry["probe"] is None


@pytest.mark.anyio
async def test_sweep_blocks_an_agent_whose_model_is_not_listed(test_session, monkeypatch) -> None:
    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(
        test_session, name="Sweep Missing Model", provider="sweep-cloud", model="vendor/retired"
    )
    _seed_cloud(monkeypatch, models=("vendor/model-a",))

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == AGENT_MODEL_NOT_LISTED
    assert entry["available"] is False
    assert entry["provider_state"] == "available"
    assert entry["model_state"] == av.MODEL_NOT_LISTED
    assert "vendor/retired" in entry["reason"]


@pytest.mark.anyio
async def test_sweep_blocks_at_the_provider_level_when_the_service_does_not_answer(
    test_session, monkeypatch
) -> None:
    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(test_session, name="Sweep Down Provider", provider="sweep-cloud")
    _seed_cloud(monkeypatch, answers={CLOUD_BASE: None})

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["available"] is False
    assert entry["state"] == "down"
    assert entry["provider_state"] == "down"
    assert entry["model_state"] == av.MODEL_UNVERIFIED
    assert entry["model_reason"].lower().startswith("not checked")


@pytest.mark.anyio
async def test_sweep_reports_disabled_when_the_chat_capability_is_switched_off(
    test_session, monkeypatch
) -> None:
    await _reset_chat_capability(test_session, enabled=False)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(test_session, name="Sweep Disabled Capability", provider="sweep-cloud")
    _seed_cloud(monkeypatch)

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == "disabled"
    assert entry["available"] is False
    assert "switched off" in entry["reason"]


@pytest.mark.anyio
async def test_sweep_marks_an_inactive_agent_inactive(test_session, monkeypatch) -> None:
    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(
        test_session, name="Sweep Inactive Agent", provider="sweep-cloud", is_active=False
    )
    _seed_cloud(monkeypatch)

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == AGENT_INACTIVE
    assert entry["available"] is False
    assert entry["active"] is False
    assert entry["provider_state"] == "available", "the ladder is still reported beside the verdict"


@pytest.mark.anyio
async def test_sweep_keeps_a_fallback_agent_runnable_when_its_primary_is_down(
    test_session, monkeypatch
) -> None:
    """The refusal's own rule: `fallback_enabled` + a backup means the turn RUNS — and the sweep
    must not call that agent blocked because its primary's model is unverified."""
    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-primary", provider_type="openrouter", base_url=CLOUD_BASE)
    await _make_provider(test_session, name="sweep-backup", provider_type="openrouter", base_url=BACKUP_BASE)
    agent = await _make_agent(
        test_session,
        name="Sweep Fallback Agent",
        provider="sweep-primary",
        fallback_enabled=True,
        preferred_providers=["sweep-backup"],
    )
    _seed_cloud(monkeypatch, answers={CLOUD_BASE: None, BACKUP_BASE: {"data": [{"id": "vendor/model-a"}]}})

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == AGENT_AVAILABLE
    assert entry["available"] is True
    assert entry["provider_state"] == "down", "the primary is down; the backup is why it can still run"
    assert "fallback" in entry["reason"]


@pytest.mark.anyio
async def test_sweep_does_not_block_a_local_openai_compat_agent_on_an_unlisted_id(
    test_session, monkeypatch
) -> None:
    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-llama", provider_type="openai", base_url="http://127.0.0.1:18080/v1")
    agent = await _make_agent(
        test_session,
        name="Sweep Llama Agent",
        provider="sweep-llama",
        model="some-other-slug",
    )
    monkeypatch.setattr(
        av,
        "probe_json",
        _probe_from(
            {
                ("http://127.0.0.1:18080/v1", "/v1/models"): {
                    "data": [{"id": "/home/user/llama-models/Bonsai-27B-Q1_0.gguf"}]
                },
            }
        ),
    )
    monkeypatch.setattr(av, "env_key", lambda provider_type: None)

    result = await sweep_agents(test_session)

    entry = _entry_for(result, agent.id)
    assert entry["provider_state"] == "available"
    assert entry["model_state"] == av.MODEL_UNVERIFIED
    assert entry["state"] == AGENT_AVAILABLE, "llama.cpp echoes what it loaded — absence is not a block"
    assert entry["available"] is True


# ── the opt-in live probe (`probe=True`) ────────────────────────────────────────────────────────

def _fake_completion_service(calls: list, *, success: bool = True, content: str = "pong",
                             completion_tokens: int = 1, error_message: Optional[str] = None):
    class FakeService:
        async def complete(self, request, fallback_chain=None, max_retries=1, endpoints=None):
            calls.append(
                {
                    "provider": request.provider,
                    "model": request.model,
                    "max_tokens": request.max_tokens,
                    "api_key": request.extra_params.get("api_key"),
                    "endpoints": endpoints,
                }
            )
            return SimpleNamespace(
                success=success,
                content=content,
                completion_tokens=completion_tokens,
                error_message=error_message,
            )

    return FakeService()


@pytest.mark.anyio
async def test_probe_spends_one_call_per_distinct_pair_and_reports_answered(
    test_session, monkeypatch
) -> None:
    from app.domain.providers import completion_service as cs

    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    a1 = await _make_agent(test_session, name="Sweep Probe One", provider="sweep-cloud")
    a2 = await _make_agent(test_session, name="Sweep Probe Two", provider="sweep-cloud")
    _seed_cloud(monkeypatch)

    calls: list = []
    monkeypatch.setattr(cs, "provider_completion_service", _fake_completion_service(calls))

    result = await sweep_agents(test_session, probe=True)

    assert result["probed"] is True
    assert len(calls) == 1, "two agents on the same (provider, model) share ONE live call"
    assert calls[0]["provider"] == "sweep-cloud"
    assert calls[0]["model"] == "vendor/model-a"
    assert calls[0]["max_tokens"] == 1
    for agent in (a1, a2):
        entry = _entry_for(result, agent.id)
        assert entry["state"] == AGENT_AVAILABLE
        assert entry["available"] is True
        assert entry["probe"]["state"] == PROBE_ANSWERED
        assert "answered" in entry["reason"]


@pytest.mark.anyio
async def test_probe_blank_content_is_a_caveat_not_a_block(test_session, monkeypatch) -> None:
    from app.domain.providers import completion_service as cs

    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(test_session, name="Sweep Probe Blank", provider="sweep-cloud")
    _seed_cloud(monkeypatch)
    calls: list = []
    monkeypatch.setattr(
        cs, "provider_completion_service", _fake_completion_service(calls, content="", completion_tokens=1)
    )

    result = await sweep_agents(test_session, probe=True)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == AGENT_AVAILABLE
    assert entry["available"] is True
    assert entry["probe"]["state"] == PROBE_BLANK
    assert "200 is not proof" in entry["probe"]["reason"]


@pytest.mark.anyio
async def test_probe_failure_blocks_the_agent(test_session, monkeypatch) -> None:
    from app.domain.providers import completion_service as cs

    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    agent = await _make_agent(test_session, name="Sweep Probe Fail", provider="sweep-cloud")
    _seed_cloud(monkeypatch)
    calls: list = []
    monkeypatch.setattr(
        cs,
        "provider_completion_service",
        _fake_completion_service(calls, success=False, content="", completion_tokens=0, error_message="boom"),
    )

    result = await sweep_agents(test_session, probe=True)

    entry = _entry_for(result, agent.id)
    assert entry["state"] == AGENT_PROBE_FAILED
    assert entry["available"] is False
    assert entry["probe"]["state"] == PROBE_FAILED
    assert "boom" in entry["reason"]


@pytest.mark.anyio
async def test_probe_false_spends_nothing(test_session, monkeypatch) -> None:
    from app.domain.providers import completion_service as cs

    await _reset_chat_capability(test_session)
    await _make_provider(test_session, name="sweep-cloud", provider_type="openrouter", base_url=CLOUD_BASE)
    await _make_agent(test_session, name="Sweep No Probe", provider="sweep-cloud")
    _seed_cloud(monkeypatch)
    calls: list = []
    monkeypatch.setattr(cs, "provider_completion_service", _fake_completion_service(calls))

    result = await sweep_agents(test_session)

    assert calls == []
    assert result["probed"] is False
