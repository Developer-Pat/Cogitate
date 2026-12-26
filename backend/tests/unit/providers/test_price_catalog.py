"""THE PRICE CATALOG — the one read of the public price map (LiteLLM), and its time tiers.

The public catalog is the installed `litellm.model_cost` map (third-party data that ships with
the package; refreshed at import and on demand). What these tests pin:

* **lookup forms** — a stored model string may be bare (`deepseek-flash`), provider-prefixed
  (`deepseek/deepseek-flash`), tilde-escaped (`~deepseek/…`), or an OpenRouter `vendor/model`
  id that must be prefixed with the provider (`openrouter/mistralai/…`); all find the entry;
* **unknown is None** — no entry, or an entry with no rate fields, never an invented 0;
* **the DeepSeek two-tier** — the entry's `off_peak_pricing` is carried beside the base (peak)
  rate, and `rate_at` picks off-peak inside the window and the base rate outside it, per
  LiteLLM's own window contract: `hours_utc` "HH:MM-HH:MM" (a window may wrap past midnight; an
  equal-ended window is the whole day), `weekdays` ISO-8601 (1=Monday..7=Sunday) or English day
  names, a top-level `hours_utc` applies to every day, union of rules, `weekday_timezone` for the
  calendar day (default UTC);
* **provenance** — `catalog_info` reports where the map came from and when it was loaded;
* **refresh** — `refresh` awaits LiteLLM's refetch and reports Reloaded / Unavailable honestly.
"""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.domain.providers import price_catalog as pc

# DeepSeek's live entry shape (litellm 1.113.4): base = the PEAK rate, off_peak = half, windows =
# Mon-Fri the complement of 01:00-04:00 & 06:00-10:00 UTC, plus all weekend.
DEEPSEEK_ENTRY = {
    "input_cost_per_token": 3e-07,
    "output_cost_per_token": 1.2e-06,
    "cache_read_input_token_cost": 6e-09,
    "source": "https://api-docs.deepseek.com/quick_start/pricing",
    "off_peak_pricing": {
        "input_cost_per_token": 1.5e-07,
        "output_cost_per_token": 6e-07,
        "cache_read_input_token_cost": 3e-09,
        "windows": [
            {"hours_utc": ["00:00-01:00", "04:00-06:00", "10:00-00:00"], "weekdays": [1, 2, 3, 4, 5]},
            {"hours_utc": "00:00-00:00", "weekdays": [6, 7]},
        ],
    },
}

FIXTURE_MAP = {
    "deepseek/deepseek-flash": DEEPSEEK_ENTRY,
    "deepseek/deepseek-v4-pro": {**DEEPSEEK_ENTRY, "input_cost_per_token": 1.32e-06, "output_cost_per_token": 3.96e-06},
    "openrouter/mistralai/mistral-5-nano": {
        "input_cost_per_token": 5.25e-08,
        "output_cost_per_token": 1.5e-07,
        "source": "https://openrouter.ai/models",
    },
    "some-unpriced-model": {"input_cost_per_token": None, "output_cost_per_token": None},
}


@pytest.fixture(autouse=True)
def _fixture_map(monkeypatch):
    monkeypatch.setattr(pc, "_price_map", lambda: FIXTURE_MAP)


# ── lookup ───────────────────────────────────────────────────────────────────────────────────────

def test_lookup_by_bare_id_finds_the_provider_prefixed_entry() -> None:
    quote = pc.lookup("deepseek", "deepseek-flash")

    assert quote is not None
    assert quote.key == "deepseek/deepseek-flash"
    assert quote.prompt_per_1k == pytest.approx(0.0003)
    assert quote.completion_per_1k == pytest.approx(0.0012)
    assert quote.source == "https://api-docs.deepseek.com/quick_start/pricing"
    assert quote.off_peak is not None
    assert quote.off_peak.prompt_per_1k == pytest.approx(0.00015)
    assert quote.off_peak.completion_per_1k == pytest.approx(0.0006)


def test_lookup_accepts_the_prefixed_and_the_tilde_stored_forms() -> None:
    prefixed = pc.lookup("deepseek", "deepseek/deepseek-flash")
    tilde = pc.lookup("deepseek", "~deepseek/deepseek-flash")

    assert prefixed is not None and prefixed.key == "deepseek/deepseek-flash"
    assert tilde is not None and tilde.key == "deepseek/deepseek-flash"


def test_lookup_prefixes_an_openrouter_vendor_model() -> None:
    quote = pc.lookup("openrouter", "mistralai/mistral-5-nano")

    assert quote is not None
    assert quote.key == "openrouter/mistralai/mistral-5-nano"
    assert quote.prompt_per_1k == pytest.approx(0.0000525)
    assert quote.off_peak is None


def test_unknown_or_unpriced_models_are_none_never_zero() -> None:
    assert pc.lookup("deepseek", "no-such-model") is None
    assert pc.lookup("deepseek", "some-unpriced-model") is None


# ── the DeepSeek two-tier clock ──────────────────────────────────────────────────────────────────

def _at(day: int, hour: int, minute: int = 0) -> datetime:
    """A December 2026 UTC moment — 2026-12-07 is a Monday."""
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


def test_peak_inside_the_working_day_uses_the_base_rate() -> None:
    quote = pc.lookup("deepseek", "deepseek-flash")
    assert quote is not None

    for moment in (_at(7, 1, 0), _at(7, 3, 59), _at(7, 6, 0), _at(7, 9, 59)):
        prompt, completion, tier = pc.rate_at(quote, moment)
        assert tier == "peak", moment
        assert prompt == pytest.approx(0.0003)
        assert completion == pytest.approx(0.0012)


def test_off_peak_windows_use_the_discounted_rate_at_the_edges() -> None:
    quote = pc.lookup("deepseek", "deepseek-flash")
    assert quote is not None

    # 00:59 inside 00:00-01:00; 01:00 is peak; 04:00 opens the next window; 10:00 opens the
    # long evening window; 23:59 still inside it.
    for moment in (_at(7, 0, 59), _at(7, 5, 0), _at(7, 10, 0), _at(7, 23, 59)):
        prompt, completion, tier = pc.rate_at(quote, moment)
        assert tier == "off_peak", moment
        assert prompt == pytest.approx(0.00015)
        assert completion == pytest.approx(0.0006)


def test_the_whole_weekend_is_off_peak() -> None:
    quote = pc.lookup("deepseek", "deepseek-flash")
    assert quote is not None

    for moment in (_at(12, 2, 0), _at(13, 23, 59)):  # Saturday, Sunday
        _prompt, _completion, tier = pc.rate_at(quote, moment)
        assert tier == "off_peak", moment


def test_a_model_without_off_peak_always_returns_the_base_rate() -> None:
    quote = pc.lookup("openrouter", "mistralai/mistral-5-nano")
    assert quote is not None

    prompt, completion, tier = pc.rate_at(quote, _at(12, 2, 0))

    assert tier == "standard"
    assert prompt == pytest.approx(0.0000525)
    assert completion == pytest.approx(0.00015)


def test_an_equal_ended_window_covers_the_whole_day_and_a_wrapping_window_is_read() -> None:
    quote = pc.PriceQuote(
        key="x/x",
        prompt_per_1k=2.0,
        completion_per_1k=4.0,
        source=None,
        off_peak=pc.OffPeakQuote(
            prompt_per_1k=1.0,
            completion_per_1k=2.0,
            hours_utc=["22:00-02:00"],
            windows=(),
            weekday_timezone="UTC",
        ),
    )
    assert pc.rate_at(quote, _at(7, 23, 0))[2] == "off_peak"
    assert pc.rate_at(quote, _at(7, 1, 59))[2] == "off_peak"
    assert pc.rate_at(quote, _at(7, 2, 0))[2] == "peak"

    whole_day = pc.PriceQuote(
        key="y/y", prompt_per_1k=2.0, completion_per_1k=4.0, source=None,
        off_peak=pc.OffPeakQuote(prompt_per_1k=1.0, completion_per_1k=2.0, hours_utc="00:00-00:00", windows=(), weekday_timezone="UTC"),
    )
    assert pc.rate_at(whole_day, _at(7, 12, 0))[2] == "off_peak"


def test_weekday_names_are_accepted_and_the_weekday_timezone_is_honoured() -> None:
    quote = pc.PriceQuote(
        key="z/z",
        prompt_per_1k=2.0,
        completion_per_1k=4.0,
        source=None,
        off_peak=pc.OffPeakQuote(
            prompt_per_1k=1.0,
            completion_per_1k=2.0,
            hours_utc=None,
            windows=({"hours_utc": "00:00-00:00", "weekdays": ["Sat", "Sun"]},),
            weekday_timezone="UTC",
        ),
    )
    # 2026-12-07 = Monday → the weekend rule does not match; 2026-12-12 = Saturday → matches.
    assert pc.rate_at(quote, _at(7, 12, 0))[2] == "peak"
    assert pc.rate_at(quote, _at(12, 12, 0))[2] == "off_peak"


# ── the rate card (the display shape) ────────────────────────────────────────────────────────────

def test_rate_card_prefers_the_provider_catalogue_for_a_model_without_a_schedule() -> None:
    card = pc.rate_card("openrouter", "mistralai/mistral-5-nano", {"prompt": 0.0000525, "completion": 0.00015})

    assert card is not None
    assert card["origin"] == pc.ORIGIN_PROVIDER_CATALOG
    assert card["prompt_per_1k"] == pytest.approx(0.0000525)
    assert card["completion_per_1k"] == pytest.approx(0.00015)
    assert card["off_peak"] is None


def test_rate_card_shows_the_public_map_with_tiers_for_a_windowed_model() -> None:
    card = pc.rate_card("deepseek", "deepseek-flash", {"prompt": 0.00014, "completion": 0.00028})

    assert card is not None
    assert card["origin"] == pc.ORIGIN_PUBLIC_CATALOG
    assert card["prompt_per_1k"] == pytest.approx(0.0003)
    assert card["completion_per_1k"] == pytest.approx(0.0012)
    assert card["off_peak"]["prompt_per_1k"] == pytest.approx(0.00015)
    assert card["off_peak"]["completion_per_1k"] == pytest.approx(0.0006)
    assert card["source"] == "https://api-docs.deepseek.com/quick_start/pricing"


def test_rate_card_falls_to_the_public_map_and_says_unknown_when_nothing_prices_it() -> None:
    from_map = pc.rate_card("openrouter", "mistralai/mistral-5-nano", None)
    assert from_map is not None
    assert from_map["origin"] == pc.ORIGIN_PUBLIC_CATALOG

    assert pc.rate_card("deepseek", "no-such-model", None) is None


# ── provenance and refresh ───────────────────────────────────────────────────────────────────────

def test_catalog_info_carries_the_source_and_the_load_time(monkeypatch) -> None:
    monkeypatch.setattr(
        pc,
        "_source_info",
        lambda: {
            "source": "remote",
            "url": "https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json",
            "is_env_forced": False,
            "fallback_reason": None,
            "loaded_at": "2026-12-20T13:49:31.216721+00:00",
            "source_revision": "69e678fabf8b7bf8a9284abe946d630e49c0e4d3",
            "etag": 'W/"abc"',
        },
    )

    info = pc.catalog_info()

    assert info["source"] == "remote"
    assert info["loaded_at"] == "2026-12-20T13:49:31.216721+00:00"
    assert info["source_revision"] == "69e678fabf8b7bf8a9284abe946d630e49c0e4d3"
    assert info["disclaimer"] == pc.PRICE_CATALOG_DISCLAIMER


@pytest.mark.anyio
async def test_refresh_reports_a_successful_reload(monkeypatch) -> None:
    async def fake_refetch(url: str, **kwargs):
        assert "model_prices_and_context_window.json" in url
        return SimpleNamespace(model_count=7634)

    monkeypatch.setattr(pc, "_refetch_map", fake_refetch)
    monkeypatch.setattr(pc, "catalog_info", lambda: {"source": "remote", "loaded_at": "now"})

    result = await pc.refresh()

    assert result["refreshed"] is True
    assert result["model_count"] == 7634
    assert result["reason"] is None
    assert result["catalog"]["source"] == "remote"


@pytest.mark.anyio
async def test_refresh_reports_an_unavailable_fetch_with_its_reason(monkeypatch) -> None:
    async def fake_refetch(url: str, **kwargs):
        return SimpleNamespace(reason="timed out after 20s")

    monkeypatch.setattr(pc, "_refetch_map", fake_refetch)
    monkeypatch.setattr(pc, "catalog_info", lambda: {"source": "local", "loaded_at": "now"})

    result = await pc.refresh()

    assert result["refreshed"] is False
    assert result["model_count"] is None
    assert result["reason"] == "timed out after 20s"


# ── the price a call is billed at ────────────────────────────────────────────────────────────────

def test_price_for_call_is_tier_aware_for_a_windowed_model() -> None:
    """DeepSeek: the schedule lives only in the public catalog — inside a window the off-peak
    rates apply, and at peak the catalog's base (not a stale cached scalar)."""
    stale_cache = {"prompt": 0.00014, "completion": 0.00028}

    peak = pc.price_for_call("deepseek", "deepseek-flash", stale_cache, at=_at(7, 2, 0))
    off = pc.price_for_call("deepseek", "deepseek-flash", stale_cache, at=_at(7, 5, 0))

    assert peak is not None
    assert peak["prompt"] == pytest.approx(0.0003)
    assert peak["completion"] == pytest.approx(0.0012)
    assert off is not None
    assert off["prompt"] == pytest.approx(0.00015)
    assert off["completion"] == pytest.approx(0.0006)


def test_price_for_call_keeps_the_provider_catalog_price_when_there_is_no_schedule() -> None:
    cache_price = {"prompt": 0.00009, "completion": 0.00018}

    chosen = pc.price_for_call("openrouter", "mistralai/mistral-5-nano", cache_price)

    assert chosen == cache_price


def test_price_for_call_fills_from_the_catalog_when_the_provider_cache_has_none() -> None:
    chosen = pc.price_for_call("openrouter", "mistralai/mistral-5-nano", None)

    assert chosen is not None
    assert chosen["prompt"] == pytest.approx(0.0000525)
    assert chosen["completion"] == pytest.approx(0.00015)


def test_price_for_call_with_neither_source_is_none() -> None:
    assert pc.price_for_call("deepseek", "no-such-model", None) is None
    assert pc.price_for_call("deepseek", "no-such-model", {"prompt": 0.1, "completion": 0.2}) == {
        "prompt": 0.1,
        "completion": 0.2,
    }
