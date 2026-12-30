"""The doc-index tool on a FRESH INSTALL (2026-12-30).

Found on the VM (Larry): `doc-index` answered "File not found at data/.doc_index.json" — a
derived file rebuilt only at the end of a RAG ingest, absent on a new install because `data/`
is gitignored. The tool now builds the JSON itself when the vector index holds chunks (a local
sqlite read, no model call), answers plainly when nothing is indexed yet, and retries its load
when the last state was an error so a regenerate needs no restart.
"""

from __future__ import annotations

import json
import sqlite3

import pytest

from app.core.config import Paths
from app.domain.tools.builtin import doc_index as mod
from app.domain.tools.builtin.doc_index import DocIndexTool

INDEX_JSON = {
    "version": 1,
    "topics": {
        "agents": {
            "title": "Agents",
            "description": "Documentation for agents.",
            "subtopics": {
                "Assignments": {
                    "description": "Documents related to assignments.",
                    "paths": ["wiki/dev-notes/agents/assignments.md"],
                }
            },
        }
    },
}


def _fresh_install(tmp_path, monkeypatch):
    """A project root with data/ and a vector DB path under it, no .doc_index.json."""
    monkeypatch.setattr(mod, "_PROJECT_ROOT", tmp_path)
    (tmp_path / "data").mkdir()
    db = tmp_path / "data" / "system_docs_vector.db"
    monkeypatch.setattr(Paths, "rag_index_path", db)
    return db


def _vector_db(path, source_paths: list[str]) -> None:
    conn = sqlite3.connect(str(path))
    conn.execute("CREATE TABLE doc_chunks (source_path TEXT)")
    conn.executemany(
        "INSERT INTO doc_chunks (source_path) VALUES (?)", [(p,) for p in source_paths]
    )
    conn.commit()
    conn.close()


@pytest.mark.asyncio
async def test_a_fresh_install_says_the_index_has_not_been_built_yet(tmp_path, monkeypatch):
    _fresh_install(tmp_path, monkeypatch)
    r = await DocIndexTool().execute({})
    assert r["success"] is False
    assert r["error_type"] == "IndexUnavailable"
    assert "has not been built yet" in r["error"]
    assert "Start Ingestion" in r["user_message"]
    assert "File not found" not in json.dumps(r), "a bare filename is not an answer"


@pytest.mark.asyncio
async def test_builds_the_index_from_the_vector_index_on_first_use(tmp_path, monkeypatch):
    db = _fresh_install(tmp_path, monkeypatch)
    _vector_db(db, ["wiki/dev-notes/agents/assignments.md"])
    assert not (tmp_path / "data" / ".doc_index.json").exists()

    r = await DocIndexTool().execute({})
    assert r["success"] is True
    assert r["source"] == "built"
    assert r["total_topics"] == 1
    assert r["topics"][0]["slug"] == "agents"
    written = json.loads((tmp_path / "data" / ".doc_index.json").read_text(encoding="utf-8"))
    assert "agents" in written["topics"]


@pytest.mark.asyncio
async def test_an_empty_vector_index_is_not_built_into_a_file(tmp_path, monkeypatch):
    db = _fresh_install(tmp_path, monkeypatch)
    _vector_db(db, [])
    r = await DocIndexTool().execute({"search": "agents"})
    assert r["success"] is False
    assert r["error_type"] == "IndexUnavailable"
    assert not (tmp_path / "data" / ".doc_index.json").exists()


@pytest.mark.asyncio
async def test_the_tool_recovers_once_the_index_appears(tmp_path, monkeypatch):
    """The instance is built at startup; an ingest later in the same run must be seen."""
    _fresh_install(tmp_path, monkeypatch)
    tool = DocIndexTool()
    assert (await tool.execute({}))["success"] is False

    (tmp_path / "data" / ".doc_index.json").write_text(
        json.dumps(INDEX_JSON), encoding="utf-8"
    )
    r = await tool.execute({})
    assert r["success"] is True
    assert r["source"] == "file"
    assert r["topics"][0]["title"] == "Agents"
