"""The app's route paths, read from the SCHEMA — not from the router tree.

FastAPI 0.166 (with starlette 1.10) keeps an included router as ONE
``_IncludedRouter`` entry inside ``app.routes``, and that object has no ``path``:
``{route.path for route in app.routes}`` now raises ``AttributeError`` (measured on the
root-python bump; four workflow checks died behind it). The tree also nests these
wrappers, so flattening it by hand means re-deriving prefixes, twice over.

``app.openapi()["paths"]`` is the public list of the paths the app serves and is stable
across FastAPI versions, so the tests ask the schema instead. It is CACHED on the app
after the first call.
"""

from __future__ import annotations

from typing import Any, Iterable


def route_paths(app: Any) -> set[str]:
    """Every path template the app serves (``/api/v1/agents/{agent_id}``)."""
    return set(app.openapi().get("paths", {}))


def has_path_containing(app: Any, needle: str) -> bool:
    """True when any served path contains ``needle`` — the substring assertions' home."""
    return any(needle in path for path in route_paths(app))
