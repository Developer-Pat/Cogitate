"""`PUT /providers/default` must move the CAPABILITIES, not only the row.

The resolver's ladder (`domain/providers/capabilities.py:17-31`) takes a capability's configured
candidates BEFORE the global default row. So on an install whose chains are configured — which the
express pick and the setup accept both create — writing the default row alone changes the rung
nobody reaches: the page reports "Default model saved" and chat keeps answering from the previous
model, silently. That is the silence the first genuine install met on its first message.

The rewrite is bounded: only ENABLED `llm` capabilities, and only when the request names a model.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.capabilities import resolve
from app.infrastructure.database.models import Capability, CapabilityService, Provider

MODEL = "deepseek/deepseek-v4-flash"


@pytest.fixture
async def world(test_engine) -> dict[str, int]:
    """Two providers, and the four kinds of capability a rewrite must treat differently.

    The harness may already have seeded the standard capability rows, so they are REUSED by key
    rather than inserted again (a second `chat` row is a UNIQUE violation, not a fixture detail).
    """
    async with AsyncSession(test_engine, expire_on_commit=False) as session:
        await session.execute(delete(CapabilityService))

        old = Provider(
            name="old-row",
            provider_type="openrouter",
            is_active=True,
            config={"default_model": "old/model"},
        )
        new = Provider(name="new-row", provider_type="deepseek", is_active=True)
        session.add_all([old, new])
        await session.commit()

        async def capability(key: str, kind: str, enabled: bool) -> Capability:
            row = (
                await session.execute(select(Capability).where(Capability.key == key))
            ).scalar_one_or_none()
            if row is None:
                row = Capability(key=key, label=key, kind=kind, enabled=enabled)
                session.add(row)
            else:
                row.kind = kind
                row.enabled = enabled
            await session.commit()
            return row

        chat = await capability("chat", "llm", True)
        title = await capability("title", "llm", True)
        memory = await capability("memory", "llm", False)
        speech = await capability("tts", "speech", True)

        session.add_all(
            [
                CapabilityService(capability_id=c.id, ordinal=0, provider_id=old.id, model="old/model", enabled=True)
                for c in (chat, title, memory)
            ]
            + [
                CapabilityService(capability_id=speech.id, ordinal=0, service_name="edge", enabled=True),
            ]
        )
        await session.commit()

        return {"old": old.id, "new": new.id, "memory": memory.id, "speech": speech.id}


async def _chain(db: AsyncSession, capability_id: int) -> list[CapabilityService]:
    return list(
        (
            await db.execute(
                select(CapabilityService).where(CapabilityService.capability_id == capability_id)
            )
        ).scalars().all()
    )


class TestDefaultProviderRewritesTheChains:
    @pytest.mark.anyio
    async def test_save_moves_every_enabled_llm_capability(self, client: AsyncClient, test_engine, world) -> None:
        resp = await client.put(
            "/api/v1/providers/default",
            json={"provider_id": world["new"], "model": MODEL},
        )
        assert resp.status_code == 200, resp.text

        async with AsyncSession(test_engine, expire_on_commit=False) as db:
            for key in ("chat", "title"):
                resolved = await resolve(db, key)
                assert resolved.candidates, f"{key} resolved to nothing"
                primary = resolved.candidates[0]
                assert primary.provider_id == world["new"], f"{key} still points at the old row"
                assert primary.model == MODEL

            # a capability switched OFF is not part of "the install's model"
            memory = await _chain(db, world["memory"])
            assert [row.provider_id for row in memory] == [world["old"]]
            # and a non-llm family keeps its own answer
            speech = await _chain(db, world["speech"])
            assert [row.service_name for row in speech] == ["edge"]

    @pytest.mark.anyio
    async def test_a_request_naming_no_model_leaves_the_chains_alone(
        self, client: AsyncClient, test_engine, world
    ) -> None:
        resp = await client.put(
            "/api/v1/providers/default",
            json={"provider_id": world["new"]},
        )
        assert resp.status_code == 200, resp.text

        async with AsyncSession(test_engine, expire_on_commit=False) as db:
            chat = (
                await db.execute(
                    select(CapabilityService).join(Capability).where(Capability.key == "chat")
                )
            ).scalars().all()
            assert [row.provider_id for row in chat] == [world["old"]], (
                "with no model named there is nothing to point the chain at"
            )
