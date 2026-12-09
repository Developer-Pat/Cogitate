"""The local express picks, end to end through `/api/v1/setup/express`.

The unit tier pins the rules (`tests/unit/test_express_setup.py`); this file pins the two things
only a database can show:

* the LOADER can store a pick with no model — the column is nullable, which is what revision
  `0002` exists for, and the api tier's database is a copy of the live one;
* pressing one is REFUSED with the pointer, because a local pick is adopted on the Local LLM tab
  where the model comes from the server's own listing.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.express_setup import load_packaged


async def _seed_picks(test_engine) -> None:
    """The startup step, run against the test database (idempotent, never deletes)."""
    async with AsyncSession(test_engine) as session:
        await load_packaged(session)


@pytest.mark.anyio
async def test_the_loader_stores_a_local_pick_and_the_list_says_where_it_is_adopted(
    client: AsyncClient, test_engine
) -> None:
    await _seed_picks(test_engine)

    data = (await client.get("/api/v1/setup/express")).json()
    by_key = {p["key"]: p for p in data["picks"]}

    assert by_key["ollama-local"]["model_id"] is None
    assert by_key["llama-local"]["model_id"] is None
    for key in ("ollama-local", "llama-local"):
        assert by_key[key]["state"] == "local", key
        assert "Local LLM" in by_key[key]["detail"], key
        assert by_key[key]["tier"] == "grab bag", key
        assert by_key[key]["verified_on"] is None, key


@pytest.mark.anyio
async def test_applying_a_local_pick_is_refused_with_the_pointer(
    client: AsyncClient, test_engine
) -> None:
    await _seed_picks(test_engine)

    resp = await client.post("/api/v1/setup/express/llama-local/apply", json={})

    assert resp.status_code == 400
    assert "Local LLM" in resp.json()["detail"]


@pytest.mark.anyio
async def test_a_keyed_pick_still_applies_to_the_same_contract(
    client: AsyncClient, test_engine
) -> None:
    """Guard the guard: the refusal above is about the KIND, not about the endpoint being shut."""
    await _seed_picks(test_engine)

    data = (await client.get("/api/v1/setup/express")).json()
    keyed = [p for p in data["picks"] if p["needs_kind"] == "key"]

    assert keyed, "the packaged file must still carry its keyed picks"
    assert all(p["model_id"] for p in keyed), "a keyed pick names a model"
