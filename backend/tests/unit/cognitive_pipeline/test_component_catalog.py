"""The pipeline component catalog — the contract between the registries and any client.

The catalog is the ONE place a client may learn the strategy vocabularies, so the thing
worth pinning is that it cannot silently disagree with the registries it reads. Both
directions are asserted: a registered strategy always arrives with a description, and a
description never outlives the strategy it describes.
"""

from app.services.cognitive_pipeline import (
    context_builder,
    executor,
    memory_manager,
    response_formatter,
)
from app.services.cognitive_pipeline.component_catalog import SLOTS, build_catalog


MODULES = (context_builder, executor, memory_manager, response_formatter)


def _catalog() -> dict[str, dict]:
    return {slot["key"]: slot for slot in build_catalog()}


def test_every_slot_is_present_exactly_once() -> None:
    """Four slots, keyed by the profile fields they fill."""
    catalog = _catalog()
    assert set(catalog) == {key for key, _label, _module in SLOTS}
    assert len(build_catalog()) == len(SLOTS)


def test_slot_names_match_the_registries() -> None:
    """The catalog is the registry, not a copy of it: same names, no extras, none missing."""
    for module in MODULES:
        registry_names = set(module.create_default_registry().list())
        assert registry_names  # a component with no registered strategy is a broken build
        described = set(module.STRATEGY_DESCRIPTIONS)
        assert described == registry_names, (
            f"{module.__name__}: STRATEGY_DESCRIPTIONS and the registry disagree — "
            f"undescribed={sorted(registry_names - described)}, "
            f"orphaned={sorted(described - registry_names)}"
        )


def test_each_slot_offers_every_registered_name_with_wording() -> None:
    """Every strategy arrives with a non-empty description, in the slot that owns it."""
    catalog = _catalog()
    for key, _label, module in SLOTS:
        offered = [s["name"] for s in catalog[key]["strategies"]]
        assert set(offered) == set(module.create_default_registry().list())
        for option in catalog[key]["strategies"]:
            assert option["description"], f"{key}/{option['name']} has no description"


def test_default_is_first_and_the_rest_are_alphabetical() -> None:
    """A stable order a select can render without inventing one."""
    for slot in build_catalog():
        names = [s["name"] for s in slot["strategies"]]
        assert names[0] == "default", f"{slot['key']}: default must lead, got {names}"
        assert names[1:] == sorted(names[1:]), f"{slot['key']}: tail not alphabetical"
