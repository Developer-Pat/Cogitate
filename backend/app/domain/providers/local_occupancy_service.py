"""The LOCAL occupancy service (A3, the read side — 2026-09-09).

The availability-class split made concrete: for each LOCAL daemon, probe it and classify the state:

  healthy           — the daemon answers (loaded = what it serves right now)
  down-by-occupancy — no answer AND another local daemon answers: the GPU is taken by ownership,
                      not an incident
  down              — no answer AND nothing else answers: the ownerless down (incident or
                      deliberate stop — the design's down-by-decision is a later flag)

The occupancy = the set of daemons that answer. The one-at-a-time GPU paradigm means a local "down"
is usually a swap-away — the local page must read it as a choice, not an alert.

**The probe primitives MOVED to `availability.py` (phase 6, group 5).** This module is the LOCAL
page's view — the cross-daemon set, the running list, the loaded models. The primitives themselves
(the short-timeout probe, the `/v1`-join fix, the per-class endpoints) are now the ONE availability
read, so this view and the capability read-out can never disagree about a daemon.
"""

import logging
from typing import Any, Dict, List, Mapping, Sequence

from app.domain.providers.availability import (
    catalogue_models,
    is_reachable,
    served_models,
)
from app.domain.providers.provider_endpoints import canonical_endpoint

logger = logging.getLogger(__name__)


async def get_local_occupancy(providers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Classify every local provider + report the running set.

    Args:
        providers: the local provider configs (name, provider_type, base_url — the ProviderConfig
            dataclass as dicts).

    Returns:
        {
          "daemons": [{provider_id, name, provider_type, base_url, state, loaded_models[]}],
          "running": [names],   # the daemons that answer
          "generated_at": iso
        }
    """
    # 1. reachability pass
    reachable: Dict[str, bool] = {}
    loaded: Dict[str, List[str]] = {}
    for provider in providers:
        name = provider.get("name", "")
        reachable[name] = await is_reachable(provider)
        if reachable[name]:
            loaded[name] = await served_models(provider)
        else:
            loaded[name] = []

    any_running = any(reachable.values())

    daemons = []
    for provider in providers:
        name = provider.get("name", "")
        up = reachable[name]
        if up:
            state = "healthy"
        elif any_running:
            # Another local daemon answers — the GPU is owned.
            state = "down-by-occupancy"
        else:
            state = "down"
        daemons.append({
            "provider_id": provider.get("id"),
            "name": name,
            "display_name": provider.get("display_name") or name,
            "provider_type": provider.get("provider_type"),
            "base_url": provider.get("base_url"),
            "state": state,
            "loaded_models": loaded[name],
        })

    from datetime import datetime, timezone
    return {
        "daemons": daemons,
        "running": [d["name"] for d in daemons if d["state"] == "healthy"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


# ── THE FIRST-RUN DISCOVERY (2026-12-09) ────────────────────────────────────────────────────────
# `get_local_occupancy` above answers over provider ROWS, and a fresh install has none — so on the
# one install where the local tab matters most, that read is a list of nothing. Discovery asks the
# other question: dial this machine's local defaults, whether or not a row names them, and report
# what answered and what it could run. It reuses the availability module's own probe primitives, so
# it cannot disagree with the occupancy read about one daemon.

# llama-server's own published address — its default bind, OpenAI-compatible under /v1. It has no
# provider-registry entry because that registry answers where a CONFIGURED type lives, and a
# llama.cpp row must declare the server the user actually runs. Adoption writes this address onto
# the row, which is where it belongs afterwards.
LLAMA_CPP_DEFAULT_URL = "http://127.0.0.1:8080/v1"


def local_candidates() -> List[Dict[str, str]]:
    """The local servers a first-run install looks for, in the order the tab shows them.

    ollama's address is read from the registry (one home per fact); llama.cpp's is the constant
    above. A caller may append an address it was given — that is the LAN half of the first-run
    door, where the server is on another machine and only a typed address can reach it.
    """
    candidates: List[Dict[str, str]] = []
    ollama = canonical_endpoint("ollama")
    if ollama:
        candidates.append({"provider_type": "ollama", "base_url": ollama, "source": "default"})
    candidates.append(
        {"provider_type": "llama", "base_url": LLAMA_CPP_DEFAULT_URL, "source": "default"}
    )
    return candidates


def normalise_url(value: Any) -> str:
    """The comparison key for an address — scheme+host+path, no trailing slash."""
    return str(value or "").strip().rstrip("/")


async def discover_local(
    candidates: Sequence[Mapping[str, Any]],
    providers: Sequence[Mapping[str, Any]] = (),
) -> Dict[str, Any]:
    """What answers on this machine, and what a row could be made from it.

    Args:
        candidates: the addresses to dial — `local_candidates()`, plus any the caller typed.
        providers: the install's current rows, so a server already configured is NAMED rather
            than offered a second row at the same address.

    Returns:
        {
          "candidates": [{provider_type, base_url, source, state, models[], configured_as}],
          "running": [provider_type],   # the candidates that answered
          "generated_at": iso
        }

    `models` is the CATALOGUE (`availability.catalogue_models`), not what is resident: ollama
    loads on demand, so a pulled-but-cold model is adoptable and `/api/ps` would report nothing.
    A healthy candidate with an empty list is the honest "running, nothing to run yet".
    """
    configured = {
        normalise_url(provider.get("base_url")): provider.get("name")
        for provider in providers
        if normalise_url(provider.get("base_url"))
    }

    reported: List[Dict[str, Any]] = []
    for candidate in candidates:
        reachable = await is_reachable(candidate)
        models = await catalogue_models(candidate) if reachable else []
        reported.append(
            {
                "provider_type": candidate.get("provider_type"),
                "base_url": candidate.get("base_url"),
                "source": candidate.get("source") or "default",
                "state": "healthy" if reachable else "down",
                "models": models,
                "configured_as": configured.get(normalise_url(candidate.get("base_url"))),
            }
        )

    from datetime import datetime, timezone
    return {
        "candidates": reported,
        "running": [c["provider_type"] for c in reported if c["state"] == "healthy"],
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
