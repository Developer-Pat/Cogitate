"""The rate card on Analytics / Costs — the rate beside the realised spend, and "Update prices".

What these tests pin (API tier, ASGI app):

* `GET /api/v1/analytics/costs` rows carry `provider` and a `rate` (per-1K prompt/completion, the
  off-peak tier where the vendor discounts by time of day, the vendor `source` URL);
* a model the public catalog does not know carries `rate: null` — the surface says "unknown",
  never $0;
* the response carries a top-level `price_catalog` block: the disclaimer wording + provenance
  (`loaded_at`, `source`, `source_revision`);
* `POST /api/v1/analytics/prices/refresh` awaits the catalog refetch and reports
  `{refreshed, model_count, reason, catalog}` — a reloaded map, or an unavailable fetch with its
  reason, never a crash.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers import price_catalog as pc
from app.infrastructure.database.models import Provider, ProviderModelCache, UsageLog

DEEPSEEK_ENTRY: Dict[str, Any] = {
    "input_cost_per_token": 3e-07,
    "output_cost_per_token": 1.2e-06,
    "source": "https://api-docs.deepseek.com/quick_start/pricing",
    "off_peak_pricing": {
        "input_cost_per_token": 1.5e-07,
        "output_cost_per_token": 6e-07,
        "windows": [
            {"hours_utc": ["00:00-01:00", "04:00-06:00", "10:00-00:00"], "weekdays": [1, 2, 3, 4, 5]},
            {"hours_utc": "00:00-00:00", "weekdays": [6, 7]},
        ],
    },
}

FIXTURE_MAP = {"deepseek/deepseek-flash": DEEPSEEK_ENTRY}


async def _seed_usage(session: AsyncSession, *, provider: str, model: str, cost: float = 0.00075) -> None:
    session.add(
        UsageLog(
            provider=provider,
            model=model,
            prompt_tokens=1000,
            completion_tokens=1000,
            total_tokens=2000,
            cost_usd=cost,
            success=True,
        )
    )
    await session.commit()


@pytest.mark.anyio
async def test_the_cost_row_carries_the_listed_rate_and_the_catalog_provenance(
    client: AsyncClient, test_session: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setattr(pc, "_price_map", lambda: FIXTURE_MAP)
    await _seed_usage(test_session, provider="deepseek", model="deepseek-flash")

    response = await client.get("/api/v1/analytics/costs?period=30d")

    assert response.status_code == 200, response.text
    body = response.json()
    row = next(r for r in body["cost_by_model"] if r["model"] == "deepseek-flash")
    assert row["provider"] == "deepseek"
    rate = row["rate"]
    assert rate["prompt_per_1k"] == pytest.approx(0.0003)
    assert rate["completion_per_1k"] == pytest.approx(0.0012)
    assert rate["off_peak"]["prompt_per_1k"] == pytest.approx(0.00015)
    assert rate["off_peak"]["completion_per_1k"] == pytest.approx(0.0006)
    assert rate["source"] == "https://api-docs.deepseek.com/quick_start/pricing"

    catalog = body["price_catalog"]
    assert catalog["disclaimer"] == pc.PRICE_CATALOG_DISCLAIMER
    for key in ("source", "loaded_at", "source_revision", "url"):
        assert key in catalog


@pytest.mark.anyio
async def test_a_model_the_catalog_does_not_know_has_a_null_rate(
    client: AsyncClient, test_session: AsyncSession, monkeypatch
) -> None:
    monkeypatch.setattr(pc, "_price_map", lambda: FIXTURE_MAP)
    await _seed_usage(test_session, provider="openrouter", model="zz-unknown/model-xyz")

    response = await client.get("/api/v1/analytics/costs?period=30d")

    assert response.status_code == 200, response.text
    row = next(r for r in response.json()["cost_by_model"] if r["model"] == "zz-unknown/model-xyz")
    assert row["rate"] is None


@pytest.mark.anyio
async def test_a_model_without_a_public_map_entry_takes_the_provider_catalogue_rate(
    client: AsyncClient, test_session: AsyncSession, monkeypatch
) -> None:
    """OpenRouter models are mostly not in the LiteLLM map — the provider's own cached catalogue
    price is the rate the app prices with, so the card shows THAT (origin provider_catalog)."""
    import uuid

    monkeypatch.setattr(pc, "_price_map", lambda: FIXTURE_MAP)
    provider_name = f"zz-sweep-rate-{uuid.uuid4().hex[:8]}"
    row = Provider(name=provider_name, provider_type="openrouter", base_url="https://x.example/v1", is_active=True, priority=50)
    test_session.add(row)
    await test_session.flush()
    test_session.add(
        ProviderModelCache(
            provider_id=row.id,
            model_id="vendor/model-x",
            name="vendor/model-x",
            pricing_prompt=5.25e-08,
            pricing_completion=1.5e-07,
            is_cached=True,
        )
    )
    await test_session.commit()
    await _seed_usage(test_session, provider=provider_name, model=f"{provider_name}/vendor/model-x", cost=0.0001)

    response = await client.get("/api/v1/analytics/costs?period=30d")

    assert response.status_code == 200, response.text
    body = response.json()
    entry = next(r for r in body["cost_by_model"] if r["model"].endswith("vendor/model-x"))
    rate = entry["rate"]
    assert rate["origin"] == pc.ORIGIN_PROVIDER_CATALOG
    assert rate["prompt_per_1k"] == pytest.approx(0.0000525)
    assert rate["completion_per_1k"] == pytest.approx(0.00015)


@pytest.mark.anyio
async def test_update_prices_reports_a_successful_reload(client: AsyncClient, monkeypatch) -> None:
    async def fake_refetch(url: str, **kwargs):
        assert "model_prices_and_context_window.json" in url
        return SimpleNamespace(model_count=7634)

    monkeypatch.setattr(pc, "_refetch_map", fake_refetch)

    response = await client.post("/api/v1/analytics/prices/refresh")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["refreshed"] is True
    assert body["model_count"] == 7634
    assert body["reason"] is None
    assert "disclaimer" in body["catalog"]


@pytest.mark.anyio
async def test_update_prices_reports_an_unavailable_fetch_honestly(
    client: AsyncClient, monkeypatch
) -> None:
    async def fake_refetch(url: str, **kwargs):
        return SimpleNamespace(reason="timed out after 20s")

    monkeypatch.setattr(pc, "_refetch_map", fake_refetch)

    response = await client.post("/api/v1/analytics/prices/refresh")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["refreshed"] is False
    assert body["model_count"] is None
    assert body["reason"] == "timed out after 20s"
