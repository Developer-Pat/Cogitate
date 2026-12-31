"""The shipped agent — Chester, the connection tester (Cogitate ships Chester only).

The release needs an install to carry its agent, and a fresh clone carries none: `agents/`
is per-install workspaces (gitignored), and the folders on a developer's machine are
`_derived` snapshots of DB rows. So the source is a tracked PACKAGE and this is the seed
that reads it.

What is asserted here is the split the seed exists to keep:

* a package with nothing to deploy it onto is DEFERRED and says why — never an invented
  service, and never a half-created agent;
* a package that can be deployed is created ONCE, with the install's own chat answer, its
  workspace, its skills, its kits and its face;
* a person who deletes a shipped agent keeps him deleted.

Everything is written inside the test installation (the conftest re-roots it).
"""

import json
from pathlib import Path
from typing import Iterator

import pytest
from sqlalchemy import select

from app.core.config import Paths, get_settings
from app.domain.agent_kits.model import AgentKit
from app.domain.collections.models import Collection, CollectionItem
from app.domain.agents.shipped import (
    CREATED,
    DEFERRED,
    INVALID,
    PRESENT,
    repoint_seeded_agents,
    seed_shipped_agents,
)
from app.domain.tools.models import Tool
from app.infrastructure.database.models import Agent, Provider, SystemFlag


def _png_bytes() -> bytes:
    """The smallest valid PNG (1x1, 8-bit grayscale)."""
    import base64

    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8AAAwAB/wD/1wAAAABJRU5ErkJggg=="
    )


def _clear(folder: Path) -> None:
    if folder.is_dir():
        import shutil

        for child in sorted(folder.iterdir()):
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()


@pytest.fixture
def seed_dir() -> Iterator[Path]:
    """The installation's package dir, empty before and after."""
    root = Paths.from_settings(get_settings()).agent_seed_dir
    _clear(root)
    root.mkdir(parents=True, exist_ok=True)
    yield root
    _clear(root)



def write_package(
    root: Path,
    key: str,
    *,
    name: str | None = None,
    persona: str = "You are a test reporter for the desk.",
    skills: list[str] | None = None,
    kits: list[dict] | None = None,
    face: str | None = None,
) -> Path:
    folder = root / key
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "persona.md").write_text(persona, encoding="utf-8")
    (folder / "package.json").write_text(
        json.dumps(
            {
                "format_version": "1.0",
                "requires": {"host": "1.0"},
                "key": key,
                "name": name or key.title(),
                "description": f"{key} on the desk",
                "persona": "persona.md",
                "skills": skills if skills is not None else ["basic-search"],
                "kits": kits or [],
                "tags": ["news"],
                "parameters": {"temperature": 0.4},
                "llm_spec": {"max_output": 4096},
                "execution_mode": "llm",
                "face": face,
            }
        ),
        encoding="utf-8",
    )
    return folder


async def _default_row(session, name: str = "scratch-chat", model: str = "scratch-model") -> None:
    session.add(
        Provider(
            name=name,
            provider_type="ollama",
            is_active=True,
            is_default=True,
            priority=1,
            config={"default_model": model},
        )
    )
    await session.flush()


async def _clear_providers(session) -> None:
    for row in (await session.execute(select(Provider))).scalars().all():
        await session.delete(row)
    await session.flush()


async def test_a_reader_rejects_a_package_whose_key_does_not_match_its_folder(seed_dir):
    """Two names for one agent drift — the folder IS the workspace key."""
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "wrong-key")
    manifest = json.loads((folder / "package.json").read_text())
    manifest["key"] = "somebody-else"
    (folder / "package.json").write_text(json.dumps(manifest))

    with pytest.raises(ValueError, match="does not match its folder"):
        read_package(folder)


async def test_a_package_with_no_chat_service_defers_and_says_why(seed_dir, test_session):
    """Nothing answers chat yet: no row, no marker, and the next call tries again."""
    await _clear_providers(test_session)
    write_package(seed_dir, "deferred-reporter", name="Deferred")

    outcomes = await seed_shipped_agents(test_session)

    assert [o.status for o in outcomes] == [DEFERRED]
    assert outcomes[0].detail, "a deferral with no reason is a silent failure"
    assert (await test_session.execute(select(Agent))).scalars().all() == []
    assert await test_session.get(SystemFlag, "shipped-agent:deferred-reporter") is None
    assert (await test_session.execute(select(AgentKit))).scalars().all() == []


async def test_a_package_is_seeded_once_with_the_installs_chat_answer(seed_dir, test_session):
    """The row, the folder, the skills, the kits and the face — from the install's answer."""
    await _clear_providers(test_session)
    await _default_row(test_session, model="scratch-model:7b")

    # a tool the kit names, and a curated face to copy — a PROBE of its own: the
    # catalog reloaded between tests already carries `datetime`, so the tool this
    # package resolves by name must be one nothing else claims.
    test_session.add(
        Tool(
            name="Probe Clock",
            slug="probe-clock",
            description="the clock",
            provider="System",
            type="builtin",
        )
    )
    await test_session.flush()
    pool = Paths.from_settings(get_settings()).agent_images_dir
    pool.mkdir(parents=True, exist_ok=True)
    (pool / "face-test.png").write_bytes(_png_bytes())

    write_package(
        seed_dir,
        "test-reporter",
        name="Test Reporter",
        persona="You are Test Reporter, a scout.",
        skills=["basic-search"],
        kits=[{"name": "Probe Workspace", "description": "the desk", "tools": ["Probe Clock", "No Such Tool"]}],
        face="face-test.png",
    )

    outcomes = await seed_shipped_agents(test_session)

    assert [o.status for o in outcomes] == [CREATED], outcomes[0].detail
    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert (agent.name, agent.workspace_key) == ("Test Reporter", "test-reporter")
    assert (agent.provider, agent.model) == ("scratch-chat", "scratch-model:7b")
    assert agent.system_prompt == "You are Test Reporter, a scout."
    assert agent.skills == ["basic-search"]
    assert agent.profile_image_url == "/static/face-test.png"
    assert (Path(get_settings().profile_images_dir) / "face-test.png").is_file(), (
        "the face must be in the store /static serves, not only in the curated pool"
    )

    # the workspace manifests the row: folder, derived manifest, empty state, persona, skill
    workspace = Paths.from_settings(get_settings()).agents_dir / "test-reporter"
    assert (workspace / "agent.json").is_file()
    assert json.loads((workspace / "agent.json").read_text())["db_id"] == agent.id
    assert (workspace / "persona.md").read_text() == "You are Test Reporter, a scout."
    assert json.loads((workspace / "state.json").read_text()) == {"facts": {}, "sources": []}
    assert (workspace / "skills" / "basic-search.skill.md").is_file()

    # the kit: created by name, the tool it could resolve is in it, the ghost is not
    kit = (await test_session.execute(select(AgentKit))).scalars().one()
    assert kit.agent_id == agent.id
    assert await test_session.get(SystemFlag, "shipped-agent:test-reporter") is not None

    # idempotent: the second run reports it present and creates nothing
    outcomes = await seed_shipped_agents(test_session)
    assert [o.status for o in outcomes] == [PRESENT]
    assert len((await test_session.execute(select(Agent))).scalars().all()) == 1


async def test_an_agent_that_already_carries_the_name_is_adopted_not_duplicated(
    seed_dir, test_session
):
    """A hand-made Bob (or a renamed key) must not gain a second Bob on the next boot."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    test_session.add(
        Agent(
            name="Handmade",
            description="made by hand",
            provider="scratch-chat",
            model="scratch-model",
            workspace_key="a-different-key",
            is_active=True,
        )
    )
    await test_session.flush()
    write_package(seed_dir, "handmade", name="Handmade")

    outcomes = await seed_shipped_agents(test_session)

    assert [o.status for o in outcomes] == [PRESENT]
    assert len((await test_session.execute(select(Agent))).scalars().all()) == 1
    assert await test_session.get(SystemFlag, "shipped-agent:handmade") is not None


async def test_a_deleted_shipped_agent_stays_deleted(seed_dir, test_session):
    """The marker is the difference between a seed and a resurrection loop."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    write_package(seed_dir, "gone-reporter", name="Gone")
    assert [o.status for o in await seed_shipped_agents(test_session)] == [CREATED]

    agent = (await test_session.execute(select(Agent))).scalars().one()
    await test_session.delete(agent)
    await test_session.flush()
    await test_session.commit()

    outcomes = await seed_shipped_agents(test_session)

    assert [o.status for o in outcomes] == [PRESENT]
    assert (await test_session.execute(select(Agent))).scalars().all() == []


async def test_a_broken_package_is_reported_and_costs_the_other_nothing(seed_dir, test_session):
    """One bad folder in the tree must not take the desk down with it."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    good = write_package(seed_dir, "good-reporter", name="Good")
    broken = seed_dir / "broken-reporter"
    broken.mkdir(parents=True, exist_ok=True)
    (broken / "package.json").write_text(json.dumps({"format_version": "1.0", "key": "broken-reporter"}))

    outcomes = await seed_shipped_agents(test_session)
    by_key = {o.key: o.status for o in outcomes}

    assert by_key == {"broken-reporter": INVALID, "good-reporter": CREATED}
    assert good.is_dir()
    names = [a.name for a in (await test_session.execute(select(Agent))).scalars().all()]
    assert names == ["Good"]


async def test_a_kit_member_joins_to_the_tool_row_it_names(seed_dir, test_session):
    """THE JOIN, not a name match — the query the chat path uses to build `llm_tools`.

    Measured on a fresh install (2026-11-19): the seed wrote the tool id through a
    UUID-typed attribute (dashed) into a plain String column that stores 32 hex characters,
    so the join returned NULL for all 12 members of the reporters' three kits,
    `tools_offered` was 0, and the model invented a textual `<tool_call>` block.
    """
    await _clear_providers(test_session)
    await _default_row(test_session, model="scratch-model:7b")
    test_session.add(
        Tool(name="Probe Clock", slug="probe-clock", description="the clock", provider="System", type="builtin")
    )
    await test_session.flush()

    write_package(
        seed_dir,
        "join-check",
        name="Join Check",
        kits=[{"name": "Probe Workspace", "description": "the desk", "tools": ["Probe Clock"]}],
    )
    await seed_shipped_agents(test_session)

    kit = (
        await test_session.execute(
            select(Collection).where(
                Collection.name == "Probe Workspace", Collection.entity_type == "tool"
            )
        )
    ).scalars().one()
    joined = (
        await test_session.execute(
            select(CollectionItem)
            .join(Tool, Tool.id == CollectionItem.entity_id)
            .where(CollectionItem.entity_type == "tool")
            .where(CollectionItem.collection_id == kit.id)
        )
    ).scalars().all()
    assert len(joined) == 1, (
        "the kit member must join to its tool row — an id in a form the tools table does not "
        "store resolves to nothing, and the agent is offered zero tools"
    )
    assert joined[0].entity_name == "Probe Clock"

    # THE GRANT — the half that actually broke the chat path: the surface is built from
    # `tool_collection_permissions`, so a kit that only LISTS its members grants nothing and
    # `_toolkit_slugs_for_agent` returns an EMPTY set ("owns kits ⇒ no GRAS default").
    from app.domain.tools.execution_service import ToolExecutionService
    from app.domain.tools.tool_permission_models import ToolCollectionPermission

    grants = (
        await test_session.execute(
            select(ToolCollectionPermission).where(
                ToolCollectionPermission.collection_id == kit.id
            )
        )
    ).scalars().all()
    assert len(grants) == 1, "membership without a grant is a kit that grants nothing"
    assert grants[0].tool_id == joined[0].entity_id

    agent = (await test_session.execute(select(Agent))).scalars().one()
    slugs = await ToolExecutionService(test_session)._toolkit_slugs_for_agent(str(agent.id))
    assert slugs == {"probe-clock"}, (
        "the agent's surface must resolve to the kit's granted tools — an empty set means "
        "tools_offered=0 and the model invents a textual <tool_call>"
    )


async def test_a_package_that_owns_an_empty_kit_offers_no_tools(seed_dir, test_session):
    """Chester's shape: the connection tester owns NOTHING and must be offered nothing.

    The seed has to carry a tool-less package, and the difference between "tool-less" and
    "default tools" is the kit: an agent owning NO kit returns None from the resolver and the
    caller keeps the DEFAULT (GRAS) surface, while an agent owning an EMPTY kit resolves to the
    empty set — zero tools, which is the point of a connectivity tester (its prompt carries no
    tool schemas, so a weak model has nothing to echo back).
    """
    from app.domain.tools.execution_service import ToolExecutionService

    await _clear_providers(test_session)
    await _default_row(test_session)
    write_package(
        seed_dir,
        "tester",
        name="Tester",
        skills=[],
        kits=[{"name": "Probe Shallow Kit", "tools": []}],
    )

    outcomes = await seed_shipped_agents(test_session)

    assert [o.status for o in outcomes] == [CREATED]
    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert (await test_session.execute(select(AgentKit))).scalars().all(), (
        "the tool-less package must still OWN its (empty) kit — no kit at all means the "
        "default surface, which is the opposite of tool-less"
    )
    slugs = await ToolExecutionService(test_session)._toolkit_slugs_for_agent(str(agent.id))
    assert slugs == set(), "an owned empty kit is the zero-tool surface (the shallow-bot rule)"


async def test_a_deferral_is_recorded_with_its_reason(seed_dir, test_session):
    """The reason used to reach the log and stop there — a surface could not read it.

    The record is the SHARED sentence (`capabilities.unresolved_statement`), the same one
    `NoProviderConfiguredError` states, so an empty roster and a refused turn cannot disagree.
    """
    from app.domain.agents.shipped import read_seed_outcomes

    await _clear_providers(test_session)
    write_package(seed_dir, "deferred-reporter", name="Deferred")

    await seed_shipped_agents(test_session)

    records = {r.key: r for r in await read_seed_outcomes(test_session)}
    record = records["deferred-reporter"]
    assert record.status == DEFERRED
    assert record.name == "Deferred"
    assert record.detail.startswith("No service is configured for the 'chat' capability")
    assert record.recorded_at, "an outcome with no timestamp cannot be told from a fresh one"
    # the marker is still absent: a deferral is not a seed, and the next run must try again
    assert await test_session.get(SystemFlag, "shipped-agent:deferred-reporter") is None


async def test_the_record_follows_the_install_and_rewrites_only_on_a_change(seed_dir, test_session):
    """One row per package: it follows a model arriving, and a second identical run writes nothing."""
    from app.domain.agents.shipped import read_seed_outcomes

    await _clear_providers(test_session)
    write_package(seed_dir, "later-reporter", name="Later")
    await seed_shipped_agents(test_session)
    first = {r.key: r for r in await read_seed_outcomes(test_session)}["later-reporter"]
    assert first.status == DEFERRED

    # the same answer again must not touch the row (a boot on a settled install is not a write)
    await seed_shipped_agents(test_session)
    again = {r.key: r for r in await read_seed_outcomes(test_session)}["later-reporter"]
    assert (again.status, again.recorded_at) == (first.status, first.recorded_at)

    # a chat service arrives → the next run records what it actually did
    await _default_row(test_session)
    await seed_shipped_agents(test_session)
    records = {r.key: r for r in await read_seed_outcomes(test_session)}
    final = records["later-reporter"]
    assert final.status in {CREATED, PRESENT}
    assert final.status != first.status
    rows = (
        await test_session.execute(
            select(SystemFlag).where(SystemFlag.key == "shipped-agent-outcome:later-reporter")
        )
    ).scalars().all()
    assert len(rows) == 1, "one row per package, not one per run"


def _rewrite_requires(folder: Path, requires) -> None:
    manifest = json.loads((folder / "package.json").read_text())
    if requires is None:
        manifest.pop("requires", None)
    else:
        manifest["requires"] = requires
    (folder / "package.json").write_text(json.dumps(manifest))


def test_a_package_without_a_requires_block_is_refused(seed_dir):
    """`requires` is part of the format: the host contract must be stated, never assumed."""
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "no-requires")
    _rewrite_requires(folder, None)

    with pytest.raises(ValueError, match="requires"):
        read_package(folder)


def test_a_package_requiring_an_unsupported_host_format_is_refused(seed_dir):
    """`host` is the package format contract — a host that cannot read it refuses up front."""
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "future-format")
    _rewrite_requires(folder, {"host": "2.0"})

    with pytest.raises(ValueError, match="not a format this host supports"):
        read_package(folder)


def test_requires_reads_the_desk_minimum_and_the_kit_names(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "desk-reporter")
    _rewrite_requires(
        folder,
        {"host": "1.0", "desk": ">=0.5.0", "kits": ["News Desk", "Workspace"]},
    )

    package = read_package(folder)
    assert package.requires.host == "1.0"
    assert package.requires.desk == ">=0.5.0"
    assert package.requires.kits == ("News Desk", "Workspace")


def test_a_desk_requirement_that_is_not_a_minimum_is_refused(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "bad-desk-req")
    _rewrite_requires(folder, {"host": "1.0", "desk": "~0.5.0"})

    with pytest.raises(ValueError, match="requires.desk"):
        read_package(folder)


def test_requires_kits_must_be_a_list_of_names(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "bad-kits-req")
    _rewrite_requires(folder, {"host": "1.0", "kits": "News Desk"})

    with pytest.raises(ValueError, match="requires.kits"):
        read_package(folder)


def _as_format(folder: Path, version: str, requires: dict, *, with_id: bool = True) -> None:
    """Rewrite a test package to another format version (1.1/1.2 need a registration id)."""
    manifest = json.loads((folder / "package.json").read_text())
    manifest["format_version"] = version
    manifest["requires"] = requires
    if with_id:
        manifest.setdefault("id", "test-registration-01")
    else:
        manifest.pop("id", None)
    (folder / "package.json").write_text(json.dumps(manifest))


def test_a_format_1_2_package_reads_its_model_requirement(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need")
    _as_format(
        folder,
        "1.2",
        {"host": "1.2", "model": {"tools": True, "context": 32000, "thinking": "none"}},
    )

    package = read_package(folder)
    assert package.requires.host == "1.2"
    assert package.requires.model is not None
    assert package.requires.model.tools is True
    assert package.requires.model.context == 32000
    assert package.requires.model.thinking == "none"


def test_a_format_1_2_package_without_a_model_requirement_is_refused(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "no-model-need")
    _as_format(folder, "1.2", {"host": "1.2"})

    with pytest.raises(ValueError, match="needs a model requirement"):
        read_package(folder)


def test_a_model_requirement_in_an_older_format_is_refused(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-1-1")
    _as_format(folder, "1.1", {"host": "1.1", "model": {"tools": True}})

    with pytest.raises(ValueError, match="needs format_version 1.2"):
        read_package(folder)


def test_a_model_requirement_refuses_an_unknown_field_by_name(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-unknown")
    _as_format(folder, "1.2", {"host": "1.2", "model": {"tools": True, "flavour": "reasoning"}})

    with pytest.raises(ValueError, match="flavour"):
        read_package(folder)


def test_a_model_requirement_needs_tools_as_a_boolean(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-tools")
    _as_format(folder, "1.2", {"host": "1.2", "model": {"tools": "yes"}})

    with pytest.raises(ValueError, match="requires.model.tools"):
        read_package(folder)


def test_a_model_requirement_without_tools_is_refused(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-no-tools")
    _as_format(folder, "1.2", {"host": "1.2", "model": {"context": 8000}})

    with pytest.raises(ValueError, match="requires.model.tools is required"):
        read_package(folder)


def test_a_model_requirement_takes_a_thinking_ceiling_only_from_the_levels(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-thinking")
    _as_format(folder, "1.2", {"host": "1.2", "model": {"tools": True, "thinking": "sometimes"}})

    with pytest.raises(ValueError, match="not a thinking level"):
        read_package(folder)


def test_a_model_requirement_context_is_a_positive_token_count(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-context")
    _as_format(folder, "1.2", {"host": "1.2", "model": {"tools": True, "context": 0}})

    with pytest.raises(ValueError, match="positive token count"):
        read_package(folder)


def test_a_format_1_2_package_still_needs_a_registration_id(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "model-need-no-id")
    _as_format(folder, "1.2", {"host": "1.2", "model": {"tools": False}}, with_id=False)

    with pytest.raises(ValueError, match="needs an id"):
        read_package(folder)


def test_a_version_meets_a_minimum_requirement():
    from app.domain.agents.package_format import version_satisfies

    assert version_satisfies("0.5.0", ">=0.5.0")
    assert version_satisfies("0.5.0", "0.5.0"), "a bare version is a minimum"
    assert version_satisfies("0.6.1", ">=0.5.0")
    assert not version_satisfies("0.4.9", ">=0.5.0")
    assert not version_satisfies("0.5.0", ">=0.5.1")
    with pytest.raises(ValueError, match="minimum version requirement"):
        version_satisfies("0.5.0", "~0.5.0")


def test_a_character_repo_folder_names_the_package_without_matching_the_repo_name(tmp_path):
    """A cloned `cogitate-newshound-<key>` repo is a package, but its folder is not the key."""
    from app.domain.agents.shipped import read_package

    folder = tmp_path / "cogitate-newshound-probe"
    folder.mkdir()
    (folder / "persona.md").write_text("You are Probe.", encoding="utf-8")
    (folder / "face.png").write_bytes(_png_bytes())
    (folder / "package.json").write_text(
        json.dumps(
            {
                "format_version": "1.0",
                "requires": {"host": "1.0", "desk": ">=0.5.0", "kits": ["News Desk"]},
                "key": "probe",
                "name": "Probe",
                "description": "a repo character",
                "persona": "persona.md",
                "skills": [],
                "kits": [],
                "tags": ["news"],
                "parameters": {},
                "llm_spec": {},
                "execution_mode": "llm",
                "face": "face.png",
            }
        ),
        encoding="utf-8",
    )

    package = read_package(folder, check_folder_name=False)
    assert package.key == "probe"
    assert package.face == "face.png"
    assert package.requires.desk == ">=0.5.0"

    with pytest.raises(ValueError, match="does not match its folder"):
        read_package(folder)


def test_a_package_whose_face_is_a_path_is_refused(seed_dir):
    from app.domain.agents.shipped import read_package

    folder = write_package(seed_dir, "escaping-face", face="../nowhere.png")

    with pytest.raises(ValueError, match="must be a plain file name"):
        read_package(folder)


def test_every_package_the_repo_ships_is_readable():
    """The tracked packages themselves — a malformed one must fail HERE, not on a new user's box.

    The tests above build packages in the test installation, so nothing else reads the folders
    this repository actually carries. A persona with a typo in its JSON, a key that disagrees with
    its folder name, or a package whose face is not in the curated pool would otherwise be found
    by the first person who installs.
    """
    from app.domain.agents.shipped import read_package

    source = Path(__file__).resolve().parents[3]  # path-ok: reads the SOURCE tree's tracked packages; data paths follow the installation root
    root = source / "backend" / "templates" / "agents"
    folders = sorted(p for p in root.iterdir() if p.is_dir())

    assert folders, "the repository ships no agent packages"
    packages = {f.name: read_package(f) for f in folders}
    assert set(packages) == {"chester"}, "Cogitate ships Chester only (D-P1 — Bob and Lois are repos)"
    for key, package in packages.items():
        assert package.key == key
        if package.face:
            assert (source / "assets" / "agent-images" / package.face).is_file(), (
                f"{key} names face {package.face!r}, which the curated pool does not carry"
            )


async def test_a_re_picked_model_moves_the_seeded_agent_that_followed_it(seed_dir, test_session):
    """Re-pick: a seeded agent still on the previous install model follows the new one.

    Measured 2026-12-31 (container walk): the Local LLM tab re-adopt rewrote every capability
    chain and the page read "This install is ready.", while the seeded agent stayed pinned to the
    OLD model and the next turn failed naming it.
    """
    await _clear_providers(test_session)
    await _default_row(test_session, name="llama-a", model="model-a")
    write_package(seed_dir, "follower", name="Follower")
    outcomes = await seed_shipped_agents(test_session)
    assert [o.status for o in outcomes] == [CREATED]

    moved = await repoint_seeded_agents(
        test_session, ("llama-a", "model-a"), ("llama-b", "model-b")
    )
    await test_session.commit()

    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert (agent.provider, agent.model) == ("llama-b", "model-b")
    assert any("followed the install's model" in line for line in moved)


async def test_a_seeded_agent_on_its_own_model_is_left_alone(seed_dir, test_session):
    await _clear_providers(test_session)
    await _default_row(test_session, name="llama-a", model="model-a")
    write_package(seed_dir, "solo", name="Solo")
    await seed_shipped_agents(test_session)
    agent = (await test_session.execute(select(Agent))).scalars().one()
    agent.provider, agent.model = "mine", "my-model"
    await test_session.commit()

    moved = await repoint_seeded_agents(
        test_session, ("llama-a", "model-a"), ("llama-b", "model-b")
    )
    await test_session.commit()

    await test_session.refresh(agent)
    assert (agent.provider, agent.model) == ("mine", "my-model")
    assert any("left on mine/my-model" in line for line in moved)


async def test_repointing_with_no_previous_model_does_nothing(seed_dir, test_session):
    await _clear_providers(test_session)
    await _default_row(test_session, name="llama-a", model="model-a")
    write_package(seed_dir, "first", name="First")
    await seed_shipped_agents(test_session)

    assert await repoint_seeded_agents(test_session, None, ("llama-b", "model-b")) == []
    assert await repoint_seeded_agents(
        test_session, ("llama-a", "model-a"), ("llama-a", "model-a")
    ) == []

    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert (agent.provider, agent.model) == ("llama-a", "model-a")


async def test_adopting_another_model_moves_the_seeded_agent_through_the_press(
    seed_dir, test_session
):
    """The Local LLM tab's own write path: previous chat answer captured, the agent follows."""
    from app.domain.providers.adoption import adopt_model

    await _clear_providers(test_session)
    await _default_row(test_session, name="llama-a", model="model-a")
    write_package(seed_dir, "presser", name="Presser")
    await seed_shipped_agents(test_session)

    log = await adopt_model(
        test_session,
        provider_type="llama",
        model="model-b",
        provider_name="llama-b",
        base_url="http://127.0.0.1:19999/v1",
    )

    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert (agent.provider, agent.model) == ("llama-b", "model-b")
    assert any("followed the install's model" in line for line in log)
