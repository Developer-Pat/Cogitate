"""The P5 memory identity — memory is keyed by the agent's HANDLE, not its numeric id.

A reinstall mints a new agent id (#19 → #59, measured in the P6 sandbox cycle); the workspace
folder (and its archive) carry the handle for the character's whole life. So the per-agent
memory DB — which lives inside that folder — keys its rows without any agent id, and the
shared store keys by `agent:<handle>:`. These tests pin the three shapes:

* a per-agent DB's turns/facts/summaries survive an id change (same handle, new id);
* a per-agent DB's legacy `agent_<id>:` rows are renamed when it is opened;
* the shared store uses `agent:<handle>:` and the boot migration renames legacy rows;
* a folderless descriptor keeps the legacy `agent_<id>:` namespace.
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from datetime import datetime, timezone

import pytest

from app.services.cognitive_pipeline.memory_manager import (
    KVStoreMemoryManager,
    memory_owner,
    memory_prefix,
    migrate_shared_memory_keys,
)
from app.services.cognitive_pipeline.models import AgentDescriptor, Context

TS = datetime.now(timezone.utc).isoformat()


@pytest.fixture
def per_agent_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    yield path
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture
def shared_db():
    project_dir, path = tempfile.mkstemp(suffix=".db")
    os.close(project_dir)
    yield path
    if os.path.exists(path):
        os.unlink(path)


def _keys(db_path: str) -> list[str]:
    conn = sqlite3.connect(db_path)
    try:
        return [row[0] for row in conn.execute("SELECT key FROM cognitive_memory ORDER BY key")]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# per-agent DB — the handle-free keys
# ---------------------------------------------------------------------------


async def test_a_per_agent_db_survives_a_new_agent_id(per_agent_db):
    """Remember as id 19 (`bob`), recall as id 59 (`bob`) — the rows travel with the folder."""
    manager = KVStoreMemoryManager(db_path=per_agent_db)
    old = AgentDescriptor(id=19, name="Bob", folder="bob")
    await manager.remember(
        context=Context(user_message="My name is Pat."), response="Noted, Pat.", agent=old
    )
    conn = sqlite3.connect(per_agent_db)
    conn.execute(
        "INSERT OR REPLACE INTO cognitive_memory (key, value, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("facts", json.dumps(["User is Pat."]), TS, TS),
    )
    conn.commit()
    conn.close()

    assert set(_keys(per_agent_db)) == {"session:default", "facts"}

    new = AgentDescriptor(id=59, name="Bob", folder="bob")
    recalled = await manager.recall(new)
    assert [entry["content"] for entry in recalled] == ["My name is Pat.", "Noted, Pat."]
    assert await manager.recall_facts(new) == ["User is Pat."]

    # the summary key needs no agent identity either
    new_agent = AgentDescriptor(id=60, name="Bob", folder="bob")
    assert manager._summary_key(new_agent, "s-9") == "summary:s-9"


async def test_a_per_agent_db_migrates_its_legacy_id_keys_on_open(per_agent_db):
    """A pre-P5 per-agent DB (`agent_<id>:` rows) is renamed when the manager opens it."""
    conn = sqlite3.connect(per_agent_db)
    conn.execute(
        "CREATE TABLE cognitive_memory (key TEXT PRIMARY KEY, value TEXT NOT NULL, "
        "turn_count INTEGER NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
        "updated_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.executemany(
        "INSERT INTO cognitive_memory (key, value, turn_count) VALUES (?, ?, ?)",
        [
            ("agent_7:default", json.dumps([{"role": "user", "content": "old turn"}]), 1),
            ("agent_7:facts", json.dumps(["old fact"]), 1),
            ("agent_7:summary:s1", json.dumps({"summary": "old summary", "turn_count": 3}), 3),
            ("summary:s2", json.dumps({"summary": "already free", "turn_count": 1}), 1),
        ],
    )
    conn.commit()
    conn.close()

    manager = KVStoreMemoryManager(db_path=per_agent_db)

    assert set(_keys(per_agent_db)) == {
        "session:default",
        "facts",
        "summary:s1",
        "summary:s2",
    }
    agent = AgentDescriptor(id=99, name="Bob", folder="bob")
    assert [e["content"] for e in await manager.recall(agent)] == ["old turn"]
    assert await manager.recall_facts(agent) == ["old fact"]
    assert "old summary" in await manager.recall_summaries(agent)


async def test_clear_agent_clears_every_row_of_the_per_agent_db(per_agent_db):
    manager = KVStoreMemoryManager(db_path=per_agent_db)
    agent = AgentDescriptor(id=1, name="Bob", folder="bob")
    await manager.remember(
        context=Context(user_message="hi"), response="hello", agent=agent
    )
    assert _keys(per_agent_db) == ["session:default"]

    await manager.clear_agent(agent)
    assert _keys(per_agent_db) == []


# ---------------------------------------------------------------------------
# shared store — the handle namespace
# ---------------------------------------------------------------------------


async def test_the_shared_store_keys_by_handle_and_a_folderless_descriptor_keeps_the_legacy_key(
    shared_db,
):
    manager = KVStoreMemoryManager(db_path=shared_db, max_turns=10)
    # shared mode is what `_is_deep=False` means; a db_path makes it deep, so drive the
    # helpers directly for the shared shapes
    manager._is_deep = False
    agent = AgentDescriptor(id=19, name="Bob", folder="bob")
    assert manager._store_key(agent, None) == "agent:bob:default"
    assert manager._facts_key(agent) == "agent:bob:facts"
    assert manager._summary_key(agent, "s1") == "agent:bob:summary:s1"
    assert memory_prefix(agent) == "agent:bob:"

    folderless = AgentDescriptor(id=19, name="Bob")
    assert manager._store_key(folderless, "s9") == "agent_19:s9"
    assert manager._facts_key(folderless) == "agent_19:facts"
    assert memory_owner(folderless) is None


async def test_migrate_shared_memory_keys_renames_by_handle_and_is_idempotent(shared_db):
    conn = sqlite3.connect(shared_db)
    conn.execute(
        "CREATE TABLE cognitive_memory (key TEXT PRIMARY KEY, value TEXT NOT NULL, "
        "turn_count INTEGER NOT NULL DEFAULT 0, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
        "updated_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.executemany(
        "INSERT INTO cognitive_memory (key, value, turn_count) VALUES (?, ?, ?)",
        [
            ("agent_19:default", "[]", 1),
            ("agent_19:facts", "[]", 1),
            ("agent_19:summary:s1", "{}", 1),
            ("agent_999:default", "[]", 1),  # an id with no handle → left alone
            ("agent:bob:default", "[]", 1),  # the target already exists for the first row
        ],
    )
    conn.commit()
    conn.close()

    renamed = migrate_shared_memory_keys({19: "bob"}, db_path=shared_db)

    assert renamed == 3
    assert set(_keys(shared_db)) == {
        "agent:bob:facts",
        "agent:bob:summary:s1",
        "agent:bob:default",
        "agent_999:default",
    }
    # idempotent — nothing left to rename
    assert migrate_shared_memory_keys({19: "bob"}, db_path=shared_db) == 0
