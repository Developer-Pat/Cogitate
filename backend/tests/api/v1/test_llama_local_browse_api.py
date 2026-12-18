"""The local llama.cpp row's model browse — keyless, by the CLASS not by its name.

The Setup tab's Local LLM adopt creates a row with `provider_type="llama"` named after the
address it dialled (`llama-192-168-0-3`). The browse endpoint used to require an API key from
every row except `ollama`/`ollama_cloud` and a literal name `llama` — so the adopted row was
refused with "API key not configured" (measured 2026-12-18 in the clean-room container).
"""

import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession

from tests import conftest as cf


@pytest.fixture
async def llama_local_provider(test_engine) -> int:
    """A local-class llama.cpp row as the Setup adopt writes it — no key, off the loopback."""
    async with AsyncSession(test_engine) as session:
        provider = await cf.get_or_create_provider(
            session,
            name="llama-192-168-0-3",
            provider_type="llama",
            base_url="http://192.168.0.3:8080/v1",
            is_active=True,
        )
        provider_id = provider.id
        await session.commit()
        return provider_id


class TestLlamaLocalBrowseAPI:
    @pytest.mark.anyio
    async def test_local_llama_row_browses_without_a_key(
        self, client: AsyncClient, llama_local_provider: int
    ) -> None:
        from app.api.v1.providers.models_router import provider_discovery_service

        fake = {
            "models": [
                {
                    "id": "llama-models/Bonsai-27B-Q1_0.gguf",
                    "name": "llama-models/Bonsai-27B-Q1_0.gguf",
                    "display_name": "Bonsai-27B-Q1_0.gguf",
                    "description": "Local model",
                }
            ],
            "from_cache": False,
        }
        with patch.object(
            provider_discovery_service,
            "discover_openai_compat_models",
            new=AsyncMock(return_value=fake),
        ):
            response = await client.get(
                f"/api/v1/providers/{llama_local_provider}/models/browse?page_size=10"
            )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["models"][0]["id"] == "llama-models/Bonsai-27B-Q1_0.gguf"
