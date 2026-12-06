"""Pipeline component catalog endpoint.

Read-only discovery for clients that must render the strategy vocabularies. The names
come from the registries and the wording from the modules that declare them
(`app/services/cognitive_pipeline/component_catalog.py`) — no client keeps a copy, so a
newly registered strategy needs no frontend edit.
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.cognitive_pipeline.component_catalog import build_catalog

router = APIRouter(prefix="/cognitive-pipeline", tags=["cognitive-pipeline"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class StrategyOption(BaseModel):
    name: str
    description: Optional[str] = None


class ComponentSlot(BaseModel):
    key: str
    label: str
    strategies: List[StrategyOption]


class ComponentCatalogResponse(BaseModel):
    components: List[ComponentSlot]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/components", response_model=ComponentCatalogResponse)
async def list_components() -> ComponentCatalogResponse:
    """Every pipeline slot with the strategies it accepts, as the registries hold them."""
    return ComponentCatalogResponse(
        components=[ComponentSlot(**slot) for slot in build_catalog()]
    )
