"""The availability sweep's HTTP door — `GET /api/v1/providers/availability`.

What these tests pin:

* the endpoint answers — the static `/providers/availability` path is NOT captured by
  `providers_router`'s `/{provider_id}` dynamic route (a shadowed route is a 422 int_parse, not
  a 200);
* the payload carries the ladder per agent (`provider_state` → `model_state` → `state`), the
  `probed` flag, and `checked_at`;
* a seeded cloud agent whose provider answers and lists its model reads `available` through the
  endpoint end to end (real resolver, real availability read, monkeypatched network);
* `?probe=true` returns the live probe verdict and spends one call.

Every test provisions what it reads — the API tier's `auto_clean_tables` fixture truncates the
ORM tables after each test, and the tier's own conftest neuters `probe_json` / `env_key` for the
whole tier, so a test about availability patches them after that fixture (its own patch wins).
"""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Agent, Capability, Provider

SWEEP_BASE = "https://sweep-api.example/v1"


async def _no_chat_capability(session: AsyncSession) -> None:
    """Delete the `chat` capability row so the AGENT's declaration answers (the test's own chain)."""
    existing = (
        await session.execute(select(Capability).where(Capability.key == "chat"))
    ).scalar_one_or_none()
    if existing is not None:
        await session.delete(existing)
        await session.commit()


async def _seed_agent(session: AsyncSession) -> Agent:
    session.add(
        Provider(
            name=f"zz-sweep-api-{uuid.uuid4().hex[:8]}",
            provider_type="openrouter",
            base_url=SWEEP_BASE,
            is_active=True,
            priority=50,
        )
    )
    await session.commit()
    provider_name = (
        await session.execute(select(Provider.name).where(Provider.base_url == SWEEP_BASE))
    ).scalars().first()

    agent = Agent(
        name=f"zz-sweep-api-agent-{uuid.uuid4().hex[:8]}",
        provider=provider_name,
        model="vendor/model-a",
        system_prompt="You are a test agent.",
        is_active=True,
        preferred_providers=[],
        fallback_enabled=False,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


@pytest.mark.anyio
async def test_the_sweep_endpoint_answers_with_the_ladder_payload(client: AsyncClient) -> None:
    response = await client.get("/api/v1/providers/availability")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["probed"] is False
    assert body["checked_at"]
    assert isinstance(body["agents"], list)
    for row in body["agents"]:
        assert {
            "agent_id", "name", "provider", "model", "active", "state",
            "available", "reason", "provider_state", "model_state",
        } <= set(row)


@pytest.mark.anyio
async def test_a_runnable_cloud_agent_reads_available_through_the_endpoint(
    client: AsyncClient, test_session: AsyncSession, monkeypatch
) -> None:
    from app.domain.providers import availability as av

    await _no_chat_capability(test_session)
    agent = await _seed_agent(test_session)

    async def probe(base_url: str, path: str, headers=None):
        if base_url == SWEEP_BASE and path == "/v1/models":
            return {"data": [{"id": "vendor/model-a"}]}
        return None

    monkeypatch.setattr(av, "probe_json", probe)
    monkeypatch.setattr(av, "env_key", lambda t: "test-key" if t == "openrouter" else None)
    av.clear_cache()

    response = await client.get("/api/v1/providers/availability")

    assert response.status_code == 200, response.text
    rows = {row["agent_id"]: row for row in response.json()["agents"]}
    entry = rows[agent.id]
    assert entry["state"] == "available"
    assert entry["available"] is True
    assert entry["provider_state"] == "available"
    assert entry["model_state"] == "present"


@pytest.mark.anyio
async def test_probe_true_reports_the_live_probe_through_the_endpoint(
    client: AsyncClient, test_session: AsyncSession, monkeypatch
) -> None:
    from app.domain.providers import availability as av
    from app.domain.providers import completion_service as cs

    await _no_chat_capability(test_session)
    agent = await _seed_agent(test_session)

    async def probe(base_url: str, path: str, headers=None):
        if base_url == SWEEP_BASE and path == "/v1/models":
            return {"data": [{"id": "vendor/model-a"}]}
        return None

    calls: list = []

    class FakeService:
        async def complete(self, request, fallback_chain=None, max_retries=1, endpoints=None):
            calls.append((request.provider, request.model, request.max_tokens))
            return SimpleNamespace(
                success=True, content="pong", completion_tokens=1, error_message=None
            )

    monkeypatch.setattr(av, "probe_json", probe)
    monkeypatch.setattr(av, "env_key", lambda t: "test-key" if t == "openrouter" else None)
    monkeypatch.setattr(cs, "provider_completion_service", FakeService())
    av.clear_cache()

    response = await client.get("/api/v1/providers/availability?probe=true")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["probed"] is True
    entry = {row["agent_id"]: row for row in body["agents"]}[agent.id]
    assert entry["probe"]["state"] == "answered"
    assert entry["available"] is True
    assert len(calls) == 1
    assert calls[0][2] == 1
