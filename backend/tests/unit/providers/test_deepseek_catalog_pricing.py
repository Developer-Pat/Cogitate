"""DeepSeek's price comes from the public catalog — never a literal in `deepseek_client.py`.

The user's ruling (2026-12-20): outsource the price tracking. Direct DeepSeek publishes no price on
its API, so its `pricing_prompt/pricing_completion` (per-token, the cache column unit) is read from
`price_catalog.lookup("deepseek", id)` — and an id the catalog does not know is priced at 0.0 (the
cache's "no published price" convention), never at an invented number.

Plus the wiring: a usage row for a windowed model is billed at the TIER for the call's UTC time
(`price_for_call`), not at one cached scalar.
"""

from __future__ import annotations

from typing import Any, Dict

import pytest

from app.domain.providers import price_catalog as pc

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


def test_the_metadata_carries_no_price_literals() -> None:
    from app.domain.providers.deepseek_client import DEEPSEEK_MODEL_METADATA

    for model_id, entry in DEEPSEEK_MODEL_METADATA.items():
        price_keys = [key for key in entry if key.startswith("pricing")]
        assert price_keys == [], f"{model_id} still carries price literals: {price_keys}"


def test_transform_takes_pricing_from_the_public_catalog(monkeypatch) -> None:
    from app.domain.providers.deepseek_client import DeepseekClient

    monkeypatch.setattr(pc, "_price_map", lambda: FIXTURE_MAP)
    client = DeepseekClient("test-key")

    model = client._transform_model({"id": "deepseek-flash"})

    assert model["pricing_prompt"] == pytest.approx(3e-07)
    assert model["pricing_completion"] == pytest.approx(1.2e-06)


def test_transform_does_not_invent_a_price_for_an_unknown_model(monkeypatch) -> None:
    from app.domain.providers.deepseek_client import DeepseekClient

    monkeypatch.setattr(pc, "_price_map", lambda: FIXTURE_MAP)
    client = DeepseekClient("test-key")

    model = client._transform_model({"id": "deepseek-mystery"})

    assert model["pricing_prompt"] == 0.0
    assert model["pricing_completion"] == 0.0


# ── the usage row is billed at the call's tier ───────────────────────────────────────────────────

class _StubDb:
    def __init__(self) -> None:
        self.added: list[Any] = []

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


@pytest.mark.anyio
async def test_log_usage_bills_the_tier_resolved_for_the_call(monkeypatch) -> None:
    from app.domain.chat.services import ChatService
    from app.domain.providers import cache_service

    async def fake_pricing(self, db, provider, model):
        return {"prompt": 0.00014, "completion": 0.00028}  # the old stale scalar

    monkeypatch.setattr(cache_service.ProviderModelCacheService, "pricing_for_model", fake_pricing)

    seen: Dict[str, Any] = {}

    def fake_price_for_call(provider, model, cache_pricing=None, *, at=None, provider_type=None):
        seen["args"] = (provider, model, cache_pricing)
        return {"prompt": 0.00015, "completion": 0.0006}  # off-peak

    monkeypatch.setattr(pc, "price_for_call", fake_price_for_call)

    db = _StubDb()
    service = ChatService(db)  # type: ignore[arg-type]
    await service._log_usage(
        provider="deepseek",
        model="deepseek-flash",
        prompt_tokens=1000,
        completion_tokens=1000,
        total_tokens=2000,
        response_time_ms=12,
        success=True,
        session_id=1,
        agent_id=1,
    )

    assert seen["args"] == ("deepseek", "deepseek-flash", {"prompt": 0.00014, "completion": 0.00028})
    log = db.added[0]
    # 1000 prompt tokens at $0.00015/1K + 1000 completion tokens at $0.0006/1K
    assert log.cost_usd == pytest.approx(0.00075)
