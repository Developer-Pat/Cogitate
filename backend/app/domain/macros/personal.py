"""Agent-personal macro sets — the agent's own prompt bank (Track D, 2026-12-22).

Every agent owns its macro sets as FILES inside its own workspace:

    agents/<workspace_key>/macros/<slug>.json      one file per set
    agents/<workspace_key>/macro-selection.json    the agent's F-key selection

The set file uses the same field names as a `macro_sets` row (`topic`, `name`,
`description`, `f1_macro` .. `f5_macro`) so nothing is translated:

    {"topic": "Tech Watch", "name": "Tech Watch",
     "description": "My tech-and-science beat prompts",
     "f1_macro": "…", "f2_macro": "…", "f3_macro": "", "f4_macro": "", "f5_macro": ""}

Limits (the M-key bank's size): at most five sets, five prompts a set.

The DB macro tables stay what they are (system + desk packs). The API composes the
agent's folder into the same shapes when an `agent_id` is passed: one synthesized
"Personal" meta topic (id -1) whose mappings are the folder's sets in order, plus
those sets with a NAMESPACED topic (`personal:<key>:<topic>`) so a personal set can
never collide with a DB topic — the keyboard looks sets up by topic name.

The selection file names the F-key choice:

    {"meta_topic_id": -1, "set": "Tech Watch", "updated_at": "…"}
    {"meta_topic_id": 34,  "set": null, "mapping_index": 2, "updated_at": "…"}   # a DB meta topic

`meta_topic_id` -1 = the Personal bank, and `set` = which personal set (its topic).
`mapping_index` is the M-key pick inside a shared (DB) meta topic — that pick used to live in
browser memory only and a reload reset it to M1 (2026-12-30). Old files have no such key; a
missing or negative value reads as None (the pick is 0).
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.core.path_lock import path_lock, write_atomic

logger = logging.getLogger(__name__)

MACROS_DIRNAME = "macros"
SELECTION_FILENAME = "macro-selection.json"

#: The synthesized "Personal" meta topic's id (the API composes it; never in the DB).
PERSONAL_META_TOPIC_ID = -1
PERSONAL_META_TOPIC_NAME = "Personal"

#: A set's topic inside the composed shapes: `personal:<workspace_key>:<topic>`.
TOPIC_PREFIX = "personal"

#: The keyboard's M keys: M1..M5. The bank itself holds any number of sets; a set can be
#: PLACED on a specific M key (`"m": 1..5` in its file) — the rest fill empty slots in topic order.
MAX_SLOTS = 5

PROMPT_FIELDS = ("f1_macro", "f2_macro", "f3_macro", "f4_macro", "f5_macro")


def namespaced_topic(workspace_key: str, topic: str) -> str:
    """The composed topic for a personal set — collision-proof against DB topics."""
    return f"{TOPIC_PREFIX}:{workspace_key}:{topic}"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "set"


def _clean_prompts(prompts: Optional[list[str]] = None, fields: Optional[dict] = None) -> list[str]:
    """Normalise the five F prompts: strip; blank means empty; at least one required."""
    if prompts is None:
        prompts = []
        for field in PROMPT_FIELDS:
            value = (fields or {}).get(field)
            prompts.append("" if value is None else str(value))
    out = [str(p).strip() if p is not None else "" for p in prompts][:5]
    out += [""] * (5 - len(out))
    if not any(out):
        raise ValueError("a macro set needs at least one non-empty prompt (f1_macro..f5_macro)")
    return out


def _normalize(data: Any, path: Path) -> dict:
    """One set file -> the canonical dict. Raises ValueError when malformed."""
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: not a JSON object")
    topic = str(data.get("topic") or data.get("name") or "").strip()
    if not topic:
        raise ValueError(f"{path.name}: no topic")
    name = str(data.get("name") or topic).strip()
    prompts = []
    for field in PROMPT_FIELDS:
        value = data.get(field)
        prompts.append("" if value is None else str(value).strip())
    if not any(prompts):
        raise ValueError(f"{path.name}: no prompts")
    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = None
    raw_slot = data.get("m")
    slot: Optional[int] = None
    if raw_slot not in (None, ""):
        try:
            slot = int(raw_slot)
        except (TypeError, ValueError):
            raise ValueError(f"{path.name}: m must be an M key (1..{MAX_SLOTS})")
        if not 1 <= slot <= MAX_SLOTS:
            raise ValueError(f"{path.name}: m must be an M key (1..{MAX_SLOTS})")
    return {
        "topic": topic,
        "name": name,
        "description": str(data.get("description") or "").strip(),
        "prompts": prompts,
        "m": slot,
        "path": str(path),
        "updated_at": mtime,
    }


def set_as_dict(set_record: dict) -> dict:
    """The set as the flat file shape (topic, name, description, f1..f5) + its prompts."""
    prompts = set_record["prompts"]
    return {
        "topic": set_record["topic"],
        "name": set_record["name"],
        "description": set_record["description"],
        **{field: prompts[i] for i, field in enumerate(PROMPT_FIELDS)},
    }


def arranged_sets(sets: list[dict]) -> list[Optional[dict]]:
    """The M1..M5 slots: a set placed on slot k (`m` == k), else the next unplaced set.

    Unplaced sets fill the remaining slots in topic order (the default load order).
    Returns `MAX_SLOTS` entries; `None` = an empty key.
    """
    placed = {record["m"]: record for record in sets if record.get("m")}
    unplaced = iter(record for record in sets if not record.get("m"))
    slots: list[Optional[dict]] = []
    for slot in range(1, MAX_SLOTS + 1):
        if slot in placed:
            slots.append(placed[slot])
        else:
            slots.append(next(unplaced, None))
    return slots


def numbered_sets(sets: list[dict]) -> list[dict]:
    """Every set with the `m` slot it occupies (1..5), or None when it has no M key."""
    slot_of: dict[str, int] = {}
    for index, record in enumerate(arranged_sets(sets)):
        if record is not None:
            slot_of[record["topic"]] = index + 1
    return [{**record, "m": slot_of.get(record["topic"])} for record in sets]


def compose_live(sets: list[dict], selection: Optional[dict]) -> dict:
    """Resolve the saved selection into what the Personal bank's keys show.

    The keyboard's M1..M5 are the arranged slots, the selected set's prompts sit on
    F1..F5. The selection file is the agent chat's last-known state; a positive
    meta_topic_id means the user moved the keys to a shared (DB) meta topic, so NO
    personal prompt is on them.
    """
    numbered = numbered_sets(sets)
    if selection is None:
        return {
            "bank": "none",
            "meta_topic_id": None,
            "note": (
                "no saved selection — the chat's keys follow the user's last pick, "
                "which is not recorded here"
            ),
        }
    meta_topic_id = selection.get("meta_topic_id")
    if meta_topic_id != PERSONAL_META_TOPIC_ID:
        return {
            "bank": "meta_topic",
            "meta_topic_id": meta_topic_id,
            "note": (
                "the keys are on a shared meta topic (not a personal set) — "
                "no personal prompt is on them"
            ),
        }
    wanted = (selection.get("set") or "").casefold()
    for record in numbered:
        if record["topic"].casefold() == wanted:
            live = {
                "bank": "personal",
                "meta_topic_id": PERSONAL_META_TOPIC_ID,
                "m": record["m"],
                "set": record["topic"],
                "keys": set_as_dict(record),
            }
            if record["m"] is None:
                live["note"] = "the selected set holds no M key — it is not on the keyboard"
            return live
    return {
        "bank": "personal",
        "meta_topic_id": PERSONAL_META_TOPIC_ID,
        "m": None,
        "set": None,
        "note": f"the selected set {selection.get('set')!r} is no longer in the folder",
    }


class PersonalMacroStore:
    """File-backed personal macro sets + selection for ONE agent workspace.

    Mirrors the other per-agent stores (AgentStateStore / AgentBeatStore): built from the
    workspace_key OR from an explicit base_dir (the tool gets the agent's own folder
    injected as config["base_path"] and passes THAT path — authoritative).
    """

    def __init__(self, workspace_key: str | None = None, base_dir: str | Path | None = None) -> None:
        from app.domain.agents.agent_state import workspace_path

        if base_dir is not None:
            self.agent_dir = Path(base_dir)
            self.workspace_key = self.agent_dir.name
        elif workspace_key:
            self.workspace_key = workspace_key
            self.agent_dir = workspace_path(workspace_key)
        else:
            raise ValueError("PersonalMacroStore needs a workspace_key or base_dir")
        self.root = self.agent_dir / MACROS_DIRNAME
        self.selection_path = self.agent_dir / SELECTION_FILENAME
        self._lock = path_lock(self.root)

    # ---- reading ------------------------------------------------------

    def scan(self) -> tuple[list[dict], list[str]]:
        """All readable sets (sorted by topic) and the names of files that could not be read."""
        sets: list[dict] = []
        unreadable: list[str] = []
        if not self.root.is_dir():
            return sets, unreadable
        for path in sorted(self.root.glob("*.json")):
            try:
                sets.append(_normalize(json.loads(path.read_text(encoding="utf-8")), path))
            except (OSError, json.JSONDecodeError, ValueError) as exc:
                logger.warning("personal macros: cannot read %s: %s", path.name, exc)
                unreadable.append(path.name)
        sets.sort(key=lambda s: s["topic"].casefold())
        return sets, unreadable

    def list_sets(self) -> list[dict]:
        return self.scan()[0]

    def find(self, key: str | None) -> Optional[dict]:
        """Find one set by its topic, its file slug, or its name — case-insensitive.

        Topic and slug win over a name; a name that matches more than one set is
        ambiguous and refused (the caller names the topic or slug instead).
        """
        wanted = (key or "").strip().casefold()
        if not wanted:
            return None
        sets = self.list_sets()
        for record in sets:
            if (
                record["topic"].casefold() == wanted
                or Path(record["path"]).stem.casefold() == wanted
            ):
                return record
        name_matches = [record for record in sets if record["name"].casefold() == wanted]
        if len(name_matches) == 1:
            return name_matches[0]
        if len(name_matches) > 1:
            topics = ", ".join(repr(record["topic"]) for record in name_matches)
            raise ValueError(
                f"the name {key!r} matches {len(name_matches)} sets ({topics}) — "
                "name the set by its topic or file slug"
            )
        return None

    def read_set(self, key: str | None) -> dict:
        record = self.find(key)
        if record is None:
            available = [s["topic"] for s in self.list_sets()]
            if not available:
                raise ValueError("no personal macro sets yet — write one first")
            raise ValueError(
                f"no personal macro set named {key!r}. Available: {', '.join(available)}"
            )
        return record

    # ---- writing ------------------------------------------------------

    def write_set(
        self,
        *,
        topic: str | None,
        name: str | None,
        description: str | None = None,
        prompts: Optional[list[str]] = None,
        fields: Optional[dict] = None,
        m: Optional[int] = None,
    ) -> dict:
        """Create or edit one set; returns the VERIFIED read-back from disk.

        `m` (optional, 1..5) places the set on that M key — swapping with a set that
        already holds it; omitted on an edit keeps the set's current placement.
        """
        clean_name = (name or "").strip()
        clean_topic = (topic or clean_name).strip()
        if not clean_topic:
            raise ValueError("a macro set needs a name (topic defaults to the name)")
        if not clean_name:
            clean_name = clean_topic
        cleaned = _clean_prompts(prompts, fields)
        slot: Optional[int] = None
        if m not in (None, ""):
            try:
                slot = int(m)
            except (TypeError, ValueError):
                raise ValueError(f"m must be an M key (1..{MAX_SLOTS}), got {m!r}")
            if not 1 <= slot <= MAX_SLOTS:
                raise ValueError(f"m must be an M key (1..{MAX_SLOTS}), got {m!r}")

        with self._lock:
            existing = self.find(clean_topic)
            previous_slot: Optional[int] = None
            if existing is None:
                path = self.root / f"{_slugify(clean_topic)}.json"
            else:
                path = Path(existing["path"])
                # keep the stored spelling — an edit by a different case never renames
                clean_topic = existing["topic"]
                previous_slot = existing.get("m")
                if not (name or "").strip():
                    clean_name = existing["name"]
                if description is None:
                    description = existing["description"]

            final_slot = slot if slot is not None else previous_slot
            if slot is not None:
                # the slot is held by another set -> it takes this set's old slot (or none)
                for other in self.list_sets():
                    if other["topic"] == clean_topic:
                        continue
                    if other.get("m") == slot:
                        displaced = previous_slot if previous_slot != slot else None
                        self._save_slot(other, displaced)

            document: dict[str, Any] = {
                "topic": clean_topic,
                "name": clean_name,
                "description": (description or "").strip(),
                **{field: cleaned[i] for i, field in enumerate(PROMPT_FIELDS)},
            }
            if final_slot is not None:
                document["m"] = final_slot
            write_atomic(path, json.dumps(document, indent=2) + "\n")

        # the verified read-back — what the disk now holds
        return self.read_set(clean_topic)

    def _save_slot(self, record: dict, slot: Optional[int]) -> None:
        """Rewrite one set's file with its M-key placement (None = unplaced)."""
        document: dict[str, Any] = {
            "topic": record["topic"],
            "name": record["name"],
            "description": record["description"],
            **{field: record["prompts"][i] for i, field in enumerate(PROMPT_FIELDS)},
        }
        if slot is not None:
            document["m"] = slot
        write_atomic(Path(record["path"]), json.dumps(document, indent=2) + "\n")

    def place(self, key: str | None, slot: Optional[int]) -> dict:
        """Put a set on an M key (`slot` 1..5), swap when it is held, or None to unplace."""
        record = self.read_set(key)
        if slot is not None and not 1 <= int(slot) <= MAX_SLOTS:
            raise ValueError(f"m must be an M key (1..{MAX_SLOTS}), got {slot!r}")
        with self._lock:
            sets = self.list_sets()
            current = next(s for s in sets if s["topic"] == record["topic"])
            old = current.get("m")
            if slot is not None:
                for other in sets:
                    if other["topic"] == current["topic"]:
                        continue
                    if other.get("m") == slot:
                        displaced = old if old is not None and old != slot else None
                        self._save_slot(other, displaced)
            self._save_slot(current, slot)
        return self.read_set(current["topic"])

    def delete_set(self, key: str | None) -> dict:
        """Delete one set's file. Returns the topic that was deleted."""
        record = self.read_set(key)
        with self._lock:
            path = Path(record["path"])
            if path.is_file():
                path.unlink()
        return {"topic": record["topic"], "deleted": True}

    # ---- the selection ------------------------------------------------

    def read_selection(self) -> Optional[dict]:
        """The agent's F-key selection, or None (no file / unreadable)."""
        if not self.selection_path.is_file():
            return None
        try:
            data = json.loads(self.selection_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("personal macros: cannot read selection %s: %s", self.selection_path, exc)
            return None
        if not isinstance(data, dict):
            return None
        meta_topic_id = data.get("meta_topic_id")
        if meta_topic_id is not None:
            try:
                meta_topic_id = int(meta_topic_id)
            except (TypeError, ValueError):
                meta_topic_id = None
        set_topic = data.get("set")
        set_topic = str(set_topic).strip() if set_topic not in (None, "") else None
        if meta_topic_id is None and set_topic is None:
            return None
        mapping_index = data.get("mapping_index")
        if mapping_index is not None:
            try:
                mapping_index = int(mapping_index)
            except (TypeError, ValueError):
                mapping_index = None
        if mapping_index is not None and mapping_index < 0:
            mapping_index = None
        return {
            "meta_topic_id": meta_topic_id,
            "set": set_topic,
            "mapping_index": mapping_index,
            "updated_at": data.get("updated_at"),
        }

    def write_selection(
        self,
        *,
        meta_topic_id: Optional[int] = None,
        set_topic: Optional[str] = None,
        mapping_index: Optional[int] = None,
    ) -> dict:
        """Write the agent's F-key selection; returns the VERIFIED read-back."""
        if mapping_index is not None:
            mapping_index = int(mapping_index)
            if mapping_index < 0:
                raise ValueError("mapping_index must be 0 or greater")
        document = {
            "meta_topic_id": meta_topic_id,
            "set": set_topic,
            "mapping_index": mapping_index,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            write_atomic(self.selection_path, json.dumps(document, indent=2) + "\n")
        read_back = self.read_selection()
        if read_back is None:  # pragma: no cover - a just-written file is readable
            raise ValueError("the selection file could not be read back")
        return read_back

    def select_set(self, key: str | None) -> dict:
        """Put one of the agent's sets on the F keys (the selection -> Personal + set)."""
        record = self.read_set(key)
        return self.write_selection(meta_topic_id=PERSONAL_META_TOPIC_ID, set_topic=record["topic"])


# ---------------------------------------------------------------------------
# Composing the folder into the macro API's shapes (D-4)
# ---------------------------------------------------------------------------


def compose_meta_topic(workspace_key: str, sets: list[dict]) -> dict:
    """The synthesized "Personal" meta topic for an agent's sets (the M1..M5 mappings).

    Slot k holds the set placed there (`m` == k) or the next unplaced set in topic
    order; an internal hole is an empty mapping (the keyboard disables it). Trailing
    empty slots are dropped.
    """
    stamp = datetime.now(timezone.utc)
    slots = arranged_sets(sets)
    while slots and slots[-1] is None:
        slots.pop()
    mappings = [
        {
            "topic": namespaced_topic(workspace_key, record["topic"]) if record else "",
            "slot_start": f"F{1 + 5 * index}",
            "label": record["topic"] if record else "",
        }
        for index, record in enumerate(slots)
    ]
    return {
        "id": PERSONAL_META_TOPIC_ID,
        "user_key": "",
        "name": PERSONAL_META_TOPIC_NAME,
        "description": f"{workspace_key}'s own macro sets (agents/{workspace_key}/macros)",
        "topic_mappings": mappings,
        "is_active": True,
        "created_at": stamp,
        "updated_at": stamp,
    }


def compose_macro_sets(workspace_key: str, sets: list[dict]) -> list[dict]:
    """The agent's sets in the macro-sets response shape (negative ids, namespaced topics)."""
    out: list[dict] = []
    fallback = datetime.now(timezone.utc)
    keyed = [record for record in arranged_sets(sets) if record is not None]
    keyed_topics = {record["topic"] for record in keyed}
    ordered = keyed + [record for record in sets if record["topic"] not in keyed_topics]
    for index, record in enumerate(ordered):
        stamp = (
            datetime.fromtimestamp(record["updated_at"], tz=timezone.utc)
            if record.get("updated_at")
            else fallback
        )
        out.append(
            {
                "id": -(index + 1),
                "user_key": "default",
                "namespace": "agent",
                "topic": namespaced_topic(workspace_key, record["topic"]),
                "name": record["name"],
                "mode_slug": None,
                "description": record["description"] or None,
                **{field: (record["prompts"][i] or None) for i, field in enumerate(PROMPT_FIELDS)},
                "is_active": True,
                "sort_order": index,
                "created_at": stamp,
                "updated_at": stamp,
            }
        )
    return out


async def workspace_key_for_agent(db: Any, agent_id: int) -> Optional[str]:
    """The agent's workspace key (the folder name under `agents/`), or None."""
    from sqlalchemy import select

    from app.infrastructure.database.models import Agent

    result = await db.execute(select(Agent.workspace_key).where(Agent.id == agent_id))
    value = result.scalar_one_or_none()
    return str(value) if value is not None else None
