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
    {"meta_topic_id": 34,  "set": null,        "updated_at": "…"}   # a DB meta topic

`meta_topic_id` -1 = the Personal bank, and `set` = which personal set (its topic).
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

MAX_SETS = 5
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
    return {
        "topic": topic,
        "name": name,
        "description": str(data.get("description") or "").strip(),
        "prompts": prompts,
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


def numbered_sets(sets: list[dict]) -> list[dict]:
    """The sets with their M slot (`m`: 1..5) — the order compose_meta_topic maps."""
    return [{"m": index + 1, **record} for index, record in enumerate(sets[:MAX_SETS])]


def compose_live(sets: list[dict], selection: Optional[dict]) -> dict:
    """Resolve the saved selection into what the Personal bank's keys show.

    The keyboard's M1..M5 are the folder's sets in composed (topic) order, and the
    selected set's prompts sit on F1..F5. The selection file is the agent chat's
    last-known state; a positive meta_topic_id means the user moved the keys to a
    shared (DB) meta topic, so NO personal prompt is on them.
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
            return {
                "bank": "personal",
                "meta_topic_id": PERSONAL_META_TOPIC_ID,
                "m": record["m"],
                "set": record["topic"],
                "keys": set_as_dict(record),
            }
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
        """Find one set by its topic (or its name) — case-insensitive."""
        wanted = (key or "").strip().casefold()
        if not wanted:
            return None
        for record in self.list_sets():
            if record["topic"].casefold() == wanted or record["name"].casefold() == wanted:
                return record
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
    ) -> dict:
        """Create or edit one set; returns the VERIFIED read-back from disk."""
        clean_name = (name or "").strip()
        clean_topic = (topic or clean_name).strip()
        if not clean_topic:
            raise ValueError("a macro set needs a name (topic defaults to the name)")
        if not clean_name:
            clean_name = clean_topic
        cleaned = _clean_prompts(prompts, fields)

        with self._lock:
            existing = self.find(clean_topic)
            if existing is None:
                sets = self.list_sets()
                if len(sets) >= MAX_SETS:
                    raise ValueError(
                        f"the personal macro folder already holds {MAX_SETS} sets "
                        f"({', '.join(s['topic'] for s in sets)}) — edit one of them "
                        "or remove a file with file-manager"
                    )
                path = self.root / f"{_slugify(clean_topic)}.json"
            else:
                path = Path(existing["path"])
                # keep the stored spelling — an edit by a different case never renames
                clean_topic = existing["topic"]
                if not (name or "").strip():
                    clean_name = existing["name"]
                if description is None:
                    description = existing["description"]

            document = {
                "topic": clean_topic,
                "name": clean_name,
                "description": (description or "").strip(),
                **{field: cleaned[i] for i, field in enumerate(PROMPT_FIELDS)},
            }
            write_atomic(path, json.dumps(document, indent=2) + "\n")

        # the verified read-back — what the disk now holds
        return self.read_set(clean_topic)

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
        return {
            "meta_topic_id": meta_topic_id,
            "set": set_topic,
            "updated_at": data.get("updated_at"),
        }

    def write_selection(
        self, *, meta_topic_id: Optional[int] = None, set_topic: Optional[str] = None
    ) -> dict:
        """Write the agent's F-key selection; returns the VERIFIED read-back."""
        document = {
            "meta_topic_id": meta_topic_id,
            "set": set_topic,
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
    """The synthesized "Personal" meta topic for an agent's sets (≤5 mappings)."""
    stamp = datetime.now(timezone.utc)
    mappings = [
        {
            "topic": namespaced_topic(workspace_key, record["topic"]),
            "slot_start": f"F{1 + 5 * index}",
            "label": record["topic"],
        }
        for index, record in enumerate(sets[:MAX_SETS])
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
    for index, record in enumerate(sets[:MAX_SETS]):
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
