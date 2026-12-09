"""The LOCAL page's reads and the adopt press.

GET /api/v1/providers/local/occupancy — the local-page occupancy (over the provider ROWS):
per-daemon state (healthy / down-by-occupancy / down) + the loaded models + the running set.
GET /api/v1/providers/local/discover — the FIRST-RUN read (row or no row): this machine's local
defaults dialled, what each serves, and the row already at that address.
POST /api/v1/providers/local/adopt — the first-run PRESS: one local server's model becomes the
install's model, through the one write path (`adoption.adopt_model`).
"""

import logging
from typing import Annotated, Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.domain.providers import readiness
from app.domain.providers.adoption import adopt_model
from app.domain.providers.config_service import ProviderConfigService
from app.domain.providers.local_occupancy_service import discover_local, get_local_occupancy, local_candidates

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/providers", tags=["providers"])

# The server kinds this read may probe: the local-class pair the Add Provider dialog offers.
# Anything else is refused rather than dialled — a cloud type behind a "local" door would report
# a vendor's catalogue as if it were a daemon on this machine.
DISCOVERABLE_TYPES = ("ollama", "llama")


class LocalAdoptBody(BaseModel):
    """What the Local LLM tab sends after it has shown what the server serves."""

    provider_type: str
    base_url: str
    model: str
    display_name: Optional[str] = None


@router.get("/local/occupancy")
async def read_local_occupancy(
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Dict[str, Any]:
    """The local-daemon occupancy: states + the loaded models.

    Read-only and fast (the probes are short-timeout). The local
    page renders the state classes distinctly: an occupancy-down is
    a swap-away (informational), never alert noise.
    """
    service = ProviderConfigService()
    providers = await service.list_providers(db, include_inactive=False)
    local = [
        p for p in providers
        if getattr(p, "location", None) == "local"
    ]
    result = await get_local_occupancy([vars(p) for p in local])
    logger.info("Local occupancy read: running=%s", result.get("running"))
    return result


@router.get("/local/discover")
async def read_local_discovery(
    db: Annotated[AsyncSession, Depends(get_db_session)],
    base_url: Annotated[
        Optional[str],
        Query(
            max_length=300,
            description="An address on another machine — dialled once so its models can be seen",
        ),
    ] = None,
    provider_type: Annotated[
        Optional[str],
        Query(description="The server kind at that address: ollama or llama (default llama)"),
    ] = None,
) -> Dict[str, Any]:
    """What local servers answer on THIS machine — row or no row.

    The first-run read. `GET /providers/local/occupancy` above reports over the provider ROWS, so
    a fresh install (zero rows) gets an empty list from it; this one dials the local defaults the
    app already knows, with the availability module's own probes, and writes nothing.

    `base_url` is the LAN half: the ordinary home-lab shape is a model on the desktop and the app
    on a laptop or a VM, which a loopback poll cannot see. That address is dialled once, as an
    OpenAI-compatible `/v1/models` server (which is how ollama serves it too), and reported beside
    the defaults with `source: "typed"` — so the tab can say which one it went and asked.

    Every candidate comes back with `configured_as`: the provider row already at that address, or
    null. A server that is already a row is REPORTED, never offered a duplicate.
    """
    kind = (provider_type or "llama").strip().lower()
    if kind not in DISCOVERABLE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"'{kind}' is not a local server kind: use {', '.join(DISCOVERABLE_TYPES)}",
        )

    candidates = local_candidates()
    typed = (base_url or "").strip()
    if typed:
        if not typed.startswith(("http://", "https://")):
            raise HTTPException(
                status_code=400,
                detail="an address must start with http:// or https://",
            )
        candidates.append({"provider_type": kind, "base_url": typed, "source": "typed"})

    service = ProviderConfigService()
    providers = await service.list_providers(db, include_inactive=False)
    result = await discover_local(candidates, [vars(p) for p in providers])
    logger.info(
        "Local discovery read: running=%s typed=%s", result.get("running"), bool(typed)
    )
    return result


@router.post("/local/adopt")
async def adopt_local_model(
    body: LocalAdoptBody,
    db: Annotated[AsyncSession, Depends(get_db_session)],
) -> Dict[str, Any]:
    """Make one local server's model this install's model — the first-run press.

    The tab calls this only after `/local/discover` has shown the user what the server serves, so
    the model is theirs to choose from a real listing rather than one written into a static file.
    The write is `adoption.adopt_model` — the same path an express pick takes — so both doors leave
    the same state: the provider row, every enabled `llm` chain, the default, the shipped agents.

    A row already at this address is REUSED (that is the `configured_as` case on the read), so a
    press on a server somebody configured earlier chooses its model instead of duplicating it.

    The readiness verdict is re-read AFTER the write, so the caller sees what it produced rather
    than an optimistic guess.
    """
    kind = body.provider_type.strip().lower()
    if kind not in DISCOVERABLE_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"'{kind}' is not a local server kind: use {', '.join(DISCOVERABLE_TYPES)}",
        )
    address = body.base_url.strip()
    if not address.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=400, detail="an address must start with http:// or https://"
        )
    model = body.model.strip()
    if not model:
        raise HTTPException(
            status_code=400,
            detail="choose a model the server listed — an empty name cannot be dialled",
        )

    try:
        log = await adopt_model(
            db,
            provider_type=kind,
            model=model,
            base_url=address,
            display_name=(body.display_name or "").strip() or None,
            label=f"local adopt: {kind} at {address}",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    report = await readiness.measure(db)
    return {
        "adopted": {"provider_type": kind, "base_url": address, "model": model},
        "log": log,
        "readiness": report.to_dict(),
    }
