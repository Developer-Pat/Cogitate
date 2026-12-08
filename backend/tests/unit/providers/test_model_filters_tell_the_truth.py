"""The model filters must tell the truth about OpenRouter rows.

Measured 2026-12-08 against OpenRouter's live catalogue (476 models):

- **`function_calling` is not a field OpenRouter sends** — 0 of 476 rows carry it, so the
  column was `False` for every row and `capabilities=function_calling` on `/models/browse`
  matched NOTHING. The truth is in `supported_parameters` (`"tools"`, 419 of 476).
- **`free_only` matched EVERYTHING on a cache hit**: the browser always reads the cache, and the
  cached shape nests prices as `pricing: {prompt, completion}` while the filter reads the flat
  `pricing_prompt`/`pricing_completion`, which are therefore `None` → `None == 0` is False…
  except the filter's `m.get("pricing_prompt", 0)` default, which reads as 0/0 = free.

13 models are free AND tool-capable, and those are the ones a stranger at Setup needs to find.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.cache_service import provider_model_cache_service
from app.domain.providers.model_browser_service import ModelBrowserFilters, ModelBrowserService
from app.domain.providers.openrouter_client import OpenRouterClient
from app.infrastructure.database.models import Provider, ProviderModelCache

BROWSER = ModelBrowserService()


def raw_model(model_id: str, *, prompt: str, completion: str, tools: bool) -> dict:
    """An OpenRouter catalogue row, as its API sends it."""
    row = {
        "id": model_id,
        "name": f"Vendor: {model_id}",
        "context_length": 131072,
        "pricing": {"prompt": prompt, "completion": completion},
        "architecture": {"modality": "text->text"},
        "supported_parameters": (
            ["tools", "tool_choice", "structured_outputs"] if tools else ["max_tokens"]
        ),
    }
    return row


class TestOpenRouterTransform:
    def test_tools_come_from_supported_parameters(self) -> None:
        client = OpenRouterClient(api_key="test")
        with_tools = client._transform_model(raw_model("vendor/a", prompt="0.000001", completion="0.000002", tools=True))
        without = client._transform_model(raw_model("vendor/b", prompt="0.000001", completion="0.000002", tools=False))

        assert with_tools["function_calling"] is True
        assert without["function_calling"] is False
        assert with_tools["supported_parameters"] == ["tools", "tool_choice", "structured_outputs"]

    def test_free_means_both_prices_are_zero(self) -> None:
        client = OpenRouterClient(api_key="test")
        free = client._transform_model(raw_model("vendor/free:free", prompt="0", completion="0", tools=True))
        paid = client._transform_model(raw_model("vendor/paid", prompt="0.000001", completion="0", tools=True))

        assert free["is_free"] is True
        assert paid["is_free"] is False


class TestFreeOnlyFilter:
    def test_nested_pricing_free_model_is_kept(self) -> None:
        models = [{"id": "a", "name": "a", "pricing": {"prompt": 0.0, "completion": 0.0}}]
        assert BROWSER._apply_filters(models, ModelBrowserFilters(free_only=True)) == models

    def test_nested_pricing_paid_model_is_dropped(self) -> None:
        """The cached shape carries prices only under `pricing` — reading the flat fields alone
        left the default `0` in place, so every paid model read as free."""
        models = [{"id": "b", "name": "b", "pricing": {"prompt": 0.000001, "completion": 0.000002}}]
        assert BROWSER._apply_filters(models, ModelBrowserFilters(free_only=True)) == []


class TestCapabilityFilter:
    def test_tools_in_supported_parameters_counts_as_function_calling(self) -> None:
        models = [
            {"id": "a", "name": "a", "function_calling": False, "supported_parameters": ["tools"]},
            {"id": "b", "name": "b", "function_calling": False, "supported_parameters": ["max_tokens"]},
        ]
        kept = BROWSER._apply_filters(models, ModelBrowserFilters(capabilities=["function_calling"]))
        assert [m["id"] for m in kept] == ["a"]


class TestCachedShape:
    async def test_cache_read_serves_one_shape(self, test_engine) -> None:
        """The cached read must carry the flat price fields and the derived capability, or every
        consumer written against the FRESH shape reads `None` (or a free default) after a restart."""
        async with AsyncSession(test_engine, expire_on_commit=False) as session:
            provider = Provider(name="cache-shape", provider_type="openrouter", is_active=True)
            session.add(provider)
            await session.commit()
            await session.refresh(provider)

            session.add(
                ProviderModelCache(
                    provider_id=provider.id,
                    model_id="vendor/modd",
                    name="Vendor: modd",
                    display_name="Vendor: modd",
                    context_length=131072,
                    pricing_prompt=0.0,
                    pricing_completion=0.0,
                    function_calling=False,  # the stale column — the raw payload is the truth
                    raw_data={
                        "id": "vendor/modd",
                        "name": "Vendor: modd",
                        "_raw": raw_model("vendor/modd", prompt="0", completion="0", tools=True),
                    },
                )
            )
            await session.commit()

            models = await provider_model_cache_service.get_cached_models(session, provider.id)

        assert models is not None
        row = models[0]
        assert row["pricing_prompt"] == 0.0
        assert row["pricing_completion"] == 0.0
        assert row["is_free"] is True
        assert row["function_calling"] is True, "tools in the raw payload must win over a stale column"
