"""THE INSTALL'S MODEL MATCH — the first offer that meets an agent's declared model need.

A package in format 1.2 declares `requires.model` (see `domain/agents/package_format.py`): what
the agent needs from the model that powers it — tool calling, a minimum context window, a
thinking CEILING. This module walks the install's ordered offers (`setup_picks`,
`sort_order`) and returns the FIRST one that is:

1. **dialable** — its provider row exists and answers the readiness rule (a key for a keyed
   provider, or a local-class row) — the same `_is_dialable` the readiness report uses;
2. **not failed by a fact** — a model fact that says the need cannot be met excludes the offer.

A MISSING fact never fails an offer: the facts are the provider's own claims (or a stored
default), and the POST (the agent self-test) is the arbiter. Measured 2026-12-25:
`provider_model_cache.function_calling` reads false for `deepseek-flash` — the top pick, which
drives the reporters' tools every day — because `DEEPSEEK_MODEL_METADATA` was keyed
`deepseek-v4-flash` and `_transform_model` fell back to false; a cache row written by an older
build says false for every model for the same reason (`cache_service._supported_parameters`
reads the payload's `supported_parameters`, which the match reads too).

A `local` offer names a server and NO model (`model_id` is NULL — the model is chosen on the
Local LLM tab): the match skips it, BUT the model the install ANSWERS CHAT WITH — the capability
resolver's `chat` answer, i.e. the model the user adopted on its provider row — is a candidate
in its own right when no offer qualifies. Without it a local-model install could never satisfy a
package's model need at all (measured 2026-12-31: the desk image's first boot waited for a chat
model, a local model resolved, and every reporter package was refused).

Everything here is READ-ONLY and cheap: the offer list, the provider rows, and two indexed
lookups per candidate (`resolve_model_window`, `resolve_model_thinking`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.agents.package_format import ModelRequirement
from app.domain.providers.cache_service import _supported_parameters
from app.domain.providers.model_window import resolve_model_thinking, resolve_model_window
from app.domain.providers.readiness import _is_dialable
from app.infrastructure.database.models import (
    CuratedModel,
    Provider,
    ProviderModelCache,
    SetupPick,
)


@dataclass(frozen=True)
class OfferVerdict:
    """One offer in the walk.

    `chosen` is the picked offer; `reason` is why an offer was EXCLUDED — an offer with
    `chosen=False` and an empty `reason` qualifies and is one of the alternatives.
    """

    key: str
    provider: str
    model: Optional[str]
    tier: str
    chosen: bool
    reason: str = ""


@dataclass(frozen=True)
class ModelMatch:
    """The answer: `(provider, model)` or None, the qualifying alternatives, the offers in order,
    and the reason when nothing matches."""

    service: Optional[tuple[str, str]]
    alternatives: tuple[tuple[str, str], ...] = ()
    offers: tuple[OfferVerdict, ...] = ()
    reason: str = ""


def _excluded(pick: SetupPick, reason: str) -> OfferVerdict:
    return OfferVerdict(
        key=pick.key,
        provider=pick.provider_name,
        model=pick.model_id,
        tier=pick.tier,
        chosen=False,
        reason=reason,
    )


async def _function_calling(
    db: AsyncSession, provider_id: int, model_id: str
) -> Optional[bool]:
    """True/False from the provider's cached listing, or None when it has no row for the model.

    Read the same way the cache serves it (`cache_service`): the stored column OR `tools` in
    the payload's `supported_parameters` — a row cached by an older build says false for every
    model, and the payload decides.
    """
    entry = (
        await db.execute(
            select(ProviderModelCache)
            .where(
                ProviderModelCache.provider_id == provider_id,
                ProviderModelCache.model_id == model_id,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    if entry is None:
        return None
    return bool(entry.function_calling) or ("tools" in _supported_parameters(entry))


async def _thinking_exceeds(
    db: AsyncSession, provider_name: str, model_id: str, ceiling: str
) -> Optional[str]:
    """A reason when the model's thinking exceeds the ceiling, else None.

    The ceiling is a level (`none` < `low` < `medium` < `high` < `mandatory`). The signal
    resolves the provider's claim first, else the curated row (`resolve_model_thinking`); an
    UNKNOWN signal stands (no recorded fact about this driver).
    """
    from app.services.cognitive_pipeline.reasoning_support import SOURCE_UNKNOWN

    signal = await resolve_model_thinking(db, provider_name, model_id)
    if signal.source == SOURCE_UNKNOWN:
        return None
    if signal.mandatory:
        if ceiling == "mandatory":
            return None
        return (
            f"thinking is mandatory on this model — the agent asks for a ceiling of {ceiling!r}"
        )
    if not signal.thinking:
        return None  # it does not think: below every ceiling
    if ceiling == "none":
        return "the model thinks by default — the agent asks for thinking off"
    return None  # it thinks, but how hard is not recorded: stands


async def _fact_exclusion(
    db: AsyncSession,
    provider: Provider,
    model_id: str,
    requirement: ModelRequirement,
) -> Optional[str]:
    """Why this provider+model fails the need on its OWN facts, or None (a missing fact stands)."""
    if requirement.context is not None:
        window = await resolve_model_window(db, provider.name, model_id)
        if window.value is not None and window.value < requirement.context:
            return (
                f"context window {window.value} is below the required {requirement.context}"
            )

    if requirement.tools:
        fact = await _function_calling(db, provider.id, model_id)
        if fact is False:
            return "the provider's listing says tool calling is not supported"

    if requirement.thinking is not None:
        exceeded = await _thinking_exceeds(db, provider.name, model_id, requirement.thinking)
        if exceeded is not None:
            return exceeded

    if requirement.modality is not None:
        entry = (
            await db.execute(
                select(ProviderModelCache.modality)
                .where(
                    ProviderModelCache.provider_id == provider.id,
                    ProviderModelCache.model_id == model_id,
                )
                .limit(1)
            )
        ).scalar_one_or_none()
        if entry and requirement.modality not in str(entry):
            return f"its modality {entry!r} does not carry {requirement.modality!r}"

    return None


async def _exclusion(
    db: AsyncSession,
    pick: SetupPick,
    provider: Optional[Provider],
    requirement: ModelRequirement,
) -> Optional[str]:
    """Why this offer is skipped, or None when it can be chosen."""
    if provider is None:
        return f"no provider row named {pick.provider_name!r}"
    if not provider.is_active:
        return f"the provider row {provider.name!r} is inactive"
    if not pick.model_id:
        return "a local offer names no model — choose its model on the Local LLM tab"
    if not _is_dialable(provider):
        return f"{provider.name} has no key set and is not a local server"
    return await _fact_exclusion(db, provider, pick.model_id, requirement)


INSTALLED_CHAT_KEY = "install-chat-model"


async def _installed_chat_model(
    db: AsyncSession, requirement: ModelRequirement
) -> tuple[Optional[tuple[str, str]], Optional[OfferVerdict]]:
    """The model the install ANSWERS CHAT WITH — a candidate when no offer qualifies.

    A `local` offer names a server and no model (the model is chosen on the Local LLM tab), so
    the offers walk skips it — and on a local-model install no offer qualifies, which is how the
    desk image's first boot refused every reporter package (measured 2026-12-31): `provision.sh`
    waited for a chat model, a local model resolved, and `install_agent` answered "no model
    meets the package's model need". Once the user has chosen a model it IS the install's model
    (the capability resolver's `chat` answer — the adopted model on its provider row); check it
    against the same facts as any offer, with a missing fact standing as it does everywhere here.
    """
    # Lazy import: `shipped` is the agents domain and reaches providers at call time.
    from app.domain.agents.shipped import resolve_chat_service

    service, _ = await resolve_chat_service(db)
    if not service:
        return None, None
    provider_name, model_id = service
    provider = (
        await db.execute(select(Provider).where(Provider.name == provider_name).limit(1))
    ).scalar_one_or_none()

    def verdict(chosen: bool, reason: str = "") -> OfferVerdict:
        return OfferVerdict(
            key=INSTALLED_CHAT_KEY,
            provider=provider_name,
            model=model_id,
            tier="installed",
            chosen=chosen,
            reason=reason,
        )

    if provider is None:
        return None, verdict(False, f"no provider row named {provider_name!r}")
    if not provider.is_active:
        return None, verdict(False, f"the provider row {provider.name!r} is inactive")
    if not _is_dialable(provider):
        return None, verdict(False, f"{provider.name} has no key set and is not a local server")
    exclusion = await _fact_exclusion(db, provider, model_id, requirement)
    if exclusion is not None:
        return None, verdict(False, exclusion)
    return (provider.name, model_id), verdict(True)


async def match_agent_model(db: AsyncSession, requirement: ModelRequirement) -> ModelMatch:
    """The first offer in `sort_order` that is dialable and not failed by a fact."""
    picks = (
        (await db.execute(select(SetupPick).where(SetupPick.is_active.is_(True))))
        .scalars()
        .all()
    )
    picks = sorted(picks, key=lambda r: (r.sort_order, r.key))
    if not picks:
        return ModelMatch(
            service=None,
            offers=(),
            reason="no setup offers are configured on this install",
        )

    providers = {
        row.name: row
        for row in (await db.execute(select(Provider))).scalars().all()
    }

    verdicts: list[OfferVerdict] = []
    chosen: Optional[tuple[str, str]] = None
    alternatives: list[tuple[str, str]] = []
    for pick in picks:
        provider = providers.get(pick.provider_name)
        exclusion = await _exclusion(db, pick, provider, requirement)
        if exclusion is None and provider is not None and pick.model_id:
            pair = (provider.name, pick.model_id)
            verdicts.append(
                OfferVerdict(
                    key=pick.key,
                    provider=pick.provider_name,
                    model=pick.model_id,
                    tier=pick.tier,
                    chosen=chosen is None,
                )
            )
            if chosen is None:
                chosen = pair
            else:
                alternatives.append(pair)
            continue
        verdicts.append(_excluded(pick, exclusion or "the offer names no provider row or model"))

    if chosen is None:
        installed_pair, installed_verdict = await _installed_chat_model(db, requirement)
        if installed_verdict is not None:
            verdicts.append(installed_verdict)
        if installed_pair is not None:
            chosen = installed_pair

    if chosen is None:
        reasons = "; ".join(f"{v.key}: {v.reason}" for v in verdicts)
        return ModelMatch(
            service=None,
            alternatives=(),
            offers=tuple(verdicts),
            reason=f"no offer meets the requirement ({reasons})",
        )
    return ModelMatch(
        service=chosen, alternatives=tuple(alternatives), offers=tuple(verdicts)
    )


def _norm_model(value: str) -> str:
    """A model name for comparison: lowercased; a FILE path reduced to its stem without `.gguf`.

    `$HOME/llama-models/Bonsai-27B-Q1_0.gguf`, `Bonsai-27B-Q1_0.gguf` and `Bonsai-27B-Q1_0` are
    one model; `deepseek/deepseek-v4-flash` (an OpenRouter slug, not a file) keeps its slash.
    """
    text = (value or "").strip().lower()
    if text.endswith(".gguf") or text.startswith("/"):
        text = text.rsplit("/", 1)[-1]
    if text.endswith(".gguf"):
        text = text[: -len(".gguf")]
    return text


async def service_override(
    db: AsyncSession, provider_name: Optional[str], model_id: Optional[str]
) -> tuple[Optional[tuple[str, str]], str]:
    """Validate an explicit `--provider/--model` choice against the provider's registered lists.

    Both must be given together. The provider row must exist, be active, and have REGISTERED
    models (`provider_model_cache` ∪ `curated_models`); the model is compared on `_norm_model`.
    Returns `((provider, model), "")` — the caller's spelling kept — or `(None, reason)`.
    """
    name = (provider_name or "").strip()
    model = (model_id or "").strip()
    if not name or not model:
        return None, "--provider and --model are required together"
    provider = (
        await db.execute(select(Provider).where(Provider.name == name).limit(1))
    ).scalar_one_or_none()
    if provider is None:
        return None, f"no provider row named {name!r}"
    if not provider.is_active:
        return None, f"the provider row {name!r} is inactive"

    cached = (
        await db.execute(
            select(ProviderModelCache.model_id).where(
                ProviderModelCache.provider_id == provider.id
            )
        )
    ).scalars().all()
    curated = (
        await db.execute(
            select(CuratedModel.model_id).where(
                CuratedModel.provider_id == provider.id,
                CuratedModel.is_active.is_(True),
            )
        )
    ).scalars().all()
    known = {_norm_model(str(m)) for m in list(cached) + list(curated) if m}
    if not known:
        return None, f"{name} has no registered models yet — sync its model list first"
    if _norm_model(model) not in known:
        sample = ", ".join(sorted(known)[:6])
        return None, (
            f"model {model!r} is not in {name}'s registered list "
            f"({sample}{'…' if len(known) > 6 else ''})"
        )
    return (provider.name, model), ""
