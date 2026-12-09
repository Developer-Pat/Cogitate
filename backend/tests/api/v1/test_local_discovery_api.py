"""`GET /providers/local/discover` — the first-run read, over the wire.

The discovery logic is pinned in the unit tier (`tests/unit/providers/test_local_discovery.py`):
what answers, what it serves, and the row already at the address. This file pins the ENDPOINT:
the two defaults are always asked, `base_url` adds a typed candidate, a kind or address the read
will not dial is refused, and `configured_as` comes from the real provider rows.

The tier's `_offline_availability` fixture neuters `availability.probe_json` for every test here;
a test that needs an answer patches it again, after the fixture.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Provider

DISCOVER = "/api/v1/providers/local/discover"


async def _row(test_engine, *, name: str, provider_type: str, base_url: str) -> int:
    async with AsyncSession(test_engine) as session:
        row = Provider(
            name=name, provider_type=provider_type, base_url=base_url, is_active=True
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row.id


def _answers_for(url: str, payload: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch the probe so exactly `url` answers — every other address stays silent."""
    from app.domain.providers import availability

    async def probe(base_url: str, path: str, headers=None):
        # Compare the URL the probe would DIAL (the `/v1` join is deduped), not a blind concat.
        if availability.join_probe_url(base_url, path) == url:
            return payload
        return None

    monkeypatch.setattr(availability, "probe_json", probe)


@pytest.mark.anyio
async def test_a_rowless_install_asks_both_local_defaults(client: AsyncClient) -> None:
    """The defaults are the app's own addresses, asked whether or not a row names them."""
    resp = await client.get(DISCOVER)

    assert resp.status_code == 200
    data = resp.json()
    by_type = {c["provider_type"]: c for c in data["candidates"]}
    assert set(by_type) == {"ollama", "llama"}
    assert by_type["ollama"]["base_url"] == "http://localhost:11434"
    assert by_type["llama"]["base_url"] == "http://127.0.0.1:8080/v1"
    assert all(c["source"] == "default" for c in data["candidates"])
    # Nothing answers (`_offline_availability`), so nothing is claimed to.
    assert data["running"] == []
    assert all(c["state"] == "down" for c in data["candidates"])


@pytest.mark.anyio
async def test_ollama_answering_is_reported_with_its_catalogue(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _answers_for(
        "http://localhost:11434/api/tags",
        {"models": [{"name": "phi4-mini:latest"}]},
        monkeypatch,
    )

    data = (await client.get(DISCOVER)).json()

    ollama = next(c for c in data["candidates"] if c["provider_type"] == "ollama")
    assert ollama["state"] == "healthy"
    assert ollama["models"] == ["phi4-mini:latest"]
    assert data["running"] == ["ollama"]


@pytest.mark.anyio
async def test_a_typed_address_is_reported_as_the_callers(
    client: AsyncClient, test_engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The LAN half: an address on another box, dialled once, marked `typed`."""
    typed = "http://127.0.0.1:18998/v1"
    await _row(test_engine, name="zz-discover-llama", provider_type="llama", base_url=typed)
    _answers_for(f"{typed}/models", {"data": [{"id": "qwen3-14b"}]}, monkeypatch)

    data = (await client.get(DISCOVER, params={"base_url": typed})).json()

    found = next(c for c in data["candidates"] if c["source"] == "typed")
    assert found["base_url"] == typed
    assert found["state"] == "healthy"
    assert found["models"] == ["qwen3-14b"]
    # A row already at that address is NAMED, so the tab cannot offer a duplicate.
    assert found["configured_as"] == "zz-discover-llama"


@pytest.mark.anyio
async def test_a_non_local_kind_is_refused(client: AsyncClient) -> None:
    resp = await client.get(
        DISCOVER, params={"base_url": "https://api.example.com/v1", "provider_type": "deepseek"}
    )

    assert resp.status_code == 400
    assert "not a local server kind" in resp.json()["detail"]


@pytest.mark.anyio
async def test_a_schemeless_address_is_refused(client: AsyncClient) -> None:
    resp = await client.get(DISCOVER, params={"base_url": "192.168.0.10:8080/v1"})

    assert resp.status_code == 400
    assert "http://" in resp.json()["detail"]
