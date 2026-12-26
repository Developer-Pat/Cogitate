"""THE AVAILABILITY SWEEP'S HTTP DOOR — one call, the ladder per agent.

The consumer is Exa over HTTP plus its own skill (never the tool registry): `GET
/api/v1/providers/availability` answers "which agents are available right now?" for the whole
roster, with the ladder readable beside each verdict (`provider_state` → `model_state` →
`state`). The logic lives in the domain (`domain/providers/availability_sweep.py`); this module is
the wire shape and nothing else.

`probe=true` is the PAID half: one live one-token completion per distinct `(provider, model)`
among the agents whose preconditions hold. It is off by default — a sweep with no flag costs only
the provider listings (the same Test-class availability read the Health button makes).

Registered BEFORE `providers_router` in `api/v1/router.py`: that router owns the dynamic
`/{provider_id}` route and must stay last (the house ordering rule), or `/availability` would be
captured as a provider id.
"""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.domain.providers.availability_sweep import sweep_agents

router = APIRouter(prefix="/providers", tags=["provider-availability"])


class ProbeOut(BaseModel):
    """The live probe's verdict for one `(provider, model)` pair (`probe=true` only)."""

    state: str
    reason: str
    completion_tokens: Optional[int] = None


class AgentAvailabilityOut(BaseModel):
    """One agent's ladder verdict and the levels it was read from."""

    agent_id: int
    name: str
    provider: str
    model: str
    active: bool
    state: str
    available: Optional[bool] = None
    reason: str
    checked_at: Optional[str] = None
    provider_state: Optional[str] = None
    provider_reason: str = ""
    model_state: Optional[str] = None
    model_reason: str = ""
    probe: Optional[ProbeOut] = None


class AvailabilitySweepResponse(BaseModel):
    """The whole sweep: when it looked, whether it probed, and one entry per agent."""

    checked_at: str
    probed: bool
    agents: List[AgentAvailabilityOut]


@router.get("/availability", response_model=AvailabilitySweepResponse)
async def get_availability_sweep(
    probe: bool = Query(
        False,
        description=(
            "Add ONE live one-token completion per distinct (provider, model) among the agents "
            "whose preconditions hold — a PAID call per distinct pair. Off by default: a free "
            "sweep reads the provider listings only (no inference calls)."
        ),
    ),
    db: AsyncSession = Depends(get_db_session),
) -> Any:
    """Which agents are available now — the whole ladder per agent, in ONE call."""
    return await sweep_agents(db, probe=probe)
