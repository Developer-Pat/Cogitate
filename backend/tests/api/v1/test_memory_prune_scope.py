"""The memory prune is scoped to the agent it names (comp 111).

The Memory card renders "Prune (30d)" inside ONE agent's tab, and the request carried only `max_days`.
The endpoint pruned every agent's store. Now a folder rides the request: that agent's per-agent
`cognitive_memory.db` is pruned, and no other agent's rows are touched. A request without a folder keeps
the shared-store maintenance behaviour; an invalid folder name is refused (the folder becomes a path).
"""

import sqlite3
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient

from app.core.config import Paths, get_settings

AGENTS_DIR = Path(str(Paths.from_settings(get_settings()).agents_dir))

SCHEMA = """
CREATE TABLE cognitive_memory (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL,
    turn_count  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
)
"""


def _make_agent_db(folder: str) -> Path:
    """A per-agent memory DB with one OLD row and one FRESH row."""
    db_path = AGENTS_DIR / folder / "cognitive_memory.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO cognitive_memory (key, value, updated_at) VALUES (?, ?, datetime('now', '-60 days'))",
            (f"agent_1:{folder}-old", "{}"),
        )
        conn.execute(
            "INSERT INTO cognitive_memory (key, value) VALUES (?, ?)",
            (f"agent_1:{folder}-fresh", "{}"),
        )
        conn.commit()
    finally:
        conn.close()
    return db_path


def _keys(db_path: Path) -> set[str]:
    conn = sqlite3.connect(db_path)
    try:
        return {row[0] for row in conn.execute("SELECT key FROM cognitive_memory").fetchall()}
    finally:
        conn.close()


@pytest.fixture()
def two_agents():
    suffix = uuid.uuid4().hex[:8]
    alpha, beta = f"prune-alpha-{suffix}", f"prune-beta-{suffix}"
    alpha_db = _make_agent_db(alpha)
    beta_db = _make_agent_db(beta)
    try:
        yield alpha, beta, alpha_db, beta_db
    finally:
        for folder in (alpha, beta):
            folder_path = AGENTS_DIR / folder
            for child in folder_path.glob("*"):
                child.unlink()
            folder_path.rmdir()


@pytest.mark.anyio
async def test_prune_with_a_folder_leaves_other_agents_alone(client: AsyncClient, two_agents) -> None:
    alpha, beta, alpha_db, beta_db = two_agents

    response = await client.post(
        "/api/v1/cognitive/memory/prune", json={"max_days": 30, "agent_folder": alpha}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["agent_folder"] == alpha
    assert body["pruned"] == 1

    alpha_keys = _keys(alpha_db)
    assert alpha_keys == {f"agent_1:{alpha}-fresh"}, "the old row should be gone, the fresh one kept"
    assert _keys(beta_db) == {f"agent_1:{beta}-old", f"agent_1:{beta}-fresh"}, "another agent was pruned"


@pytest.mark.anyio
async def test_prune_refuses_a_folder_name_that_could_be_a_path(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/cognitive/memory/prune", json={"max_days": 30, "agent_folder": "../etc"}
    )

    assert response.status_code == 400, response.text


@pytest.mark.anyio
async def test_prune_for_an_agent_with_no_store_prunes_nothing(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/cognitive/memory/prune", json={"max_days": 30, "agent_folder": "no-such-agent-xyz"}
    )

    assert response.status_code == 200, response.text
    assert response.json()["pruned"] == 0
