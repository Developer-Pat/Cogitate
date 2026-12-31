"""Adopting a model as the install's — the ONE write path behind a first-run press.

Two doors reach it, and they differ only in how the provider ROW is identified:

* an **express pick** (`express_setup.apply_pick`) — by NAME, with the address coming from the
  provider registry, because the pick file names a vendor and nothing else;
* the **Local LLM tab** (`POST /providers/local/adopt`) — by ADDRESS, because that is what makes a
  LAN server adoptable at all: there is no registry entry for a server the user runs elsewhere, and
  the address is the one fact the caller just proved by dialling it.

Both must leave an install in the same state, or a new user's install is half-configured depending
on which door they used. So both come through here, and the writes are:

1. **the provider row** (created, or found at its address and updated) and its `default_model` — the
   resolver's last rung reads that field, and a row without one resolves to a provider that cannot
   be dialled;
2. **every enabled `llm` capability chain**, REWRITTEN to name that one row+model (the user's
   ruling, fork 2a): an install that already carries explicit `title`/`summary`/`workflow-llm`/
   `memory` chains would otherwise keep answering from its old model while chat moved — the exact
   defect this arc exists to avoid. One model, stated once per capability, is the end state;
3. **the install's default provider** — unconditionally, because the press IS the user choosing
   (unlike the offer engine, which never reassigns a default somebody set);
4. **the shipped agents**, which have been waiting for a chat model.

Nothing here probes. The caller is responsible for having looked (the tab reads
`/providers/local/discover` first); this module only writes what it is told.
"""

from __future__ import annotations

import logging
from typing import Optional
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.capabilities import CandidateSpec, replace_chain
from app.domain.providers.local_occupancy_service import local_candidates, normalise_url
from app.domain.providers.setup_offers import Offer, _provider_row
from app.infrastructure.database.models import Capability, Provider

logger = logging.getLogger(__name__)


def _is_default_local_address(provider_type: str, base_url: str) -> bool:
    """Whether this address is where a first-run machine looks for that type.

    Only used to pick a NAME: the two local defaults get the plain `ollama` / `llama` a person
    expects, while a server somewhere else is named for where it is.
    """
    address = normalise_url(base_url)
    return any(
        c["provider_type"] == provider_type and normalise_url(c["base_url"]) == address
        for c in local_candidates()
    )


def _derived_name(provider_type: str, base_url: str, taken: set[str]) -> str:
    """A row name for a server adopted by address: `llama`, or `llama-192-168-0-10`."""
    base = provider_type
    if not _is_default_local_address(provider_type, base_url):
        host = (urlparse(base_url).hostname or "local").replace(".", "-")
        base = f"{provider_type}-{host}"
    name = base
    suffix = 2
    while name in taken:
        name = f"{base}-{suffix}"
        suffix += 1
    return name


async def adopt_model(
    db: AsyncSession,
    *,
    provider_type: str,
    model: str,
    provider_name: Optional[str] = None,
    base_url: Optional[str] = None,
    display_name: Optional[str] = None,
    reason: str = "",
    needs: str = "",
    label: str = "",
) -> list[str]:
    """Make `model` on `provider_type` the install's model. Returns the log, one line per write.

    `base_url` given means the ADDRESS identifies the server (the Local tab's contract): a row
    already at that address is reused — whatever its name — and a new row is named for the type
    (the local defaults) or for the host. `base_url` absent means the NAME identifies it (the
    express contract), with the address from the provider registry.
    """
    if not model:
        raise ValueError("a model is required: the resolver reads it from the row's config")

    rows = (await db.execute(select(Provider))).scalars().all()
    taken = {row.name for row in rows}

    if base_url:
        address = normalise_url(base_url)
        existing = next(
            (row for row in rows if normalise_url(row.base_url) == address), None
        )
        if existing is not None:
            row = existing
            name = existing.name
        else:
            name = provider_name or _derived_name(provider_type, base_url, taken)
            offer = Offer(
                key=name,
                capability="chat",
                provider=name,
                provider_type=provider_type,
                model=model,
                reason=reason,
                needs=needs,
            )
            # The name is UNIQUE by construction, so `_provider_row` misses its name lookup and
            # creates the row carrying the address this caller proved.
            row = await _provider_row(db, offer, base_url=base_url)
        if display_name and row.display_name != display_name:
            row.display_name = display_name
    else:
        name = provider_name or provider_type
        offer = Offer(
            key=name,
            capability="chat",
            provider=name,
            provider_type=provider_type,
            model=model,
            reason=reason,
            needs=needs,
        )
        row = await _provider_row(db, offer)

    log = [f"provider: {row.name} (row #{row.id})"]

    # What answered chat BEFORE this press — the seeded agents' (provider, model) is compared to
    # this after the write: one that still followed the install's model moves with it.
    from app.domain.agents.shipped import resolve_chat_service

    previous_chat, _ = await resolve_chat_service(db)

    # The model rides the row: the resolver's last rung reads `config.default_model`.
    config = dict(row.config) if isinstance(row.config, dict) else {}
    if config.get("default_model") != model:
        config["default_model"] = model
        row.config = config

    capabilities = (
        await db.execute(
            select(Capability).where(Capability.kind == "llm", Capability.enabled.is_(True))
        )
    ).scalars().all()
    chain_label = label or f"adopt: {row.name}/{model}"
    for capability in sorted(capabilities, key=lambda c: c.key):
        await replace_chain(
            db,
            capability.key,
            [CandidateSpec(provider_id=row.id, model=model)],
            label=chain_label,
        )
        log.append(f"{capability.key} -> {row.name}/{model}")

    # THE DEFAULT, unconditionally: the press IS the user choosing.
    from app.domain.providers.config_service import DefaultProviderService

    await DefaultProviderService().set_default_provider(db, row.id)
    log.append(f"default provider -> {row.name}")

    await db.commit()

    # The value's consumer: a chat model is what the shipped agents waited for.
    try:
        from app.domain.agents.shipped import repoint_seeded_agents, seed_shipped_agents

        for line in await repoint_seeded_agents(db, previous_chat, (row.name, model)):
            log.append(line)
        await db.commit()
        for outcome in await seed_shipped_agents(db):
            log.append(f"news desk — {outcome.describe()}")
    except Exception as exc:  # a setup step must not fail on a seed
        log.append(f"news desk — not seeded: {exc}")

    return log
