"""The generic manifest-driven provision command — validation, install, idempotency.

`scripts/core/provision_app.py` installs an application's wiring from the app's own
manifest (`desk.json`, served at `GET /api/manifest`): tool rows, the kit that grants
them, the macro topics, and the kit attachment. It knows no application by name, so
these tests run it against a synthetic manifest of their own — nothing here names the
News Desk — and assert the rows it writes, the idempotent re-run, and that a refused
manifest writes nothing.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

# scripts/ is at the project root; the sweep runs pytest from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))  # path-ok: locates the SOURCE tree to read source files; only DATA follows the installation root

from app.domain.agent_kits.model import AgentKit
from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.models import Tool
from app.domain.tools.tool_permission_models import ToolCollectionPermission
from app.infrastructure.database.models import Agent, MacroSet, MetaTopic
from scripts.core.provision_app import (
    ManifestError,
    provision_manifest,
    service_base_url,
    unprovision_manifest,
    validate_manifest,
)

BASE_URL = "http://acme.test:9999"

MANIFEST: dict[str, Any] = {
    "format_version": "1.0",
    "application": {
        "key": "acme-desk",
        "name": "Acme Desk",
        "version": "1.0.0",
        "description": "A synthetic application — the provision command's own test.",
    },
    "service": {
        "start": "uv run uvicorn acme.main:app --port 9999",
        "default_port": 9999,
        "base_url_env": "ACME_DESK_URL",
    },
    "kit": {
        "name": "Acme Desk Kit",
        "description": "The synthetic application's tools",
        "builtin_tools": ["acme-unsynced-builtin"],
    },
    "tools": [
        {
            "slug": "acme_read",
            "name": "Acme Read",
            "description": "Read one acme record by id.",
            "capability": "journal-read",
            "method": "POST",
            "path": "/api/acme/read",
            "tags": ["op:read", "purpose:acme"],
            "arguments_schema": {
                "type": "object",
                "properties": {"id": {"type": "integer"}},
                "required": ["id"],
            },
        },
        {
            "slug": "acme_write",
            "name": "Acme Write",
            "description": "Write one acme record.",
            "capability": "journal-write",
            "method": "POST",
            "path": "/api/acme/write",
            "tags": ["op:write", "purpose:acme"],
            "arguments_schema": {
                "type": "object",
                "properties": {"label": {"type": "string"}},
                "required": ["label"],
            },
        },
    ],
    "macro_topics": [
        {
            "name": "Acme Desk",
            "description": "The synthetic application's action keys",
            "namespace": "agent",
            "subtopics": [
                {
                    "topic": "Actions",
                    "name": "Actions",
                    "description": "The shared verbs",
                    "prompts": ["Do it.", "Do it again."],
                },
                {
                    "topic": "Notes",
                    "name": "Notes",
                    "description": "The notes",
                    "prompts": ["Show the notes."],
                },
            ],
        }
    ],
    "skills": ["acme-skill", "acme-second"],
}

SKILL_TEXTS = {
    "acme-skill": "---\nname: acme-skill\ndescription: \"The acme skill.\"\nversion: 1.0.0\n---\n\n# Acme skill\n\nDo the acme thing.\n",
    "acme-second": "---\nname: acme-second\ndescription: \"Another acme skill.\"\nversion: 1.0.0\n---\n\n# Another skill\n",
}


def mutated(**changes: Any) -> dict[str, Any]:
    """A deep copy of MANIFEST with top-level keys replaced."""
    changed = copy.deepcopy(MANIFEST)
    changed.update(changes)
    return changed


async def test_provision_writes_the_tools_the_kit_and_the_grants(
    test_session: AsyncSession,
) -> None:
    result = await provision_manifest(test_session, MANIFEST, base_url=BASE_URL)
    await test_session.flush()

    assert result["application"] == "Acme Desk"
    assert result["kit"] == "Acme Desk Kit"
    assert result["tools"] == ["acme_read", "acme_write"]
    assert result["builtin_missing"] == ["acme-unsynced-builtin"]
    assert result["members_created"] == 2  # one created member+grant per tool

    tools = (
        await test_session.execute(
            select(Tool).where(Tool.slug.in_(["acme_read", "acme_write"])).order_by(Tool.slug)
        )
    ).scalars().all()
    assert [tool.slug for tool in tools] == ["acme_read", "acme_write"]
    read = tools[0]
    assert read.type == "http"
    assert read.endpoint == "http://acme.test:9999/api/acme/read"
    assert read.capability == "journal-read"
    assert read.tags == ["op:read", "purpose:acme"]
    assert read.is_active is True
    assert read.arguments_schema["required"] == ["id"]

    kit = (
        await test_session.execute(
            select(Collection).where(
                Collection.name == "Acme Desk Kit", Collection.entity_type == "tool"
            )
        )
    ).scalars().one()
    assert kit.description == "The synthetic application's tools"
    members = (
        await test_session.execute(
            select(func.count())
            .select_from(CollectionItem)
            .where(CollectionItem.collection_id == kit.id)
        )
    ).scalar_one()
    perms = (
        await test_session.execute(
            select(ToolCollectionPermission).where(
                ToolCollectionPermission.collection_id == kit.id
            )
        )
    ).scalars().all()
    assert members == 2
    assert {perm.tool_id for perm in perms} == {tool.id.replace("-", "") for tool in tools}
    assert {perm.permission_level for perm in perms} == {"execute"}


async def test_provision_writes_the_macro_topic_and_its_subtopic_sets(
    test_session: AsyncSession,
) -> None:
    result = await provision_manifest(test_session, MANIFEST, base_url=BASE_URL)
    await test_session.flush()

    macros = result["macros"]
    assert len(macros) == 1
    assert macros[0]["meta_topic"] == "Acme Desk"
    assert macros[0]["meta_topic_created"] is True
    assert macros[0]["sets_created"] == ["Actions", "Notes"]

    meta = (
        await test_session.execute(select(MetaTopic).where(MetaTopic.name == "Acme Desk"))
    ).scalars().one()
    assert meta.namespace == "agent"
    assert '"slot_start": "A1"' in meta.topic_mappings
    assert '"slot_start": "A2"' in meta.topic_mappings

    sets = (
        await test_session.execute(
            select(MacroSet).where(MacroSet.topic.in_(["Actions", "Notes"]))
        )
    ).scalars().all()
    by_topic = {row.topic: row for row in sets}
    assert set(by_topic) == {"Actions", "Notes"}
    assert by_topic["Actions"].f1_macro == "Do it."
    assert by_topic["Actions"].f2_macro == "Do it again."
    assert by_topic["Actions"].f3_macro is None
    assert by_topic["Notes"].f1_macro == "Show the notes."
    assert by_topic["Notes"].sort_order == 1


async def test_a_second_run_creates_nothing_and_keeps_one_set_of_rows(
    test_session: AsyncSession,
) -> None:
    await provision_manifest(test_session, MANIFEST, base_url=BASE_URL)
    second = await provision_manifest(test_session, MANIFEST, base_url=BASE_URL)
    await test_session.flush()

    assert second["members_created"] == 0
    assert second["macros"][0]["meta_topic_created"] is False
    assert second["macros"][0]["sets_created"] == []
    assert second["macros"][0]["sets_present"] == ["Actions", "Notes"]
    tools = (
        await test_session.execute(
            select(func.count()).select_from(Tool).where(Tool.slug.in_(["acme_read", "acme_write"]))
        )
    ).scalar_one()
    sets = (
        await test_session.execute(
            select(func.count()).select_from(MacroSet).where(MacroSet.topic.in_(["Actions", "Notes"]))
        )
    ).scalar_one()
    assert tools == 2
    assert sets == 2


async def test_a_subtopic_added_later_gets_its_own_key_slot(
    test_session: AsyncSession,
) -> None:
    """The mapping was written once, at creation — a manifest that gains a
    sub-topic must reach the keys too (a set with no slot is unreachable)."""
    await provision_manifest(test_session, MANIFEST, base_url=BASE_URL)
    grown = copy.deepcopy(MANIFEST)
    grown["macro_topics"][0]["subtopics"].append(
        {
            "topic": "Builder",
            "name": "Builder",
            "description": "The builder",
            "prompts": ["Build it."],
        }
    )

    second = await provision_manifest(test_session, grown, base_url=BASE_URL)
    await test_session.flush()

    assert second["macros"][0]["sets_created"] == ["Builder"]
    assert second["macros"][0]["meta_topic_updated"] == ["Builder"]
    meta = (
        await test_session.execute(select(MetaTopic).where(MetaTopic.name == "Acme Desk"))
    ).scalars().one()
    assert json.loads(meta.topic_mappings) == [
        {"topic": "Actions", "slot_start": "A1"},
        {"topic": "Notes", "slot_start": "A2"},
        {"topic": "Builder", "slot_start": "A3"},
    ]


async def test_provision_attaches_the_kit_to_a_named_agent_and_reports_the_rest(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    agent = Agent(
        id=901,
        name="Acme Reporter",
        provider="ollama",
        model="test-model",
        workspace_key="acme-reporter",
    )
    test_session.add(agent)
    await test_session.flush()

    first = await provision_manifest(
        test_session,
        MANIFEST,
        base_url=BASE_URL,
        agents=["acme-reporter", "ghost"],
        skill_texts=SKILL_TEXTS,
    )
    second = await provision_manifest(
        test_session,
        MANIFEST,
        base_url=BASE_URL,
        agents=["acme-reporter"],
        skill_texts=SKILL_TEXTS,
    )
    assert first["attached"] == ["Acme Reporter (901)"]
    assert first["unresolved"] == ["ghost"]
    assert second["attached"] == []
    assert second["already"] == ["Acme Reporter (901)"]


async def test_provision_creates_the_team_and_adds_the_resolved_agents(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    team_spec = {
        "name": "Acme Desk Team",
        "icon": "📰",
        "description": "The acme reporters",
        "color": "#F59E0B",
    }
    manifest = mutated(team=team_spec)
    test_session.add_all(
        [
            Agent(
                id=911,
                name="Acme Reporter",
                provider="ollama",
                model="test-model",
                workspace_key="acme-reporter",
            ),
            Agent(
                id=912,
                name="Acme Second",
                provider="ollama",
                model="test-model",
                workspace_key="acme-second",
            ),
        ]
    )
    await test_session.flush()

    first = await provision_manifest(
        test_session,
        manifest,
        base_url=BASE_URL,
        agents=["acme-reporter"],
        skill_texts=SKILL_TEXTS,
    )
    await test_session.flush()
    assert first["team"]["created"] is True
    assert first["team"]["added"] == ["Acme Reporter"]

    team = (
        await test_session.execute(
            select(Collection).where(
                Collection.name == "Acme Desk Team", Collection.entity_type == "agent"
            )
        )
    ).scalars().one()
    assert (team.icon, team.color, team.description) == (
        "📰",
        "#F59E0B",
        "The acme reporters",
    )
    members = (
        await test_session.execute(
            select(CollectionItem).where(
                CollectionItem.collection_id == team.id,
                CollectionItem.entity_type == "agent",
            )
        )
    ).scalars().all()
    assert [(m.entity_id, m.entity_name) for m in members] == [("911", "Acme Reporter")]

    # a re-run finds the team, adds the newcomer once, and repeats nothing
    second = await provision_manifest(
        test_session,
        manifest,
        base_url=BASE_URL,
        agents=["acme-reporter", "acme-second"],
        skill_texts=SKILL_TEXTS,
    )
    await test_session.flush()
    assert second["team"]["created"] is False
    assert second["team"]["added"] == ["Acme Second"]
    assert second["team"]["present"] == ["Acme Reporter"]

    again = await provision_manifest(
        test_session,
        manifest,
        base_url=BASE_URL,
        agents=["acme-reporter", "acme-second"],
        skill_texts=SKILL_TEXTS,
    )
    assert again["team"]["added"] == []
    assert again["team"]["present"] == ["Acme Reporter", "Acme Second"]
    teams = (
        await test_session.execute(
            select(func.count())
            .select_from(Collection)
            .where(Collection.name == "Acme Desk Team", Collection.entity_type == "agent")
        )
    ).scalar_one()
    assert teams == 1


async def test_an_existing_team_is_found_by_name_not_recreated(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    existing = Collection(
        id="team-pre-existing",
        user_key="default",
        name="Newsroom",
        description="The news desk reporters",
        entity_type="agent",
        icon="📰",
        color="#F59E0B",
    )
    test_session.add(existing)
    test_session.add(
        Agent(
            id=913,
            name="Acme Reporter",
            provider="ollama",
            model="test-model",
            workspace_key="acme-reporter",
        )
    )
    await test_session.flush()

    result = await provision_manifest(
        test_session,
        mutated(
            team={
                "name": "Newsroom",
                "icon": "📰",
                "description": "The news desk reporters",
            }
        ),
        base_url=BASE_URL,
        agents=["acme-reporter"],
        skill_texts=SKILL_TEXTS,
    )
    await test_session.flush()
    assert result["team"]["created"] is False
    assert result["team"]["id"] == "team-pre-existing"
    assert result["team"]["added"] == ["Acme Reporter"]


async def test_provision_writes_the_desk_skills_into_the_agents_workspace(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    agent = Agent(
        id=902,
        name="Acme Reporter",
        provider="ollama",
        model="test-model",
        workspace_key="acme-reporter",
        skills=["grown-skill"],
    )
    test_session.add(agent)
    await test_session.flush()

    result = await provision_manifest(
        test_session,
        MANIFEST,
        base_url=BASE_URL,
        agents=["acme-reporter"],
        skill_texts=SKILL_TEXTS,
    )
    await test_session.flush()
    skills_dir = tmp_path / "acme-reporter" / "skills"
    assert (skills_dir / "acme-skill.skill.md").read_text(encoding="utf-8") == SKILL_TEXTS["acme-skill"]
    assert (skills_dir / "acme-second.skill.md").is_file()
    # the names join the agent's skills list; a grown skill is untouched
    assert agent.skills == ["grown-skill", "acme-skill", "acme-second"]
    assert result["skills"][0]["written"] == ["acme-skill", "acme-second"]
    # the desk-owned record names them
    import json as _json

    record = _json.loads((skills_dir / ".desk-skills.json").read_text(encoding="utf-8"))
    assert record == {"skills": ["acme-skill", "acme-second"]}

    # a second run: same text -> nothing written, nothing removed
    again = await provision_manifest(
        test_session, MANIFEST, base_url=BASE_URL, agents=["acme-reporter"], skill_texts=SKILL_TEXTS
    )
    assert again["skills"][0]["written"] == []
    assert again["skills"][0]["removed"] == []


async def test_a_skill_the_manifest_drops_is_removed_from_the_workspace(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    agent = Agent(
        id=903,
        name="Acme Reporter",
        provider="ollama",
        model="test-model",
        workspace_key="acme-reporter",
    )
    test_session.add(agent)
    await test_session.flush()
    await provision_manifest(
        test_session, MANIFEST, base_url=BASE_URL, agents=["acme-reporter"], skill_texts=SKILL_TEXTS
    )

    dropped = mutated(skills=["acme-skill"])
    second = await provision_manifest(
        test_session,
        dropped,
        base_url=BASE_URL,
        agents=["acme-reporter"],
        skill_texts={"acme-skill": SKILL_TEXTS["acme-skill"]},
    )
    assert second["skills"][0]["removed"] == ["acme-second"]
    assert (tmp_path / "acme-reporter" / "skills" / "acme-skill.skill.md").is_file()
    assert not (tmp_path / "acme-reporter" / "skills" / "acme-second.skill.md").exists()
    assert agent.skills == ["acme-skill"]


async def test_a_declared_skill_without_fetched_text_is_refused(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", tmp_path)
    agent = Agent(
        id=904,
        name="Acme Reporter",
        provider="ollama",
        model="test-model",
        workspace_key="acme-reporter",
    )
    test_session.add(agent)
    await test_session.flush()
    with pytest.raises(ManifestError, match="not fetched"):
        await provision_manifest(
            test_session, MANIFEST, base_url=BASE_URL, agents=["acme-reporter"]
        )


# ── the wiring record, and the removal mirror ───────────────────────────────────


def _bystander_manifest() -> dict[str, Any]:
    """A second synthetic application — its rows must survive the first one's removal."""
    tool = copy.deepcopy(MANIFEST["tools"][0])
    tool.update({"slug": "other_read", "name": "Other Read", "path": "/api/other/read"})
    topic = copy.deepcopy(MANIFEST["macro_topics"][0])
    topic.update({"name": "Other Desk"})
    topic["subtopics"] = [
        {
            "topic": "Other Actions",
            "name": "Other Actions",
            "description": "the other verbs",
            "prompts": ["Do the other thing."],
        }
    ]
    return mutated(
        application={
            "key": "by-stander",
            "name": "By Stander",
            "version": "1.0.0",
            "description": "a second synthetic application",
        },
        tools=[tool],
        kit={"name": "Other Kit", "description": "other", "builtin_tools": []},
        macro_topics=[topic],
        skills=[],
    )


async def test_provision_writes_a_wiring_record_that_unions_across_runs(
    test_session: AsyncSession, tmp_path: Path
) -> None:
    record_dir = tmp_path / "provisioned"
    await provision_manifest(test_session, MANIFEST, base_url=BASE_URL, record_dir=record_dir)
    await test_session.flush()
    path = record_dir / "acme-desk.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["application"] == "Acme Desk"
    assert record["application_key"] == "acme-desk"
    assert record["tools"] == ["acme_read", "acme_write"]
    assert record["kit"] == "Acme Desk Kit"
    assert record["macro_topics"] == [
        {
            "name": "Acme Desk",
            "sets": [
                {"topic": "Actions", "name": "Actions"},
                {"topic": "Notes", "name": "Notes"},
            ],
        }
    ]
    assert record["skills"] == ["acme-skill", "acme-second"]
    assert record["team"] is None
    assert record["provisioned_at"] and record["updated_at"]

    # a manifest that DROPS a tool still has it in the record (the union) — the
    # orphan must stay removable
    trimmed = mutated(tools=copy.deepcopy(MANIFEST["tools"][:1]))
    await provision_manifest(test_session, trimmed, base_url=BASE_URL, record_dir=record_dir)
    await test_session.flush()
    merged = json.loads(path.read_text(encoding="utf-8"))
    assert merged["tools"] == ["acme_read", "acme_write"]
    assert merged["provisioned_at"] == record["provisioned_at"]


async def test_unprovision_removes_the_records_rows_and_keeps_everything_else(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    agents_root = tmp_path / "agents"
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", agents_root)
    record_dir = tmp_path / "provisioned"
    for agent_id, key, name in (
        (921, "acme-reporter", "Acme Reporter"),
        (922, "acme-second", "Acme Second"),
    ):
        test_session.add(
            Agent(
                id=agent_id,
                name=name,
                provider="ollama",
                model="test-model",
                workspace_key=key,
                skills=["grown-skill"],
            )
        )
    await test_session.flush()

    with_team = mutated(
        team={"name": "Acme Desk Team", "icon": "🧪", "description": "the acme team"}
    )
    await provision_manifest(
        test_session,
        with_team,
        base_url=BASE_URL,
        agents=["acme-reporter", "acme-second"],
        skill_texts=SKILL_TEXTS,
        record_dir=record_dir,
    )
    await provision_manifest(
        test_session, _bystander_manifest(), base_url=BASE_URL, record_dir=record_dir
    )
    await test_session.flush()
    acme_kit = (
        await test_session.execute(
            select(Collection).where(Collection.name == "Acme Desk Kit")
        )
    ).scalars().one()

    record = json.loads((record_dir / "acme-desk.json").read_text(encoding="utf-8"))
    removed = await unprovision_manifest(test_session, record)
    await test_session.flush()

    assert removed["tools"]["removed"] == ["acme_read", "acme_write"]
    assert removed["tools"]["missing"] == []
    assert removed["kit"] == {"name": "Acme Desk Kit", "removed": True}
    assert removed["macros"][0]["meta_topic_removed"] is True
    assert removed["macros"][0]["sets_removed"] == ["Actions", "Notes"]
    assert removed["macros"][0]["sets_missing"] == []
    assert [entry["removed"] for entry in removed["skills"]] == [
        ["acme-skill", "acme-second"],
        ["acme-skill", "acme-second"],
    ]
    assert removed["team"] == {
        "name": "Acme Desk Team",
        "removed": ["Acme Reporter", "Acme Second"],
        "kept": True,
    }

    # the acme rows are gone …
    assert (
        await test_session.execute(
            select(func.count()).select_from(Tool).where(Tool.slug.like("acme_%"))
        )
    ).scalar_one() == 0
    assert (
        await test_session.execute(select(Collection).where(Collection.id == acme_kit.id))
    ).scalars().first() is None
    assert (
        await test_session.execute(
            select(func.count())
            .select_from(AgentKit)
            .where(AgentKit.kit_id == acme_kit.id)
        )
    ).scalar_one() == 0
    assert (
        await test_session.execute(
            select(func.count())
            .select_from(ToolCollectionPermission)
            .where(ToolCollectionPermission.collection_id == acme_kit.id)
        )
    ).scalar_one() == 0
    assert (
        await test_session.execute(select(MetaTopic).where(MetaTopic.name == "Acme Desk"))
    ).scalars().first() is None
    assert (
        await test_session.execute(
            select(func.count()).select_from(MacroSet).where(MacroSet.topic.in_(["Actions", "Notes"]))
        )
    ).scalar_one() == 0
    for key in ("acme-reporter", "acme-second"):
        skills_dir = agents_root / key / "skills"
        assert not (skills_dir / "acme-skill.skill.md").exists()
        assert not (skills_dir / "acme-second.skill.md").exists()
        assert not (skills_dir / ".desk-skills.json").exists()
    assert [entry["agent"] for entry in removed["skills"]] == [
        "Acme Reporter (921)",
        "Acme Second (922)",
    ]
    team = (
        await test_session.execute(
            select(Collection).where(Collection.name == "Acme Desk Team")
        )
    ).scalars().one()
    assert (
        await test_session.execute(
            select(func.count())
            .select_from(CollectionItem)
            .where(CollectionItem.collection_id == team.id)
        )
    ).scalar_one() == 0
    # the grown skill is kept
    acme_reporter = await test_session.get(Agent, 921)
    assert acme_reporter is not None and acme_reporter.skills == ["grown-skill"]

    # … and the bystander application's rows survive untouched
    other = (
        await test_session.execute(select(Tool).where(Tool.slug == "other_read"))
    ).scalars().one()
    other_kit = (
        await test_session.execute(select(Collection).where(Collection.name == "Other Kit"))
    ).scalars().one()
    grant = (
        await test_session.execute(
            select(ToolCollectionPermission).where(
                ToolCollectionPermission.collection_id == other_kit.id
            )
        )
    ).scalars().one()
    assert other.id.replace("-", "") == grant.tool_id
    assert (
        await test_session.execute(select(MetaTopic).where(MetaTopic.name == "Other Desk"))
    ).scalars().one() is not None
    assert (
        await test_session.execute(
            select(MacroSet).where(MacroSet.topic == "Other Actions")
        )
    ).scalars().one() is not None

    # a second removal is a no-op, not an error
    again = await unprovision_manifest(test_session, record)
    await test_session.flush()
    assert again["tools"] == {"removed": [], "missing": ["acme_read", "acme_write"]}
    assert again["kit"] == {"name": "Acme Desk Kit", "removed": False}
    assert again["macros"][0]["meta_topic_removed"] is False
    assert again["macros"][0]["sets_removed"] == []
    assert again["macros"][0]["sets_missing"] == ["Actions", "Notes"]
    assert all(entry.get("skipped") for entry in again["skills"])
    assert again["team"]["removed"] == []


async def test_unprovision_with_agents_narrows_skills_and_team_to_those_agents(
    test_session: AsyncSession, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    agents_root = tmp_path / "agents"
    monkeypatch.setattr("app.domain.agents.workspace.AGENTS_ROOT", agents_root)
    record_dir = tmp_path / "provisioned"
    for agent_id, key, name in (
        (931, "acme-reporter", "Acme Reporter"),
        (932, "acme-second", "Acme Second"),
    ):
        test_session.add(
            Agent(
                id=agent_id,
                name=name,
                provider="ollama",
                model="test-model",
                workspace_key=key,
            )
        )
    await test_session.flush()
    with_team = mutated(
        team={"name": "Acme Desk Team", "icon": "🧪", "description": "the acme team"}
    )
    await provision_manifest(
        test_session,
        with_team,
        base_url=BASE_URL,
        agents=["acme-reporter", "acme-second"],
        skill_texts=SKILL_TEXTS,
        record_dir=record_dir,
    )
    await test_session.flush()
    record = json.loads((record_dir / "acme-desk.json").read_text(encoding="utf-8"))

    removed = await unprovision_manifest(test_session, record, agents=["acme-reporter"])
    await test_session.flush()

    # only Acme Reporter's skills and team membership went; the other keeps theirs
    assert [entry["agent"] for entry in removed["skills"]] == ["Acme Reporter (931)"]
    assert removed["team"]["removed"] == ["Acme Reporter"]
    assert not (agents_root / "acme-reporter" / "skills" / "acme-skill.skill.md").exists()
    assert (agents_root / "acme-second" / "skills" / "acme-skill.skill.md").is_file()
    other = await test_session.get(Agent, 932)
    assert other is not None and "acme-skill" in (other.skills or [])


async def test_unprovision_never_removes_a_builtin_tool_row(
    test_session: AsyncSession,
) -> None:
    builtin = Tool(
        id="b" * 32,
        name="Builtin Widget",
        slug="builtin_widget",
        description="a shipped tool",
        type="builtin",
        is_builtin=True,
        config_schema={},
        arguments_schema={},
        capability="safe",
        tags=[],
        is_active=True,
    )
    test_session.add(builtin)
    await test_session.flush()
    record = {
        "application": "Acme Desk",
        "tools": ["builtin_widget"],
        "kit": None,
        "macro_topics": [],
        "team": None,
        "agents": [],
    }
    removed = await unprovision_manifest(test_session, record)
    assert removed["tools"] == {"removed": [], "missing": ["builtin_widget"]}
    still = (
        await test_session.execute(select(Tool).where(Tool.slug == "builtin_widget"))
    ).scalars().one()
    assert still.is_builtin is True


async def test_a_refused_manifest_writes_nothing(test_session: AsyncSession) -> None:
    bad = mutated()
    bad["tools"] = copy.deepcopy(MANIFEST["tools"])
    bad["tools"][0]["capability"] = "agent-admin"  # the keyed tier — refused
    with pytest.raises(ManifestError, match="keyed"):
        await provision_manifest(test_session, bad, base_url=BASE_URL)
    await test_session.flush()

    count = (
        await test_session.execute(
            select(func.count()).select_from(Tool).where(Tool.slug.like("acme_%"))
        )
    ).scalar_one()
    assert count == 0


def test_validation_refuses_bad_manifests_with_a_reason() -> None:
    validate_manifest(MANIFEST)  # the healthy baseline passes

    with pytest.raises(ManifestError, match="format_version"):
        validate_manifest(mutated(format_version="2.0"))

    no_kit = mutated()
    no_kit["kit"] = {"description": "nameless"}
    with pytest.raises(ManifestError, match="kit.name"):
        validate_manifest(no_kit)

    no_tools = mutated()
    no_tools["tools"] = []
    with pytest.raises(ManifestError, match="at least one tool"):
        validate_manifest(no_tools)

    unknown_capability = mutated()
    unknown_capability["tools"] = copy.deepcopy(MANIFEST["tools"])
    unknown_capability["tools"][0]["capability"] = "mind-reading"
    with pytest.raises(ManifestError, match="known capability"):
        validate_manifest(unknown_capability)

    keyed_capability = mutated()
    keyed_capability["tools"] = copy.deepcopy(MANIFEST["tools"])
    keyed_capability["tools"][0]["capability"] = "provider-admin"
    with pytest.raises(ManifestError, match="keyed"):
        validate_manifest(keyed_capability)

    get_method = mutated()
    get_method["tools"] = copy.deepcopy(MANIFEST["tools"])
    get_method["tools"][0]["method"] = "GET"
    with pytest.raises(ManifestError, match="POST"):
        validate_manifest(get_method)

    duplicate = mutated()
    duplicate["tools"] = copy.deepcopy(MANIFEST["tools"])
    duplicate["tools"][1]["slug"] = duplicate["tools"][0]["slug"]
    with pytest.raises(ManifestError, match="declared twice"):
        validate_manifest(duplicate)

    bad_required = mutated()
    bad_required["tools"] = copy.deepcopy(MANIFEST["tools"])
    bad_required["tools"][0]["arguments_schema"] = {
        "type": "object",
        "properties": {"id": {"type": "integer"}},
        "required": ["ghost"],
    }
    with pytest.raises(ManifestError, match="required"):
        validate_manifest(bad_required)

    too_many_prompts = mutated()
    too_many_prompts["macro_topics"] = copy.deepcopy(MANIFEST["macro_topics"])
    too_many_prompts["macro_topics"][0]["subtopics"][0]["prompts"] = list("abcdef")
    with pytest.raises(ManifestError, match="1..5"):
        validate_manifest(too_many_prompts)

    bad_skills = mutated(skills=["Not A Slug"])
    with pytest.raises(ManifestError, match="lowercase skill name"):
        validate_manifest(bad_skills)

    duplicate_skills = mutated(skills=["acme-skill", "acme-skill"])
    with pytest.raises(ManifestError, match="declared twice"):
        validate_manifest(duplicate_skills)

    skills_not_list = mutated(skills="acme-skill")
    with pytest.raises(ManifestError, match="list of skill names"):
        validate_manifest(skills_not_list)

    team_not_object = mutated(team="Newsroom")
    with pytest.raises(ManifestError, match="team must be an object"):
        validate_manifest(team_not_object)

    nameless_team = mutated(team={"icon": "📰"})
    with pytest.raises(ManifestError, match="team.name"):
        validate_manifest(nameless_team)

    bad_icon = mutated(team={"name": "Newsroom", "icon": 5})
    with pytest.raises(ManifestError, match="team.icon"):
        validate_manifest(bad_icon)


def test_the_base_url_precedence_order() -> None:
    manifest = mutated()
    assert (
        service_base_url(manifest, explicit="http://127.0.0.1:1234/", environ={})
        == "http://127.0.0.1:1234"
    )
    assert (
        service_base_url(
            manifest,
            manifest_url="http://desk.local:8787/api/manifest",
            environ={"ACME_DESK_URL": "http://ignored:1"},
        )
        == "http://desk.local:8787"
    )
    assert (
        service_base_url(manifest, environ={"ACME_DESK_URL": "http://env.local:4321/"})
        == "http://env.local:4321"
    )
    assert service_base_url(manifest, environ={}) == "http://127.0.0.1:9999"
