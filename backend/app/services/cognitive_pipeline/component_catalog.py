"""The pipeline component catalog — the one vocabulary a client may render.

A strategy name is owned by its registry (`create_default_registry()`); its one-line
description is declared in `STRATEGY_DESCRIPTIONS` beside the `register()` calls that
introduce it. This module keeps no copy of either: it reads the names out of the
registries and joins the wording by name, so a new strategy registers once and appears
everywhere that renders the catalog, with no edit to this file and none to a client.

Names come back `default` first, then alphabetical — a stable order a select can show
without the client inventing one.

`tests/unit/test_component_catalog.py` pins both directions: every registered name has
a description, and every description names a registered strategy.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Callable

from . import context_builder, executor, memory_manager, response_formatter

# (key, label, module) — the key is the profile field the slot fills.
SLOTS: tuple[tuple[str, str, Any], ...] = (
    ("context_builder", "Context Builder", context_builder),
    ("executor", "Executor", executor),
    ("memory_manager", "Memory Manager", memory_manager),
    ("response_formatter", "Response Formatter", response_formatter),
)


def _ordered(names: list[str]) -> list[str]:
    """`default` first (it is the fallback every slot falls back to), then alphabetical."""
    return sorted(names, key=lambda name: (name != "default", name))


@lru_cache(maxsize=1)
def build_catalog() -> tuple[dict[str, Any], ...]:
    """Return one slot entry per component, each carrying its registered strategies.

    Cached: the registries are static, the catalog is read-only, and rebuilding it
    constructs the component instances on every call.
    """
    slots: list[dict[str, Any]] = []
    for key, label, module in SLOTS:
        factory: Callable[[], Any] = module.create_default_registry
        registry = factory()
        descriptions: dict[str, str] = getattr(module, "STRATEGY_DESCRIPTIONS", {})
        slots.append(
            {
                "key": key,
                "label": label,
                "strategies": [
                    {"name": name, "description": descriptions.get(name)}
                    for name in _ordered(registry.list())
                ],
            }
        )
    return tuple(slots)
