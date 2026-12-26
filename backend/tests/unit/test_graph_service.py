"""The knowledge-graph service tests.

The GraphService + the derived FK walk + the wiki graph:
- the service resolves entities across both providers
- the derived graph answers 'what fires this workflow' (the
  semantic trigger edges)
- the wiki graph answers 'which pages relate to X'
- graph-query works through the registry (the tool path)
"""
import asyncio
import shutil
import sqlite3

import pytest

from app.domain.graph import GraphService
from app.domain.graph.derived import DerivedGraphProvider
from app.domain.graph.wiki import WikiGraphProvider

#: The agent this module walks. The catalog fixture carries no `agents` (the roster
#: is the installation's own), so the copy gets one probe agent with one tool link.
PROBE_AGENT = "Graph Probe"
PROBE_AGENT_ID = 9001
PROBE_LINK_ID = "graph-probe-link"


@pytest.fixture(autouse=True)
def _app_db(tmp_path, monkeypatch, live_db_path):
    """Point the app's RESOLVER at a COPY of the installation's database.

    The graph is walked over real content (the wiki pages, the catalog, the probe agent
    seeded below), so the copy is the fixture — `live_db_path` is the suite's own source
    for "the real database". What this pins is the RESOLUTION: `Paths.from_settings`,
    which is what the providers and the graph-query tool read. The class attribute
    (`Paths.shared_db`) is a dataclass FIELD DEFAULT that ignores DATABASE_URL —
    patching it, as this module used to, pinned nothing and left the providers
    reading whatever the operator's live database happened to hold.
    """
    from app.core.config import Paths as CorePaths
    from tests import conftest as cf

    db_copy = tmp_path / "cogitate.db"
    shutil.copy(live_db_path, db_copy)
    # THE CONTENT IS RESTORED INTO THE COPY. The suite truncates every
    # ORM-managed table between tests, so a copy taken later in a run (or on a
    # clean clone, where the sandbox was built by `create_all`) has an empty
    # catalog and the walk finds no triggers, no tools, no workflows. The
    # reference rows are what "the installation's database" MEANS here.
    cf._load_reference_rows(str(db_copy))
    # THE AGENT IS THE TEST'S OWN. `agents` / `agent_tools` are not catalog rows, so
    # the walk's subject is seeded into the copy beside its one tool link.
    conn = sqlite3.connect(str(db_copy))
    try:
        tool_id = conn.execute("SELECT id FROM tools WHERE slug = 'datetime'").fetchone()[0]
        # NAME EVERY NOT NULL COLUMN WITH NO SQL DEFAULT. The ORM-side `default=` values
        # (execution_mode, is_builtin, allow_delegation, fallback_enabled) are Python-side
        # only — a fresh schema built by create_all or the baseline migration has no DEFAULT
        # clause for them, so a raw INSERT that omits one fails on a runner (measured in CI:
        # NOT NULL constraint failed: agents.execution_mode). The local installation's DB
        # only carries those defaults from an old ALTER TABLE.
        conn.execute(
            "INSERT INTO agents (id, name, description, provider, model, is_active, "
            "is_builtin, allow_delegation, fallback_enabled, execution_mode) "
            "VALUES (?, ?, ?, ?, ?, 1, 0, 1, 1, 'llm')",
            (PROBE_AGENT_ID, PROBE_AGENT, "the graph walk's subject", "ollama", "probe-model"),
        )
        conn.execute(
            "INSERT INTO agent_tools (id, agent_id, tool_id, is_enabled, priority, config) "
            "VALUES (?, ?, ?, 1, 0, '{}')",
            (PROBE_LINK_ID, str(PROBE_AGENT_ID), tool_id),
        )
        conn.commit()
    finally:
        conn.close()
    # Resolved BEFORE the patch — `rooted_at` derives through `from_settings`.
    sandbox = CorePaths.rooted_at(db_copy)
    monkeypatch.setattr(CorePaths, "from_settings", classmethod(lambda cls, _settings: sandbox))


@pytest.fixture
def svc(_app_db):
    return GraphService([DerivedGraphProvider(), WikiGraphProvider()])


def test_entity_resolution(svc):
    e = svc.get_entity("agent-hello")
    assert e is not None
    assert e["kind"] == "workflow"  # agent-hello IS the workflow template
    e2 = svc.get_entity("nope-nope")
    assert e2 is None


def test_derived_trigger_edges(svc):
    n = svc.get_neighbors("agent-hello")
    kinds = {ed["kind"] for ed in n["edges"]}
    assert "fires" in kinds
    assert any(ed["to"].startswith("workflow_triggers:") for ed in n["edges"])


def test_agent_neighbors(svc):
    """The agent's tool link is an edge — `agent_tools` declares no FK, so the
    walk reads it explicitly (`uses-tool`).

    The subject is the probe agent seeded by `_app_db`: the catalog fixture carries
    no agents, so the test brings its own rather than naming the install's Bob.
    """
    n = svc.get_neighbors(PROBE_AGENT)
    assert n["edges"], "the probe agent's link must produce an edge"
    assert {
        "kind": "uses-tool",
        "direction": "out",
        "to": "tools:datetime",
        "to_kind": "tool",
    } in n["edges"]


def test_wiki_graph_links(svc):
    e = svc.get_entity("workflow-system")
    assert e is not None
    assert e["kind"] == "wiki-page"
    n = svc.get_neighbors("workflow-system")
    assert len(n["edges"]) >= 1


def test_topology_shape(svc):
    t = svc.get_topology()
    assert len(t["nodes"]) > 500  # the wiki pages + the system entities
    assert len(t["edges"]) > 1000


@pytest.mark.asyncio
async def test_graph_query_tool():
    from app.domain.tools.registry import init_default_registry
    reg = init_default_registry()
    r = await reg.execute_tool("graph-query", {}, {"entity": "agent-hello"})
    assert r.get("success") is True
    assert r.get("verified") is True
    assert len(r.get("edges", [])) >= 1
    r2 = await reg.execute_tool("graph-query", {}, {"entity": "nope"})
    assert r2.get("success") is False
    assert r2.get("error_type") == "not_found"
