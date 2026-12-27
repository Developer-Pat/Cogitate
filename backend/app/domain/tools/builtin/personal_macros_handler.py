"""The personal-macros tool — the agent's own prompt sets (Track D, 2026-12-22).

A narrow builtin that lets an agent keep its OWN macro sets inside its workspace:

    agents/<key>/macros/<slug>.json      one set per file (topic, name, description,
                                         f1_macro .. f5_macro — the macro_sets fields)
    agents/<key>/macro-selection.json    the F-key selection

Actions: list · read · write · select. No A-key actions (the desk's actions are the
desk's), no macro-admin CRUD, no changes to the DB macro tables.

THE SANDBOX: `needs_workspace = True` — the execution service injects the agent's own
workspace as config["base_path"] (the same grant as update-state / update-beat). A
missing/empty base_path means the agent has no workspace yet — the tool says so.

Every write returns the VERIFIED read-back from disk (the verify pattern the other
self-state tools follow).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from app.domain.macros.personal import (
    MAX_SETS,
    PersonalMacroStore,
    compose_live,
    numbered_sets,
    set_as_dict,
)


def _store(config: Dict[str, Any]) -> PersonalMacroStore:
    base = config.get("base_path") or ""
    if not base:
        raise ValueError(
            "This agent has no workspace yet — provision it first "
            "(the personal macro store needs the agent's own folder)."
        )
    return PersonalMacroStore(base_dir=base)


def _announce_macros(workspace_key: str, event: str) -> None:
    """Tell the open chat surfaces this agent's macros changed.

    Same macro bus the macro router announces on (`macro:<id>:<event>`); the chat's
    useMacroSync reloads the store on `macro:*`, so a `write` shows the new set and a
    `select` moves the open surface with no reload. Best-effort — a publish failure
    never fails a write that already landed.
    """
    try:
        from app.domain.messaging.services import publish

        publish(f"macro:{workspace_key}:{event}", {"id": workspace_key, "event": event})
    except Exception:  # pragma: no cover - the store write already succeeded
        pass


class PersonalMacrosTool:
    """personal-macros — list / read / write / select the agent's own macro sets."""

    name = "Personal Macros"
    slug = "personal-macros"
    capability = "file-write"
    needs_workspace = True
    description = (
        "Your OWN macro sets — the prompt banks that live in your workspace "
        "(agents/<you>/macros/*.json, up to 5 sets of 5 prompts). "
        "On the chat keyboard YOUR sets are the M keys: M1..M5 in topic order — "
        "each M key puts its set's prompts on F1..F5. "
        "list: your sets with their M slot, and `live` — the set your saved selection "
        "puts on the keys (bank/set/prompts; null when none or when the user has moved "
        "the keys to another topic). "
        "read: one set's prompts (f1_macro..f5_macro). "
        "write: create or edit a set (name; topic defaults to the name; description; "
        "f1_macro..f5_macro — at least one prompt). "
        "select: put one of your sets on the chat's keys — the same as pressing its "
        "M key (it goes on the Personal bank, its prompts on F1..F5). "
        "Returns the VERIFIED read-back — always confirm it matches what you intended. "
        "No A-key actions: the desk's action keys are the desk's."
    )
    icon = "keyboard"
    color = "#8B5CF6"
    tags = ["op:write", "purpose:self-state", "source:workspace", "sandboxed", "stateful"]
    config_schema: Dict[str, Any] = {"type": "object", "properties": {}, "required": []}
    arguments_schema: Dict[str, Any] = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["list", "read", "write", "select"],
                "description": "list your sets · read one · write (create/edit) one · select one for the F keys",
            },
            "topic": {
                "type": "string",
                "description": "The set's topic — its key (for read/select; for write defaults to name)",
            },
            "name": {
                "type": "string",
                "description": "The set's display name (write)",
            },
            "description": {
                "type": "string",
                "description": "A short description of the set (write)",
            },
            "f1_macro": {"type": "string", "description": "Prompt for F1 (write)"},
            "f2_macro": {"type": "string", "description": "Prompt for F2 (write)"},
            "f3_macro": {"type": "string", "description": "Prompt for F3 (write)"},
            "f4_macro": {"type": "string", "description": "Prompt for F4 (write)"},
            "f5_macro": {"type": "string", "description": "Prompt for F5 (write)"},
        },
        "required": ["action"],
    }

    def __init__(self) -> None:
        pass

    async def execute(self, config: Optional[dict] = None, **kwargs: Any) -> dict[str, Any]:
        config = config or {}
        action = str(kwargs.get("action") or "").strip().lower()
        try:
            store = _store(config)
        except ValueError as exc:
            return {"success": False, "error": str(exc), "error_type": "validation"}

        if action == "list":
            sets, unreadable = store.scan()
            summary = [
                {
                    "m": record["m"],
                    "topic": record["topic"],
                    "name": record["name"],
                    "description": record["description"],
                    "prompts": sum(1 for p in record["prompts"] if p),
                }
                for record in numbered_sets(sets)
            ]
            selection = store.read_selection()
            result: dict[str, Any] = {
                "success": True,
                "action": "list",
                "sets": summary,
                "count": len(summary),
                "max_sets": MAX_SETS,
                "selection": selection,
                "live": compose_live(sets, selection),
            }
            if unreadable:
                result["unreadable"] = unreadable
            if not summary:
                result["message"] = (
                    "no personal macro sets yet — these are your own (the agent's, not the "
                    "user's); create one with action 'write' (name + f1_macro..f5_macro)"
                )
            return result

        if action == "read":
            try:
                record = store.read_set(kwargs.get("topic") or kwargs.get("name"))
            except ValueError as exc:
                return {"success": False, "error": str(exc), "error_type": "validation"}
            return {
                "success": True,
                "action": "read",
                "set": set_as_dict(record),
                "m": next(
                    (r["m"] for r in numbered_sets(store.list_sets()) if r["topic"] == record["topic"]),
                    None,
                ),
                "selection": store.read_selection(),
                "live": compose_live(store.list_sets(), store.read_selection()),
            }

        if action == "write":
            try:
                record = store.write_set(
                    topic=kwargs.get("topic"),
                    name=kwargs.get("name"),
                    description=kwargs.get("description"),
                    fields=kwargs,
                )
            except ValueError as exc:
                return {"success": False, "error": str(exc), "error_type": "validation"}
            sets = store.list_sets()
            _announce_macros(store.workspace_key, "updated")
            return {
                "success": True,
                "action": "write",
                "set": set_as_dict(record),
                "verified": set_as_dict(record),
                "count": len(sets),
            }

        if action == "select":
            try:
                selection = store.select_set(kwargs.get("topic") or kwargs.get("name"))
            except ValueError as exc:
                return {"success": False, "error": str(exc), "error_type": "validation"}
            _announce_macros(store.workspace_key, "selection")
            return {
                "success": True,
                "action": "select",
                "selection": selection,
                "verified": selection,
                "live": compose_live(store.list_sets(), selection),
            }

        return {
            "success": False,
            "error": f"Unknown action: {action!r} (list|read|write|select)",
            "error_type": "validation",
        }
