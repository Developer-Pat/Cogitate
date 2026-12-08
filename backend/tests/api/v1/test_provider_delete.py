"""DELETE /providers/managed/{id} must actually delete — proved by the RE-READ, not the 204.

The 204 is what a broken handler also returns: the row only disappears if someone reads for it
again. Measured on the first genuine install (2026-12-08): the endpoint answered 204 and both the
list and the database still held the row.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import Provider


@pytest.fixture
async def one_provider(test_engine) -> int:
    async with AsyncSession(test_engine) as session:
        row = Provider(
            name="delete-test",
            provider_type="openrouter",
            base_url="https://x.test",
            is_active=True,
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row.id


class TestDeleteManagedProvider:
    @pytest.mark.anyio
    async def test_delete_then_reread(self, client: AsyncClient, test_engine, one_provider: int) -> None:
        resp = await client.delete(f"/api/v1/providers/managed/{one_provider}")
        assert resp.status_code == 204

        # The assertion that catches the class: read it again.
        resp = await client.get(f"/api/v1/providers/managed/{one_provider}")
        assert resp.status_code == 404, f"row survived the delete: {resp.json()}"

        async with AsyncSession(test_engine) as session:
            row = await session.get(Provider, one_provider)
            assert row is None, "row survived the delete in the database"

    @pytest.mark.anyio
    async def test_delete_absent_provider_is_404(self, client: AsyncClient) -> None:
        resp = await client.delete("/api/v1/providers/managed/999999")
        assert resp.status_code == 404
