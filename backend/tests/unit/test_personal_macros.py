"""Agent-personal macro sets (Track D) — the workspace store, the tool, the API compose.

Pin the contract:
1. The store: one JSON file per set in agents/<key>/macros/, the macro_sets field names,
   five sets / five prompts, a set needs a prompt, overwrite by topic, list sorted.
2. The selection file: select -> meta_topic_id -1 + the set's topic; verified read-back.
3. The tool: list (honest empty), read, write (validated + verified read-back), select;
   no workspace -> a clear refusal.
4. The API compose: namespaced topics (`personal:<key>:<topic>`) + a display label; the
   synthesized Personal meta topic id -1 with the sets mapped in order; negative ids;
   the selection served with the meta topics; the selection write endpoint.
"""

import json

import pytest

from app.domain.macros.personal import (
    MAX_SETS,
    PERSONAL_META_TOPIC_ID,
    PersonalMacroStore,
    compose_live,
    compose_macro_sets,
    compose_meta_topic,
    namespaced_topic,
    numbered_sets,
)
from app.domain.tools.builtin.personal_macros_handler import PersonalMacrosTool


# ---------------------------------------------------------------------------
# 1. The store
# ---------------------------------------------------------------------------


def test_store_roundtrip_write_read_list(tmp_path):
    store = PersonalMacroStore(base_dir=tmp_path)
    assert store.list_sets() == []

    record = store.write_set(
        topic=None,
        name="Tech Watch",
        description="tech beat",
        fields={"f1_macro": "What is new in chips?", "f2_macro": "Check RAM prices"},
    )
    assert record["topic"] == "Tech Watch"
    assert record["prompts"][0] == "What is new in chips?"
    assert record["prompts"][2:] == ["", "", ""]

    # the file on disk carries the macro_sets field names
    files = list((tmp_path / "macros").glob("*.json"))
    assert len(files) == 1
    on_disk = json.loads(files[0].read_text(encoding="utf-8"))
    assert set(on_disk) == {
        "topic",
        "name",
        "description",
        "f1_macro",
        "f2_macro",
        "f3_macro",
        "f4_macro",
        "f5_macro",
    }
    assert on_disk["topic"] == "Tech Watch"

    # edit by topic (case-insensitive) overwrites the same file
    again = store.write_set(topic="tech watch", name="Tech Watch", fields={"f1_macro": "Updated"})
    assert again["prompts"][0] == "Updated"
    assert len(list((tmp_path / "macros").glob("*.json"))) == 1

    # naming with only a name -> topic defaults to the name
    store.write_set(topic=None, name="World Desk", fields={"f1_macro": "Headlines above"})
    assert [s["topic"] for s in store.list_sets()] == ["Tech Watch", "World Desk"]
    assert store.find("tech watch")["topic"] == "Tech Watch"


def test_store_validation(tmp_path):
    store = PersonalMacroStore(base_dir=tmp_path)
    with pytest.raises(ValueError, match="at least one non-empty prompt"):
        store.write_set(topic=None, name="Empty", fields={"f1_macro": "   "})
    with pytest.raises(ValueError, match="needs a name"):
        store.write_set(topic=None, name="  ", fields={"f1_macro": "x"})
    with pytest.raises(ValueError, match="no personal macro sets yet"):
        store.read_set("nope")


def test_store_five_set_cap(tmp_path):
    store = PersonalMacroStore(base_dir=tmp_path)
    for n in range(MAX_SETS):
        store.write_set(topic=None, name=f"Set {n}", fields={"f1_macro": f"prompt {n}"})
    with pytest.raises(ValueError, match="already holds 5 sets"):
        store.write_set(topic=None, name="Set Six", fields={"f1_macro": "one too many"})
    # editing one of the five still works
    store.write_set(topic="Set 0", name="Set 0", fields={"f1_macro": "edited"})
    assert len(store.list_sets()) == MAX_SETS


def test_store_selection_roundtrip(tmp_path):
    store = PersonalMacroStore(base_dir=tmp_path)
    assert store.read_selection() is None
    store.write_set(topic=None, name="Tech Watch", fields={"f1_macro": "prompt"})

    selection = store.select_set("tech watch")
    assert selection["meta_topic_id"] == PERSONAL_META_TOPIC_ID
    assert selection["set"] == "Tech Watch"
    assert store.read_selection() == selection

    # a DB-topic pick clears the set
    picked = store.write_selection(meta_topic_id=34, set_topic=None)
    assert picked["meta_topic_id"] == 34 and picked["set"] is None

    with pytest.raises(ValueError, match="no personal macro set named"):
        store.select_set("missing")


def test_store_unreadable_file_is_reported_not_fatal(tmp_path):
    store = PersonalMacroStore(base_dir=tmp_path)
    store.write_set(topic=None, name="Good", fields={"f1_macro": "hello"})
    (tmp_path / "macros" / "broken.json").write_text("{not json", encoding="utf-8")
    sets, unreadable = store.scan()
    assert [s["topic"] for s in sets] == ["Good"]
    assert unreadable == ["broken.json"]


def test_numbered_sets_and_live_readback(tmp_path):
    """The M slots are the composed order; `live` resolves the selection to key state."""
    store = PersonalMacroStore(base_dir=tmp_path)
    store.write_set(topic=None, name="Tech Watch", fields={"f1_macro": "chips"})
    store.write_set(topic=None, name="World Desk", fields={"f1_macro": "headlines"})
    sets = store.list_sets()

    assert [r["m"] for r in numbered_sets(sets)] == [1, 2]
    assert [r["topic"] for r in numbered_sets(sets)] == ["Tech Watch", "World Desk"]

    # no selection on file -> the bank knows nothing about the keys
    assert compose_live(sets, None)["bank"] == "none"

    # a personal pick resolves to its M slot + the prompts on F1..F5
    live = compose_live(sets, store.select_set("World Desk"))
    assert live["bank"] == "personal" and live["m"] == 2 and live["set"] == "World Desk"
    assert live["keys"]["f1_macro"] == "headlines"

    # the user moved the keys to a shared meta topic -> no personal prompt is on them
    other = compose_live(sets, store.write_selection(meta_topic_id=34, set_topic=None))
    assert other["bank"] == "meta_topic" and other["meta_topic_id"] == 34

    # a selected set since deleted is reported, never invented
    gone = compose_live(sets, {"meta_topic_id": -1, "set": "Deleted"})
    assert gone["bank"] == "personal" and gone["m"] is None and "no longer" in gone["note"]


# ---------------------------------------------------------------------------
# 2. The tool
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_tool_actions(tmp_path):
    tool = PersonalMacrosTool()
    config = {"base_path": str(tmp_path)}

    empty = await tool.execute(config=config, action="list")
    assert empty["success"] is True and empty["count"] == 0 and empty["sets"] == []
    assert "no personal macro sets yet" in empty["message"]

    written = await tool.execute(
        config=config,
        action="write",
        name="Tech Watch",
        description="tech beat",
        f1_macro="What is new in chips?",
        f2_macro="Check RAM prices",
    )
    assert written["success"] is True
    assert written["verified"]["topic"] == "Tech Watch"
    assert written["set"]["f1_macro"] == "What is new in chips?"

    listed = await tool.execute(config=config, action="list")
    assert listed["count"] == 1
    assert listed["sets"][0]["prompts"] == 2
    assert listed["sets"][0]["m"] == 1
    assert listed["selection"] is None
    assert listed["live"]["bank"] == "none"

    read = await tool.execute(config=config, action="read", topic="tech watch")
    assert read["set"]["f2_macro"] == "Check RAM prices"
    assert read["m"] == 1

    selected = await tool.execute(config=config, action="select", topic="Tech Watch")
    assert selected["selection"]["meta_topic_id"] == PERSONAL_META_TOPIC_ID
    assert selected["selection"]["set"] == "Tech Watch"
    assert selected["live"]["bank"] == "personal"
    assert selected["live"]["m"] == 1
    assert selected["live"]["keys"]["f1_macro"] == "What is new in chips?"

    bad = await tool.execute(config=config, action="select", topic="Nope")
    assert bad["success"] is False and bad["error_type"] == "validation"
    assert "Available: Tech Watch" in bad["error"]

    bad_action = await tool.execute(config=config, action="dance")
    assert bad_action["success"] is False


@pytest.mark.asyncio
async def test_tool_without_workspace_refuses():
    tool = PersonalMacrosTool()
    result = await tool.execute(config={}, action="list")
    assert result["success"] is False
    assert "no workspace" in result["error"]


# ---------------------------------------------------------------------------
# 3. The compose
# ---------------------------------------------------------------------------


def test_compose_namespaces_and_labels(tmp_path):
    store = PersonalMacroStore(base_dir=tmp_path)
    store.write_set(topic=None, name="Tech Watch", fields={"f1_macro": "one"})
    store.write_set(topic=None, name="World Desk", fields={"f1_macro": "two"})
    sets = store.list_sets()

    meta = compose_meta_topic("bob", sets)
    assert meta["id"] == PERSONAL_META_TOPIC_ID == -1
    assert meta["name"] == "Personal"
    assert [m["topic"] for m in meta["topic_mappings"]] == [
        namespaced_topic("bob", "Tech Watch"),
        namespaced_topic("bob", "World Desk"),
    ]
    assert [m["label"] for m in meta["topic_mappings"]] == ["Tech Watch", "World Desk"]
    assert [m["slot_start"] for m in meta["topic_mappings"]] == ["F1", "F6"]

    composed = compose_macro_sets("bob", sets)
    assert [c["id"] for c in composed] == [-1, -2]
    assert composed[0]["topic"] == namespaced_topic("bob", "Tech Watch")
    assert composed[0]["f1_macro"] == "one" and composed[0]["f2_macro"] is None


# ---------------------------------------------------------------------------
# 4. The API: compose with agent_id + the selection endpoint
# ---------------------------------------------------------------------------


async def _make_agent(db, workspace_key: str):
    from app.infrastructure.database.models import Agent

    agent = Agent(
        name=f"Test {workspace_key}",
        provider="ollama",
        model="test",
        workspace_key=workspace_key,
        is_active=True,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@pytest.mark.asyncio
async def test_meta_topics_compose_personal_and_selection(test_session, tmp_path, monkeypatch):
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    agent = await _make_agent(test_session, "pmtest")

    # no folder yet -> nothing composed, no selection
    from app.api.v1.macros.router import list_meta_topics

    plain = await list_meta_topics(user_key=None, all=False, agent_id=agent.id, db=test_session)
    assert all(mt.id != PERSONAL_META_TOPIC_ID for mt in plain.meta_topics)
    assert plain.personal_selection is None

    store = PersonalMacroStore(workspace_key="pmtest")
    store.write_set(topic=None, name="Tech Watch", fields={"f1_macro": "one"})
    store.select_set("Tech Watch")

    composed = await list_meta_topics(user_key=None, all=False, agent_id=agent.id, db=test_session)
    personal = next(mt for mt in composed.meta_topics if mt.id == PERSONAL_META_TOPIC_ID)
    assert personal.name == "Personal"
    assert personal.topic_mappings[0].topic == namespaced_topic("pmtest", "Tech Watch")
    assert personal.topic_mappings[0].label == "Tech Watch"
    assert composed.personal_selection is not None
    assert composed.personal_selection.meta_topic_id == PERSONAL_META_TOPIC_ID
    assert composed.personal_selection.set == "Tech Watch"

    # the macro sets read composes the same namespaced set
    from app.api.v1.macros.router import list_macro_sets

    sets_resp = await list_macro_sets(
        topic=None, user_key=None, all=True, agent_id=agent.id, db=test_session
    )
    mine = [ms for ms in sets_resp.macro_sets if ms.topic == namespaced_topic("pmtest", "Tech Watch")]
    assert len(mine) == 1 and mine[0].f1_macro == "one" and mine[0].id < 0


@pytest.mark.asyncio
async def test_agent_selection_endpoint(test_session, tmp_path, monkeypatch):
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    agent = await _make_agent(test_session, "seltest")
    store = PersonalMacroStore(workspace_key="seltest")
    store.write_set(topic=None, name="Tech Watch", fields={"f1_macro": "one"})

    from app.api.v1.macros.router import write_agent_selection
    from app.domain.macros.schemas import AgentSelectionWrite

    written = await write_agent_selection(
        AgentSelectionWrite(agent_id=agent.id, meta_topic_id=PERSONAL_META_TOPIC_ID, set="Tech Watch"),
        test_session,
    )
    assert written["success"] is True
    assert written["selection"]["set"] == "Tech Watch"
    assert store.read_selection()["meta_topic_id"] == PERSONAL_META_TOPIC_ID

    # a DB meta topic pick clears the set
    picked = await write_agent_selection(
        AgentSelectionWrite(agent_id=agent.id, meta_topic_id=34, set=None), test_session
    )
    assert picked["selection"]["meta_topic_id"] == 34
    assert picked["selection"]["set"] is None

    # an unknown set is refused
    with pytest.raises(Exception) as exc:
        await write_agent_selection(
            AgentSelectionWrite(agent_id=agent.id, meta_topic_id=-1, set="Nope"), test_session
        )
    assert "Nope" in str(exc.value)


@pytest.mark.asyncio
async def test_agent_selection_unknown_agent(test_session):
    from app.api.v1.macros.router import write_agent_selection
    from app.domain.macros.schemas import AgentSelectionWrite

    with pytest.raises(Exception) as exc:
        await write_agent_selection(
            AgentSelectionWrite(agent_id=999999, meta_topic_id=1, set=None), test_session
        )
    assert "no workspace" in str(exc.value)
