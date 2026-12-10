"""`POST /providers/local/adopt` — the first-run press, and the retirement it replaces.

The read half (`/local/discover`) is pinned in `test_local_discovery_api.py`; this file pins what the
PRESS does, because "the chat chain resolves" is the whole point of the door:

* the provider row exists at the address that was dialled, carrying the chosen model;
* EVERY enabled `llm` capability names that one row+model (the chain-rewrite ruling — an install
  with explicit chains would otherwise keep answering from its old model), while a `speech`
  capability and a DISABLED llm row are left alone;
* the row is the install's default;
* a second press at the same address REUSES the row instead of duplicating it;
* a kind, address or model that cannot be dialled is refused.

And the retirement: `POST /providers/initialize-default` no longer exists, so no surface can seed a
provider row behind the user's back.

The capabilities are SEEDED HERE rather than inherited from the copied database: every ORM table is
truncated between tests, so a test that depended on the copy's rows would pass only when it happened
to run first (measured — the first version of this file did exactly that).
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.infrastructure.database.models import Capability, Provider

ADOPT = "/api/v1/providers/local/adopt"
ADDRESS = "http://127.0.0.1:18997/v1"

#: What the press must MOVE — and what it must not.
MOVED = ("zz-adopt-chat", "zz-adopt-title")
UNTOUCHED = ("zz-adopt-speech", "zz-adopt-off")


async def _seed_capabilities(test_engine) -> None:
    """Two enabled llm rows, a speech row and a DISABLED llm row."""
    async with AsyncSession(test_engine) as session:
        session.add_all(
            [
                Capability(key=MOVED[0], label="Adopt chat", kind="llm", enabled=True),
                Capability(key=MOVED[1], label="Adopt title", kind="llm", enabled=True),
                Capability(key=UNTOUCHED[0], label="Speech", kind="speech", enabled=True),
                Capability(key=UNTOUCHED[1], label="Off", kind="llm", enabled=False),
            ]
        )
        await session.commit()


async def _chain(test_engine, key: str) -> list[tuple[int | None, str | None]]:
    async with AsyncSession(test_engine) as session:
        cap = (
            await session.execute(
                select(Capability)
                .options(selectinload(Capability.services))
                .where(Capability.key == key)
            )
        ).scalar_one()
        return [(s.provider_id, s.model) for s in sorted(cap.services, key=lambda s: s.ordinal)]


async def _row_at(test_engine, address: str) -> Provider | None:
    async with AsyncSession(test_engine) as session:
        rows = (
            (await session.execute(select(Provider).where(Provider.base_url == address)))
            .scalars()
            .all()
        )
        return rows[0] if len(rows) == 1 else None


@pytest.mark.anyio
async def test_adopting_writes_the_row_every_chain_and_the_default(
    client: AsyncClient, test_engine
) -> None:
    await _seed_capabilities(test_engine)

    resp = await client.post(
        ADOPT,
        json={"provider_type": "llama", "base_url": ADDRESS, "model": "zz-adopt-8b"},
    )

    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["adopted"] == {
        "provider_type": "llama",
        "base_url": ADDRESS,
        "model": "zz-adopt-8b",
    }
    assert "readiness" in body, "the caller must see the verdict the press produced"

    row = await _row_at(test_engine, ADDRESS)
    assert row is not None, "no provider row was written at the address"
    assert (row.config or {})["default_model"] == "zz-adopt-8b"
    assert row.is_default is True

    for key in MOVED:
        assert await _chain(test_engine, key) == [(row.id, "zz-adopt-8b")], key
    for key in UNTOUCHED:
        assert await _chain(test_engine, key) == [], f"{key} was rewritten and should not have been"


@pytest.mark.anyio
async def test_a_second_press_at_the_same_address_reuses_the_row(
    client: AsyncClient, test_engine
) -> None:
    await client.post(
        ADOPT, json={"provider_type": "llama", "base_url": ADDRESS, "model": "zz-adopt-8b"}
    )
    first = await _row_at(test_engine, ADDRESS)

    resp = await client.post(
        ADOPT, json={"provider_type": "llama", "base_url": ADDRESS, "model": "zz-adopt-14b"}
    )

    assert resp.status_code == 200, resp.text
    second = await _row_at(test_engine, ADDRESS)
    assert second is not None and first is not None
    assert second.id == first.id, "the press duplicated a row that already existed"
    assert (second.config or {})["default_model"] == "zz-adopt-14b"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "payload",
    [
        {"provider_type": "deepseek", "base_url": ADDRESS, "model": "x"},
        {"provider_type": "llama", "base_url": "127.0.0.1:8080/v1", "model": "x"},
        {"provider_type": "llama", "base_url": ADDRESS, "model": "   "},
    ],
    ids=["not-a-local-kind", "schemeless-address", "empty-model"],
)
async def test_a_press_that_cannot_be_dialled_is_refused(
    client: AsyncClient, payload: dict
) -> None:
    resp = await client.post(ADOPT, json=payload)

    assert resp.status_code == 400


@pytest.mark.anyio
async def test_the_bootstrap_endpoint_is_retired(client: AsyncClient) -> None:
    """Nothing may seed a provider row on its own any more — the press is the only writer."""
    resp = await client.post("/api/v1/providers/initialize-default")

    # The path now only matches `GET /providers/{provider_id}` (with "initialize-default" as the
    # id), so the press is refused by METHOD rather than as a missing path. Either answer is the
    # point: there is no working endpoint here.
    assert resp.status_code in (404, 405)


def test_the_bootstrap_service_is_retired() -> None:
    """The mechanism itself is gone, not merely unrouted."""
    from app.domain.providers.config_service import DefaultProviderService

    assert not hasattr(DefaultProviderService, "initialize_default_provider")
