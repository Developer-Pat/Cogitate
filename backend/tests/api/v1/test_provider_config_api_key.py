"""POST /providers/config/{id}/api-key must mean STORED — a local row has no env var.

Measured on `ghcr.io/developer-pat/cogitate:0.1.8` (2026-12-31): a llama-typed row answered 204
to POST .../api-key with a dummy key, then GET .../api-key answered `api_key_configured: false`
and `.env` was unchanged — `ProviderConfigService.set_api_key` writes only when the provider type
maps to an `.env` variable, and a local type maps to none. The managed twin
(`PUT /providers/managed/{id}/key`) already refuses with 400; the config route answered 204.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.env_key_store import env_key_store
from app.infrastructure.database.models import Provider


@pytest.fixture
def tmp_env(monkeypatch, tmp_path):
    """Point the EnvKeyStore singleton at a temp .env (never the real one)."""
    env = tmp_path / ".env"
    env.write_text("# test env\n")
    monkeypatch.setattr(env_key_store, "env_path", env)
    return env


@pytest.fixture
async def two_providers(test_engine) -> tuple[int, int]:
    """A local (llama) row and a keyed (deepseek) row."""
    async with AsyncSession(test_engine) as session:
        llama = Provider(
            name="cfg-key-llama",
            provider_type="llama",
            base_url="http://host.docker.internal:8080/v1",
            is_active=True,
        )
        deepseek = Provider(
            name="cfg-key-deepseek",
            provider_type="deepseek",
            base_url="https://api.deepseek.com",
            is_active=False,
        )
        session.add_all([llama, deepseek])
        await session.commit()
        await session.refresh(llama)
        await session.refresh(deepseek)
        return llama.id, deepseek.id


class TestProviderConfigApiKey:
    @pytest.mark.anyio
    async def test_local_row_refuses_and_writes_nothing(
        self, client: AsyncClient, two_providers: tuple[int, int], tmp_env
    ) -> None:
        llama_id, _ = two_providers
        resp = await client.post(
            f"/api/v1/providers/config/{llama_id}/api-key",
            json={"api_key": "sk-dummy-local"},
        )
        assert resp.status_code == 400, resp.text
        assert "llama" in resp.json()["detail"]
        assert "sk-dummy-local" not in tmp_env.read_text()

        status = await client.get(f"/api/v1/providers/config/{llama_id}/api-key")
        assert status.json()["api_key_configured"] is False

    @pytest.mark.anyio
    async def test_keyed_row_stores_and_reads_back(
        self, client: AsyncClient, two_providers: tuple[int, int], tmp_env
    ) -> None:
        _, deepseek_id = two_providers
        resp = await client.post(
            f"/api/v1/providers/config/{deepseek_id}/api-key",
            json={"api_key": "sk-test-key"},
        )
        assert resp.status_code == 204
        assert "DEEPSEEK_API_KEY=sk-test-key" in tmp_env.read_text()

        status = await client.get(f"/api/v1/providers/config/{deepseek_id}/api-key")
        assert status.json()["api_key_configured"] is True

    @pytest.mark.anyio
    async def test_absent_provider_is_404(self, client: AsyncClient) -> None:
        resp = await client.post(
            "/api/v1/providers/config/999999/api-key",
            json={"api_key": "sk-x"},
        )
        assert resp.status_code == 404
