"""The agent package installer — install / uninstall / upgrade (P4).

What is asserted is the transaction the design and the four rulings promise:

* install derives the application's address from the host's own wiring (`requires.kits` →
  the kit's declarative tool endpoints), claims the staff card, writes the workspace, the
  package-owned files and `package.lock.json`;
* an existing row is ADOPTED by key and keeps its `workspace_key`;
* a refusal names the reason and leaves nothing behind;
* uninstall archives the workspace keyed by `staff_id` (never the trash), notifies departure,
  removes the row and leaves an `uninstalled:<key>` marker; a reinstall reattaches the
  archive and re-claims the same staff record;
* upgrade replaces only the files the lockfile lists as package-owned.

The desk is a fake (an httpx MockTransport handler standing in for the application); the
database and the workspaces are the test installation.
"""

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.core.config import Paths, get_settings
from app.domain.agents import package_install as installer
from app.domain.agents.package_install import (
    ABSENT,
    CREATED,
    PRESENT,
    REJECTED,
    UNINSTALLED,
    UPGRADED,
    install_package,
    uninstall_package,
    upgrade_package,
)
from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.models import Tool
from app.infrastructure.database.models import Agent, Provider, SystemFlag


def _paths() -> Paths:
    return Paths.from_settings(get_settings())


def _png_bytes() -> bytes:
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8AAAwAB/wD/1wAAAABJRU5ErkJggg=="
    )


class FakeDesk:
    """An in-memory application: its manifest, the staff roster, the depart call."""

    def __init__(self, version: str = "0.5.0", staff_id: int = 41) -> None:
        self.version = version
        self.staff_id = staff_id
        self.claims: list[dict[str, Any]] = []
        self.departs: list[int] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/manifest":
            return httpx.Response(
                200,
                json={
                    "application": {
                        "key": "test-desk",
                        "name": "Test Desk",
                        "version": self.version,
                    }
                },
            )
        if path == "/api/staff" and request.method == "POST":
            payload = json.loads(request.content)
            self.claims.append(payload)
            return httpx.Response(
                200,
                json={
                    "staff_id": self.staff_id,
                    "handle": payload["handle"],
                    "name": payload["name"],
                    "status": "active",
                },
            )
        if path.startswith("/api/staff/") and path.endswith("/depart"):
            sid = int(path.split("/")[3])
            self.departs.append(sid)
            return httpx.Response(200, json={"staff_id": sid, "status": "departed"})
        return httpx.Response(404, json={"detail": "not found"})

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self.handler))


@pytest.fixture
def desk(monkeypatch) -> FakeDesk:
    fake = FakeDesk()
    monkeypatch.setattr(installer, "make_desk_client", fake.client)
    return fake


@pytest.fixture(autouse=True)
def _clean_package_dirs():
    """Each test starts with empty agent workspaces and archives (the DB is cleaned by the
    suite's own autouse fixture; the folders are not)."""
    import shutil

    for root in (_paths().agents_dir, _paths().agent_archive_dir):
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
    yield


async def _clear_providers(session) -> None:
    for row in (await session.execute(select(Provider))).scalars().all():
        await session.delete(row)
    await session.flush()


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


async def _seed_wiring(
    session,
    *,
    kit: str = "Test Desk Kit",
    endpoint: str = "http://desk.test/api/filings",
) -> Collection:
    """The host's own wiring: a kit whose declarative tool points at the application."""
    tool = Tool(
        name="Probe Filing",
        slug="probe-filing",
        description="file a headline",
        provider="System",
        type="http",
        endpoint=endpoint,
    )
    session.add(tool)
    await session.flush()
    collection = Collection(
        id="kit-test-desk",
        user_key="default",
        name=kit,
        description="the desk",
        entity_type="tool",
    )
    session.add(collection)
    await session.flush()
    session.add(
        CollectionItem(
            id="item-test-desk",
            collection_id=collection.id,
            entity_id=str(tool.id).replace("-", ""),
            entity_type="tool",
            entity_name=tool.name,
        )
    )
    await session.flush()
    return collection


def write_package(
    folder: Path,
    *,
    key: str = "probe-reporter",
    name: str = "Probe Reporter",
    description: str = "A probe reporter for the test desk.",
    persona: str = "You are Probe Reporter, a scout.",
    skills: list[str] | None = None,
    kits: list[dict[str, Any]] | None = None,
    requires: dict[str, Any] | None = None,
    macros: dict[str, dict[str, Any]] | None = None,
    pinned_skills: dict[str, str] | None = None,
    face: str | None = None,
) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "persona.md").write_text(persona, encoding="utf-8")
    manifest: dict[str, Any] = {
        "format_version": "1.0",
        "requires": requires
        if requires is not None
        else {"host": "1.0", "desk": ">=0.5.0", "kits": ["Test Desk Kit"]},
        "key": key,
        "name": name,
        "description": description,
        "persona": "persona.md",
        "skills": skills if skills is not None else ["basic-search"],
        "kits": kits
        if kits is not None
        else [
            {
                "name": "Probe Workspace Kit",
                "description": "the probe kit",
                "tools": ["Probe Clock"],
            }
        ],
        "tags": ["probe"],
        "parameters": {"temperature": 0.4},
        "llm_spec": {"max_output": 4096},
        "execution_mode": "llm",
        "face": face,
    }
    (folder / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    if macros:
        (folder / "macros").mkdir(exist_ok=True)
        for name_, payload in macros.items():
            (folder / "macros" / f"{name_}.json").write_text(json.dumps(payload), encoding="utf-8")
    if pinned_skills:
        (folder / "skills").mkdir(exist_ok=True)
        for filename, text in pinned_skills.items():
            (folder / "skills" / filename).write_text(text, encoding="utf-8")
    if face:
        (folder / face).write_bytes(_png_bytes())
    return folder


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _workspace(key: str) -> Path:
    return _paths().agents_dir / key


async def test_install_creates_the_agent_with_workspace_lockfile_and_staff_card(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _default_row(test_session, model="scratch-model:7b")
    await _seed_wiring(test_session)

    package = write_package(
        tmp_path / "probe-reporter",
        macros={"local-watch": {"topic": "Local Watch", "f1_macro": "Check local news."}},
        pinned_skills={"probe-pinned.skill.md": "pinned override"},
        face="face.png",
    )

    outcome = await install_package(test_session, str(package))

    assert outcome.status == CREATED, outcome.detail
    assert (outcome.key, outcome.workspace_key, outcome.staff_id) == (
        "probe-reporter",
        "probe-reporter",
        41,
    )

    # the claim: derived address from the kit's tool endpoint, a real payload
    assert desk.claims == [
        {
            "handle": "probe-reporter",
            "name": "Probe Reporter",
            "bio": "A probe reporter for the test desk.",
            "face": "face.png",
            "kind": "agent",
            "source": str(package),
        }
    ]

    # the row: the install's own chat answer, the package's character
    agent = (
        await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter"))
    ).scalars().one()
    assert agent.id == outcome.agent_id
    assert (agent.name, agent.workspace_key) == ("Probe Reporter", "probe-reporter")
    assert (agent.provider, agent.model) == ("scratch-chat", "scratch-model:7b")
    assert agent.system_prompt == "You are Probe Reporter, a scout."
    assert agent.skills == ["basic-search"]
    assert agent.profile_image_url == "/static/probe-reporter-face.png"
    assert (Path(get_settings().profile_images_dir) / "probe-reporter-face.png").is_file()

    # the workspace: scaffold + package-owned files + the press pass + the lockfile
    workspace = _workspace("probe-reporter")
    assert (workspace / "agent.json").is_file()
    assert _read(workspace / "state.json") == {"facts": {}, "sources": []}
    assert (workspace / "persona.md").read_text(encoding="utf-8") == agent.system_prompt
    assert _read(workspace / "macros" / "local-watch.json")["topic"] == "Local Watch"
    assert (workspace / "skills" / "probe-pinned.skill.md").read_text(encoding="utf-8") == (
        "pinned override"
    )
    assert (workspace / "skills" / "basic-search.skill.md").is_file()

    staff = _read(workspace / "staff.json")
    assert (staff["staff_id"], staff["handle"], staff["base_url"]) == (
        41,
        "probe-reporter",
        "http://desk.test",
    )

    lock = _read(workspace / "package.lock.json")
    assert lock["source"] == str(package)
    assert lock["workspace_key"] == "probe-reporter"
    assert lock["sha256"] == outcome.sha256
    assert set(lock["owned_files"]) >= {
        "persona.md",
        "macros/local-watch.json",
        "skills/probe-pinned.skill.md",
    }
    assert "state.json" not in lock["owned_files"]

    # kits: the package's own kit AND the required kit are attached
    from app.domain.agent_kits.service import AgentKitService

    names = sorted(k.name for k in await AgentKitService(test_session).kits_for_agent(agent.id))
    assert names == ["Probe Workspace Kit", "Test Desk Kit"]

    # idempotent: the second call reports PRESENT and claims nothing again
    again = await install_package(test_session, str(package))
    assert again.status == PRESENT
    assert again.agent_id == agent.id
    assert len(desk.claims) == 1
    assert len(
        (await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter")))
        .scalars()
        .all()
    ) == 1


async def test_install_refuses_a_missing_required_kit_and_writes_nothing(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _default_row(test_session)
    package = write_package(
        tmp_path / "missing-kit-reporter", key="missing-kit-reporter", name="Missing Kit Reporter"
    )  # requires "Test Desk Kit" — not seeded

    outcome = await install_package(test_session, str(package))

    assert outcome.status == REJECTED
    assert "Test Desk Kit" in outcome.detail and "provision_app" in outcome.detail
    assert (await test_session.execute(select(Agent))).scalars().all() == []
    assert desk.claims == []
    assert not _workspace("missing-kit-reporter").exists()


async def test_install_refuses_a_desk_that_is_too_old(tmp_path, test_session, desk):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    desk.version = "0.4.0"
    package = write_package(tmp_path / "probe-reporter")

    outcome = await install_package(test_session, str(package))

    assert outcome.status == REJECTED
    assert "requires desk >=0.5.0" in outcome.detail and "0.4.0" in outcome.detail
    assert (
        await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter"))
    ).scalars().all() == []
    assert desk.claims == []


async def test_install_without_a_chat_service_is_refused(tmp_path, test_session, desk):
    await _clear_providers(test_session)
    await _seed_wiring(test_session)
    package = write_package(tmp_path / "probe-reporter")

    outcome = await install_package(test_session, str(package))

    assert outcome.status == REJECTED
    assert "no chat service" in outcome.detail
    assert (
        await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter"))
    ).scalars().all() == []
    assert desk.claims == []


async def test_install_adopts_an_existing_row_and_keeps_its_workspace_key(
    tmp_path, test_session, desk
):
    """The ruled adoption: Bob adopts as-is; a row named Lois keeps `reporter-probe`."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)

    legacy = _workspace("reporter-probe")
    legacy.mkdir(parents=True, exist_ok=True)
    (legacy / "state.json").write_text(
        json.dumps({"facts": {"beat": "city hall"}, "sources": []}), encoding="utf-8"
    )
    test_session.add(
        Agent(
            name="Probe Reporter",
            description="made by hand",
            system_prompt="hand-written prompt",
            skills=["hand-skill"],
            provider="hand-provider",
            model="hand-model",
            workspace_key="reporter-probe",
            is_active=True,
        )
    )
    await test_session.flush()

    package = write_package(tmp_path / "probe-reporter")
    outcome = await install_package(test_session, str(package))

    assert outcome.status == PRESENT and outcome.adopted is True, outcome.detail
    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert agent.workspace_key == "reporter-probe"
    # adoption is as-is: the row's own configuration is kept (never rewritten)
    assert (agent.description, agent.system_prompt, agent.skills) == (
        "made by hand",
        "hand-written prompt",
        ["hand-skill"],
    )
    assert (agent.provider, agent.model) == ("hand-provider", "hand-model")
    # the runtime state in the existing folder is untouched
    assert _read(legacy / "state.json") == {"facts": {"beat": "city hall"}, "sources": []}
    lock = _read(legacy / "package.lock.json")
    assert lock["workspace_key"] == "reporter-probe"
    assert _read(legacy / "staff.json")["staff_id"] == 41

    # upgrade finds the row by the package key too (the key → row via name, case-folded)
    assert (await installer._find_agent(test_session, "probe-reporter", "probe-reporter")) is not None


async def test_uninstall_archives_by_staff_id_departs_and_writes_the_marker(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(tmp_path / "probe-reporter")
    assert (await install_package(test_session, str(package))).status == CREATED

    workspace = _workspace("probe-reporter")
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"note": "kept"}, "sources": ["a-source"]}), encoding="utf-8"
    )

    outcome = await uninstall_package(test_session, "probe-reporter")

    assert outcome.status == UNINSTALLED, outcome.detail
    assert (outcome.staff_id, outcome.departed) == (41, True)
    assert desk.departs == [41]
    assert outcome.archived_path == str(_paths().agent_archive_dir / "staff-41")
    assert not workspace.exists()

    archived = Path(outcome.archived_path)
    assert _read(archived / "state.json") == {"facts": {"note": "kept"}, "sources": ["a-source"]}
    assert (archived / "persona.md").is_file()
    assert (
        await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter"))
    ).scalars().all() == []
    assert await test_session.get(SystemFlag, "uninstalled:probe-reporter") is not None

    # a second uninstall is honest about there being nothing left
    again = await uninstall_package(test_session, "probe-reporter")
    assert again.status == ABSENT


async def test_reinstall_reattaches_the_archive_and_keeps_the_same_staff_record(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(tmp_path / "probe-reporter", persona="v1 persona")
    assert (await install_package(test_session, str(package))).status == CREATED

    workspace = _workspace("probe-reporter")
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"note": "career"}, "sources": []}), encoding="utf-8"
    )
    assert (await uninstall_package(test_session, "probe-reporter")).status == UNINSTALLED

    # the package moved on while the reporter was away
    write_package(package, persona="v2 persona")
    again = await install_package(test_session, str(package))

    assert again.status == CREATED, again.detail
    assert again.staff_id == 41
    assert len(desk.claims) == 2
    assert desk.claims[0] == desk.claims[1], "the same source + handle re-claims the same card"

    # the archive came back: runtime state survives, the package defaults are back on top
    assert _read(workspace / "state.json") == {"facts": {"note": "career"}, "sources": []}
    assert (workspace / "persona.md").read_text(encoding="utf-8") == "v2 persona"
    assert not (_paths().agent_archive_dir / "staff-41").exists()
    assert await test_session.get(SystemFlag, "uninstalled:probe-reporter") is None


async def test_upgrade_replaces_only_the_package_owned_files(tmp_path, test_session, desk):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter",
        persona="v1 persona",
        macros={"local-watch": {"topic": "Local Watch v1"}},
        pinned_skills={"probe-pinned.skill.md": "pinned v1"},
    )
    assert (await install_package(test_session, str(package))).status == CREATED

    workspace = _workspace("probe-reporter")
    grown = workspace / "skills" / "grown.skill.md"
    grown.write_text("learned on the job", encoding="utf-8")
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"beat": "courts"}, "sources": []}), encoding="utf-8"
    )
    notes = workspace / "news-reports" / "note.md"
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text("a filed note", encoding="utf-8")

    # the package changes: persona, a macro, a new macro, a new pinned skill
    write_package(
        package,
        persona="v2 persona",
        macros={"local-watch": {"topic": "Local Watch v2"}, "tech-watch": {"topic": "Tech v1"}},
        pinned_skills={
            "probe-pinned.skill.md": "pinned v2",
            "probe-extra.skill.md": "extra v1",
        },
    )
    outcome = await upgrade_package(test_session, "probe-reporter", source=str(package))

    assert outcome.status == UPGRADED, outcome.detail
    agent = (await test_session.execute(select(Agent))).scalars().one()
    assert agent.system_prompt == "v2 persona"
    assert (workspace / "persona.md").read_text(encoding="utf-8") == "v2 persona"
    assert _read(workspace / "macros" / "local-watch.json")["topic"] == "Local Watch v2"
    assert _read(workspace / "macros" / "tech-watch.json")["topic"] == "Tech v1"
    assert (workspace / "skills" / "probe-pinned.skill.md").read_text(encoding="utf-8") == (
        "pinned v2"
    )
    assert (workspace / "skills" / "probe-extra.skill.md").is_file()
    # runtime state is never in the owned list — untouched
    assert (workspace / "skills" / "grown.skill.md").read_text(encoding="utf-8") == (
        "learned on the job"
    )
    assert _read(workspace / "state.json") == {"facts": {"beat": "courts"}, "sources": []}
    assert notes.read_text(encoding="utf-8") == "a filed note"
    assert "state.json" not in outcome.files_replaced

    # the lockfile moved to the new version
    lock = _read(workspace / "package.lock.json")
    assert lock["sha256"] == outcome.sha256
    assert "upgraded_at" in lock

    # no change → PRESENT (nothing rewritten)
    same = await upgrade_package(test_session, "probe-reporter", source=str(package))
    assert same.status == PRESENT


async def test_upgrade_drops_a_file_the_new_package_no_longer_ships(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter",
        macros={"old-watch": {"topic": "Old"}},
    )
    assert (await install_package(test_session, str(package))).status == CREATED
    workspace = _workspace("probe-reporter")
    assert (workspace / "macros" / "old-watch.json").is_file()

    # the new package no longer ships old-watch (the file is gone from the source too)
    (package / "macros" / "old-watch.json").unlink()
    write_package(package, macros={"new-watch": {"topic": "New"}})
    outcome = await upgrade_package(test_session, "probe-reporter", source=str(package))

    assert outcome.status == UPGRADED, outcome.detail
    assert outcome.files_removed == ["macros/old-watch.json"]
    assert not (workspace / "macros" / "old-watch.json").exists()
    assert (workspace / "macros" / "new-watch.json").is_file()


async def test_install_from_a_git_source_records_ref_and_commit(tmp_path, test_session, desk):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)

    repo = write_package(tmp_path / "repo", key="probe-reporter", name="Probe Reporter")
    git = ["git", "-C", str(repo)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "config", "user.email", "probe@test"], check=True)
    subprocess.run([*git, "config", "user.name", "Probe"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "v1"], check=True)
    subprocess.run([*git, "tag", "v1.0.0"], check=True)
    commit = subprocess.run(
        [*git, "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()

    # a local directory: provenance comes from its git state
    outcome = await install_package(test_session, str(repo))
    assert outcome.status == CREATED, outcome.detail
    lock = _read(_workspace("probe-reporter") / "package.lock.json")
    assert lock["commit"] == commit
    assert lock["ref"] == "v1.0.0"

    # a git URL: cloned to a temp dir (uninstalled first so the URL path installs fresh)
    assert (await uninstall_package(test_session, "probe-reporter")).status == UNINSTALLED
    url = f"file://{repo}"
    outcome = await install_package(test_session, url, ref="v1.0.0")
    assert outcome.status == CREATED, outcome.detail
    lock = _read(_workspace("probe-reporter") / "package.lock.json")
    assert (lock["source"], lock["ref"], lock["commit"]) == (url, "v1.0.0", commit)


async def test_install_refuses_a_source_that_is_neither_a_directory_nor_a_url(
    test_session, desk
):
    outcome = await install_package(test_session, "/no/such/package")
    assert outcome.status == REJECTED
    assert "not a directory or a git URL" in outcome.detail

    empty = await install_package(test_session, "   ")
    assert empty.status == REJECTED
    assert "empty" in empty.detail


async def test_a_kit_whose_grant_exists_without_a_member_row_is_not_duplicated(
    tmp_path, test_session, desk
):
    """Live shape: a manifest-provisioned kit grants tools with no `collection_items` rows.

    `ensure_kit` read only the member list, decided the grant was missing and re-inserted
    it — a UNIQUE (tool_id, collection_id) crash on the first live adoption. The grant and
    the member are each written only when their own row is absent.
    """
    from app.domain.tools.tool_permission_models import ToolCollectionPermission

    await _clear_providers(test_session)
    await _default_row(test_session)
    kit = await _seed_wiring(test_session)

    # a second tool granted by the kit with NO collection_items row (the live shape)
    clock = Tool(
        name="Probe Clock",
        slug="probe-clock",
        description="the clock",
        provider="System",
        type="builtin",
    )
    test_session.add(clock)
    await test_session.flush()
    stored_clock_id = str(clock.id).replace("-", "")
    test_session.add(
        ToolCollectionPermission(
            id="perm-probe-clock",
            tool_id=stored_clock_id,
            collection_id=kit.id,
            permission_level="execute",
        )
    )
    await test_session.flush()

    package = write_package(
        tmp_path / "probe-reporter",
        kits=[
            {
                "name": "Test Desk Kit",
                "description": "the desk",
                "tools": ["Probe Clock", "Probe Filing"],
            }
        ],
    )
    outcome = await install_package(test_session, str(package))

    assert outcome.status == CREATED, outcome.detail
    members = {
        m.entity_id
        for m in (
            await test_session.execute(
                select(CollectionItem).where(CollectionItem.collection_id == kit.id)
            )
        ).scalars().all()
    }
    assert stored_clock_id in members  # the missing member row was added
    grants = [
        g.tool_id
        for g in (
            await test_session.execute(
                select(ToolCollectionPermission).where(
                    ToolCollectionPermission.collection_id == kit.id
                )
            )
        ).scalars().all()
    ]
    assert grants.count(stored_clock_id) == 1  # the existing grant was not duplicated


async def test_upgrade_without_a_lockfile_is_refused(tmp_path, test_session, desk):
    await _seed_wiring(test_session)
    test_session.add(
        Agent(
            name="Handmade",
            description="not installed by the installer",
            provider="p",
            model="m",
            workspace_key="handmade",
            is_active=True,
        )
    )
    await test_session.flush()

    outcome = await upgrade_package(test_session, "handmade")

    assert outcome.status == REJECTED
    assert "package.lock.json" in outcome.detail
