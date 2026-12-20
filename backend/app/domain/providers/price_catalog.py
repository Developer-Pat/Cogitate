"""THE PRICE CATALOG — the ONE read of the public price map (LiteLLM), and its time tiers.

The user's ruling (2026-12-20): **outsource the price tracking; be honest about accuracy.** The
source is the LiteLLM price map that ships inside the installed `litellm` package
(`litellm.model_cost` — third-party data, refreshed from its public upstream at import and on
demand). Nothing in our code carries a price literal for this path, and we keep no price database
of our own.

**What the map gives us that the provider catalogues do not:**

* a **`source` URL** per entry (the vendor's own pricing page — the audit trail);
* **`off_peak_pricing`** for vendors that discount by time of day (DeepSeek): the base entry is
  the PEAK rate, `off_peak_pricing` carries the discounted rates and the UTC windows they apply in
  (`OffPeakWindow`: `hours_utc` as `"HH:MM-HH:MM"` or a list of them, a window may wrap past
  midnight and an equal-ended window is the whole day; `weekdays` as ISO-8601 numbers
  (1 = Monday..7 = Sunday) or English day names, omitted = every day; a top-level `hours_utc`
  applies to every day; the rules are a union; `weekday_timezone` names the calendar weekdays are
  read on, default UTC). This module evaluates that contract — no second phrasing of it lives in
  the app;
* **process-level provenance** (`get_model_cost_map_source_info`): where the loaded map came from
  (`local` = the package bundle, `remote` = fetched from the upstream URL), when it was loaded,
  its revision (git blob id), whether an env override forced local, and why a fetch fell back.

**Freshness, honestly.** There is no per-entry timestamp. The map is loaded at process import
(a background fetch of the upstream JSON when litellm's default is on) and can be re-fetched on
demand — `refresh()` awaits LiteLLM's own `refetch_model_cost_map`, which reports
`Reloaded(model_count)` or `ReloadUnavailable(reason)`. `catalog_info()` is what a surface shows
beside the disclaimer so the reader can see the as-of; the disclaimer rides with it.

**Which price a call is billed at (`price_for_call`).** The provider's own catalog price (the
cached `provider_model_cache.pricing_*`, e.g. OpenRouter's published rates) wins wherever the
public map carries no schedule for the model. A model WITH off-peak windows is priced from THIS
map at the call's UTC time — the schedule is the only place the peak/off-peak split exists, and a
cached scalar could not express it. The public map also fills in when the provider cache has no
price at all (the direct-DeepSeek case, whose vendor API publishes none).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional, Tuple
from zoneinfo import ZoneInfo

from app.domain.providers.litellm_route import handler_for, provider_model_id

logger = logging.getLogger(__name__)

PRICE_CATALOG_DISCLAIMER = (
    "Prices are best-effort estimates from a public catalog (LiteLLM). They can change at any "
    "time and may be out of date, and they do not include promotional discounts."
)

TIER_PEAK = "peak"
TIER_OFF_PEAK = "off_peak"
TIER_STANDARD = "standard"

# Where a displayed rate came from (the rate card's origin field).
ORIGIN_PUBLIC_CATALOG = "public_catalog"    # the LiteLLM price map
ORIGIN_PROVIDER_CATALOG = "provider_catalog"  # the provider's own catalogue cache

_DAY_NAMES: Dict[str, int] = {
    "mon": 1,
    "tue": 2,
    "wed": 3,
    "thu": 4,
    "fri": 5,
    "sat": 6,
    "sun": 7,
}


@dataclass(frozen=True)
class OffPeakQuote:
    """The discounted rates a windowed model offers, beside the windows they apply in."""

    prompt_per_1k: float
    completion_per_1k: float
    hours_utc: Optional[Any] = None
    windows: Tuple[Mapping[str, Any], ...] = ()
    weekday_timezone: str = "UTC"


@dataclass(frozen=True)
class PriceQuote:
    """One model's price from the public map — per 1K tokens, base (peak) rate, plus the tiers."""

    key: str
    prompt_per_1k: float
    completion_per_1k: float
    source: Optional[str] = None
    off_peak: Optional[OffPeakQuote] = None


# ── the map and its provenance (the thin litellm seams a test can stand in for) ──────────────────

def _price_map() -> Mapping[str, Any]:
    """The installed LiteLLM price map (the module's ONE read of it)."""
    import litellm

    table: Mapping[str, Any] = litellm.model_cost
    return table


def _source_info() -> Mapping[str, Any]:
    """litellm's provenance for the loaded map — where it came from and when."""
    from litellm.litellm_core_utils.get_model_cost_map import get_model_cost_map_source_info

    info = get_model_cost_map_source_info()
    return dict(info) if isinstance(info, Mapping) else {}


async def _refetch_map(url: str, **kwargs: Any) -> Any:
    """litellm's own runtime re-fetch — Reloaded(model_count) or ReloadUnavailable(reason)."""
    from litellm.litellm_core_utils.get_model_cost_map import refetch_model_cost_map

    return await refetch_model_cost_map(url, **kwargs)


# ── the lookup ───────────────────────────────────────────────────────────────────────────────────

def _candidate_keys(provider: str, model: str, provider_type: Optional[str]) -> Tuple[str, ...]:
    """The map keys a stored model string can name, in order of specificity.

    A stored string may be bare (`deepseek-flash`), prefixed by its own provider or handler
    (`deepseek/deepseek-flash`, `~deepseek/…`) or a multi-vendor id that the map keys under the
    provider (`openrouter/mistralai/…`) — the bare id comes from the route module's own parsing.
    """
    name = (provider or "").strip()
    handler = handler_for(provider_type, name) if (provider_type or name) else ""
    bare = provider_model_id(name, model, provider_type)
    candidates: list[str] = []
    for candidate in (
        model,
        bare,
        f"{name}/{bare}" if name else None,
        f"{name}/{model}" if name else None,
        f"{handler}/{bare}" if handler else None,
    ):
        if candidate and candidate not in candidates:
            candidates.append(candidate)
    return tuple(candidates)


def _quote_from(key: str, entry: Mapping[str, Any]) -> Optional[PriceQuote]:
    prompt = entry.get("input_cost_per_token")
    completion = entry.get("output_cost_per_token")
    if prompt is None and completion is None:
        return None
    prompt = float(prompt or 0.0)
    completion = float(completion or 0.0)

    off_peak: Optional[OffPeakQuote] = None
    raw = entry.get("off_peak_pricing")
    if isinstance(raw, Mapping):
        off_prompt = raw.get("input_cost_per_token")
        off_completion = raw.get("output_cost_per_token")
        if off_prompt is not None or off_completion is not None:
            windows = tuple(w for w in (raw.get("windows") or ()) if isinstance(w, Mapping))
            off_peak = OffPeakQuote(
                prompt_per_1k=float(off_prompt if off_prompt is not None else prompt) * 1000,
                completion_per_1k=float(
                    off_completion if off_completion is not None else completion
                ) * 1000,
                hours_utc=raw.get("hours_utc"),
                windows=windows,
                weekday_timezone=str(raw.get("weekday_timezone") or "UTC"),
            )

    source = entry.get("source")
    return PriceQuote(
        key=key,
        prompt_per_1k=prompt * 1000,
        completion_per_1k=completion * 1000,
        source=source if isinstance(source, str) else None,
        off_peak=off_peak,
    )


def lookup(
    provider: str,
    model: str,
    *,
    provider_type: Optional[str] = None,
) -> Optional[PriceQuote]:
    """The public price quote for a model on a provider, or None (never an invented 0)."""
    if not model:
        return None
    try:
        table = _price_map()
    except Exception as exc:  # noqa: BLE001 — a missing catalog is None, not a crash
        logger.warning("price catalog: map unavailable: %s", exc)
        return None
    for key in _candidate_keys(provider, model, provider_type):
        entry = table.get(key)
        if isinstance(entry, Mapping):
            quote = _quote_from(key, entry)
            if quote is not None:
                return quote
    return None


# ── the time tiers ───────────────────────────────────────────────────────────────────────────────

def _parse_hhmm(text: Any) -> Optional[int]:
    head, sep, tail = str(text).strip().partition(":")
    if not sep:
        return None
    try:
        return int(head) * 60 + int(tail)
    except ValueError:
        return None


def _parse_day(value: Any) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool):
        return value if 1 <= value <= 7 else None
    return _DAY_NAMES.get(str(value).strip().lower()[:3])


def _in_hours(rule: Any, utc: datetime) -> bool:
    """Whether `utc` falls inside a "HH:MM-HH:MM" rule (or any of a list of them)."""
    if not rule:
        return False
    rules = [rule] if isinstance(rule, str) else list(rule)
    minutes = utc.hour * 60 + utc.minute + utc.second / 60.0
    for entry in rules:
        start_text, sep, end_text = str(entry).partition("-")
        if not sep:
            continue
        start = _parse_hhmm(start_text)
        end = _parse_hhmm(end_text)
        if start is None or end is None:
            continue
        if start == end:  # litellm's contract: an equal-ended window is the whole day
            return True
        if start < end:
            if start <= minutes < end:
                return True
        elif minutes >= start or minutes < end:  # wraps past midnight
            return True
    return False


def _zone(name: str) -> Any:
    try:
        return ZoneInfo(name or "UTC")
    except Exception:  # noqa: BLE001 — an unknown zone reads as UTC rather than failing a price
        return timezone.utc


def _window_open(off_peak: OffPeakQuote, utc: datetime, isoweekday: int) -> bool:
    if off_peak.hours_utc and _in_hours(off_peak.hours_utc, utc):
        return True
    for rule in off_peak.windows:
        weekdays = rule.get("weekdays")
        if weekdays:
            raw_days = weekdays if isinstance(weekdays, (list, tuple)) else [weekdays]
            allowed = {day for day in (_parse_day(x) for x in raw_days) if day}
            if allowed and isoweekday not in allowed:
                continue
        if _in_hours(rule.get("hours_utc"), utc):
            return True
    return False


def rate_at(
    quote: PriceQuote,
    at: Optional[datetime] = None,
) -> Tuple[float, float, str]:
    """(prompt_per_1k, completion_per_1k, tier) for a call at `at` (default: now, UTC)."""
    off_peak = quote.off_peak
    if off_peak is None:
        return quote.prompt_per_1k, quote.completion_per_1k, TIER_STANDARD
    moment = at if at is not None else datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    utc = moment.astimezone(timezone.utc)
    isoweekday = moment.astimezone(_zone(off_peak.weekday_timezone)).isoweekday()
    if _window_open(off_peak, utc, isoweekday):
        return off_peak.prompt_per_1k, off_peak.completion_per_1k, TIER_OFF_PEAK
    return quote.prompt_per_1k, quote.completion_per_1k, TIER_PEAK


def rate_card(
    provider: str,
    model: str,
    cache_pricing: Optional[Mapping[str, float]] = None,
    *,
    provider_type: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """The display shape for one model's rate, in the SAME source order the cost uses.

    * a model WITH off-peak windows: the public map's rates (base = peak, plus the off-peak tier
      and the vendor `source` URL) — the schedule lives only there;
    * otherwise the provider's own catalogue price (`cache_pricing`, per 1K) when it has one —
      that is the rate the app prices the call with; `origin="provider_catalog"`;
    * otherwise the public map's rate; `origin="public_catalog"`;
    * None when neither has a price (the surface says "unknown", never $0).
    """
    quote = lookup(provider, model, provider_type=provider_type)
    if quote is not None and quote.off_peak is not None:
        return {
            "prompt_per_1k": quote.prompt_per_1k,
            "completion_per_1k": quote.completion_per_1k,
            "off_peak": {
                "prompt_per_1k": quote.off_peak.prompt_per_1k,
                "completion_per_1k": quote.off_peak.completion_per_1k,
            },
            "source": quote.source,
            "origin": ORIGIN_PUBLIC_CATALOG,
        }
    if cache_pricing:
        return {
            "prompt_per_1k": float(cache_pricing.get("prompt", 0.0)),
            "completion_per_1k": float(cache_pricing.get("completion", 0.0)),
            "off_peak": None,
            "source": None,
            "origin": ORIGIN_PROVIDER_CATALOG,
        }
    if quote is not None:
        return {
            "prompt_per_1k": quote.prompt_per_1k,
            "completion_per_1k": quote.completion_per_1k,
            "off_peak": None,
            "source": quote.source,
            "origin": ORIGIN_PUBLIC_CATALOG,
        }
    return None


def price_for_call(
    provider: str,
    model: str,
    cache_pricing: Optional[Mapping[str, float]] = None,
    *,
    at: Optional[datetime] = None,
    provider_type: Optional[str] = None,
) -> Optional[Dict[str, float]]:
    """The per-1K pricing a call at `at` is billed at — the source order, stated once.

    * a model WITH off-peak windows is priced from the public map at the call's UTC time (only the
      map knows the schedule; a single cached scalar could not express it);
    * otherwise the provider's own catalog price (`cache_pricing`) wins, so a vendor's published
      rate is never replaced by a third party's;
    * the public map fills in when the provider cache has no price (direct DeepSeek);
    * None when neither has one — the caller's honest fallback applies.
    """
    quote = lookup(provider, model, provider_type=provider_type)
    if quote is not None and quote.off_peak is not None:
        prompt, completion, _tier = rate_at(quote, at)
        return {"prompt": prompt, "completion": completion}
    if cache_pricing:
        return dict(cache_pricing)
    if quote is not None:
        prompt, completion, _tier = rate_at(quote, at)
        return {"prompt": prompt, "completion": completion}
    return None


# ── provenance and refresh ───────────────────────────────────────────────────────────────────────

def catalog_info() -> Dict[str, Any]:
    """Where the loaded price map came from, when it was loaded, and the disclaimer to show."""
    try:
        raw = _source_info()
    except Exception as exc:  # noqa: BLE001 — a missing provenance must not break a price read
        logger.warning("price catalog: provenance unavailable: %s", exc)
        raw = {}
    return {
        "source": raw.get("source"),
        "url": raw.get("url"),
        "loaded_at": raw.get("loaded_at"),
        "source_revision": raw.get("source_revision"),
        "etag": raw.get("etag"),
        "is_env_forced": raw.get("is_env_forced"),
        "fallback_reason": raw.get("fallback_reason"),
        "disclaimer": PRICE_CATALOG_DISCLAIMER,
    }


async def refresh(timeout: float = 20.0, max_attempts: int = 2) -> Dict[str, Any]:
    """User-initiated re-fetch of the public price map — the "Update prices" action.

    Awaits litellm's own refetch and reports what happened: `refreshed` with the new model count,
    or not with the reason — plus the (new) catalog provenance. Never raises.
    """
    import litellm

    try:
        result = await _refetch_map(
            litellm.model_cost_map_url, timeout=timeout, max_attempts=max_attempts
        )
    except Exception as exc:  # noqa: BLE001 — the button reports a failure, it does not crash
        logger.warning("price catalog: refresh failed: %s", exc)
        return {
            "refreshed": False,
            "model_count": None,
            "reason": str(exc),
            "catalog": catalog_info(),
        }

    model_count = getattr(result, "model_count", None)
    if model_count is not None:
        logger.info("price catalog: refreshed from the public map (%s models)", model_count)
        return {
            "refreshed": True,
            "model_count": int(model_count),
            "reason": None,
            "catalog": catalog_info(),
        }
    reason = getattr(result, "reason", None) or "the price map could not be refreshed"
    return {
        "refreshed": False,
        "model_count": None,
        "reason": str(reason),
        "catalog": catalog_info(),
    }
