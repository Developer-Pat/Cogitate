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
import shutil
import subprocess
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.core.config import Paths, get_settings
from app.domain.agents import package_install as installer
from app.domain.agents.package_format import mint_package_id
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
from app.domain.agents.shipped import read_package
from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.models import Tool
from app.infrastructure.database.models import (
    Agent,
    CuratedModel,
    Provider,
    ProviderModelCache,
    SetupPick,
    SystemFlag,
)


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
    beats: dict[str, str] | None = None,
    face: str | None = None,
    format_version: str = "1.1",
    package_id: str | None = None,
    parent_id: str | None = None,
) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "persona.md").write_text(persona, encoding="utf-8")
    # a rewrite of the same folder (an upgrade) keeps the registration id it already has
    if package_id is None:
        existing_id: str | None = None
        manifest_path = folder / "package.json"
        if manifest_path.is_file():
            try:
                existing_id = json.loads(manifest_path.read_text()).get("id")
            except (OSError, json.JSONDecodeError):
                existing_id = None
        package_id = existing_id or (
            mint_package_id() if format_version in ("1.1", "1.2") else None
        )
    manifest: dict[str, Any] = {
        "format_version": format_version,
        "requires": requires
        if requires is not None
        else {"host": format_version, "desk": ">=0.5.0", "kits": ["Test Desk Kit"]},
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
    if package_id is not None:
        manifest["id"] = package_id
    if parent_id is not None:
        manifest["parent_id"] = parent_id
    (folder / "package.json").write_text(json.dumps(manifest), encoding="utf-8")
    if macros:
        (folder / "macros").mkdir(exist_ok=True)
        for name_, payload in macros.items():
            (folder / "macros" / f"{name_}.json").write_text(json.dumps(payload), encoding="utf-8")
    if pinned_skills:
        (folder / "skills").mkdir(exist_ok=True)
        for filename, text in pinned_skills.items():
            (folder / "skills" / filename).write_text(text, encoding="utf-8")
    if beats:
        (folder / "news-beats").mkdir(exist_ok=True)
        for filename, text in beats.items():
            (folder / "news-beats" / filename).write_text(text, encoding="utf-8")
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
    assert agent.profile_image_url.startswith("/static/probe-reporter-face.png?v=")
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


async def test_install_copies_default_beat_sheets_when_the_file_is_absent(
    tmp_path, test_session, desk
):
    """A package's `news-beats/*.md` are starter substance: copied on install when the file
    is absent, never in `owned_files` (the runtime beat is the reporter's)."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter",
        beats={"tabloid-weird.md": "# Beat Sheet — tabloid-weird\n", "local.md": "# local\n"},
    )

    outcome = await install_package(test_session, str(package))

    assert outcome.status == CREATED, outcome.detail
    workspace = _workspace("probe-reporter")
    assert (workspace / "news-beats" / "tabloid-weird.md").read_text(encoding="utf-8") == (
        "# Beat Sheet — tabloid-weird\n"
    )
    assert (workspace / "news-beats" / "local.md").is_file()
    lock = _read(workspace / "package.lock.json")
    assert not any(p.startswith("news-beats/") for p in lock["owned_files"])
    import hashlib

    assert set(lock["starters"]) == {"news-beats/tabloid-weird.md", "news-beats/local.md"}
    assert lock["starters"]["news-beats/tabloid-weird.md"] == hashlib.sha256(
        (workspace / "news-beats" / "tabloid-weird.md").read_bytes()
    ).hexdigest()


async def test_a_runtime_beat_sheet_is_never_overwritten_and_a_new_starter_is_added(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter",
        beats={"tabloid-weird.md": "starter v1", "local.md": "local starter"},
    )
    assert (await install_package(test_session, str(package))).status == CREATED
    workspace = _workspace("probe-reporter")
    # the reporter edits its sheet — runtime state
    (workspace / "news-beats" / "tabloid-weird.md").write_text(
        "edited on the job", encoding="utf-8"
    )

    # the package ships a new version of that sheet AND a new starter
    write_package(
        package,
        beats={
            "tabloid-weird.md": "starter v2",
            "local.md": "local starter",
            "yemen.md": "yemen starter",
        },
    )
    outcome = await upgrade_package(test_session, "probe-reporter", source=str(package))

    assert outcome.status == UPGRADED, outcome.detail
    assert (workspace / "news-beats" / "tabloid-weird.md").read_text(encoding="utf-8") == (
        "edited on the job"
    )
    assert (workspace / "news-beats" / "yemen.md").read_text(encoding="utf-8") == "yemen starter"
    assert not any(p.startswith("news-beats/") for p in outcome.files_replaced)
    lock = _read(workspace / "package.lock.json")
    assert not any(p.startswith("news-beats/") for p in lock["owned_files"])
    # the new starter is recorded; the edited sheet's recorded hash is the old starter's
    assert "news-beats/yemen.md" in lock["starters"]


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
    assert (await installer.find_agent(test_session, "probe-reporter", "probe-reporter")) is not None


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


async def test_upgrade_records_a_tag_cut_after_the_install(tmp_path, test_session, desk):
    """Seam 2: the character repos carried no tag at install (`ref: null`).

    Tagging the already-installed commit and upgrading by that tag leaves the package
    digest unchanged — no file is rewritten — so the ref had nowhere to land. The
    lockfile gains it here (nothing else changes: no `upgraded_at`, no `ref` on the
    next identical run).
    """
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

    url = f"file://{repo}"
    assert (await install_package(test_session, url)).status == CREATED
    workspace = _workspace("probe-reporter")
    lock = _read(workspace / "package.lock.json")
    assert lock["ref"] is None and lock["commit"]  # untagged, as bob/lois were
    commit = lock["commit"]

    subprocess.run([*git, "tag", "-a", "v1.0.0", "-m", "v1.0.0"], check=True)
    same = await upgrade_package(test_session, "probe-reporter", ref="v1.0.0")

    assert same.status == PRESENT, same.detail
    assert "recorded ref" in same.detail and same.ref == "v1.0.0"
    lock = _read(workspace / "package.lock.json")
    assert lock["ref"] == "v1.0.0" and lock["commit"] == commit
    assert "upgraded_at" not in lock  # nothing was upgraded — only the record

    # a repeat run writes nothing
    before = (workspace / "package.lock.json").read_text(encoding="utf-8")
    again = await upgrade_package(test_session, "probe-reporter", ref="v1.0.0")
    assert again.status == PRESENT and "recorded" not in again.detail
    assert (workspace / "package.lock.json").read_text(encoding="utf-8") == before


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


# ---------------------------------------------------------------------------
# Format 1.1 — the two ids (registration number + paternal id) and the canonical source
# ---------------------------------------------------------------------------


async def test_identity_rules_for_format_11(tmp_path):
    """1.1 needs a registration id; a placeholder record cannot equal itself; 1.0 still reads."""
    folder = write_package(tmp_path / "no-id")
    manifest = json.loads((folder / "package.json").read_text())
    manifest.pop("id")
    (folder / "package.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="needs an id"):
        read_package(folder, check_folder_name=False)

    placeholder = write_package(tmp_path / "zero-id", package_id="000-000-000")
    with pytest.raises(ValueError, match="placeholder"):
        read_package(placeholder, check_folder_name=False)

    same = write_package(tmp_path / "same-id", package_id="reg-self-0001", parent_id="reg-self-0001")
    with pytest.raises(ValueError, match="not its own parent"):
        read_package(same, check_folder_name=False)

    valid = write_package(
        tmp_path / "with-parent", package_id="reg-child-0001", parent_id="reg-parent-0001"
    )
    package = read_package(valid, check_folder_name=False)
    assert (package.id, package.parent_id) == ("reg-child-0001", "reg-parent-0001")

    # format 1.0 still reads — no registration id
    legacy = write_package(tmp_path / "legacy", format_version="1.0")
    old = read_package(legacy, check_folder_name=False)
    assert (old.id, old.parent_id) == (None, None)


def test_canonical_source_names_one_origin():
    from app.domain.agents.package_install import canonical_source

    for form in (
        "git@github.com:Owner/Repo.git",
        "https://github.com/Owner/Repo",
        "https://github.com/owner/repo/",
        "https://GitHub.com/OWNER/REPO.git",
        "ssh://git@github.com/Owner/Repo.git",
    ):
        assert canonical_source(form) == "https://github.com/owner/repo", form


async def test_install_records_ids_and_the_canonical_source(tmp_path, test_session, desk):
    """The lockfile and the staff claim both name the same origin, not the local path."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)

    repo = write_package(tmp_path / "repo", package_id="reg-probe-0001")
    git = ["git", "-C", str(repo)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "config", "user.email", "probe@test"], check=True)
    subprocess.run([*git, "config", "user.name", "Probe"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "v1"], check=True)
    subprocess.run([*git, "remote", "add", "origin", "git@github.com:Developer-Pat/Probe-Pkg.git"], check=True)

    outcome = await install_package(test_session, str(repo))

    assert outcome.status == CREATED, outcome.detail
    assert outcome.source == "https://github.com/developer-pat/probe-pkg"
    assert desk.claims[0]["source"] == "https://github.com/developer-pat/probe-pkg"
    lock = _read(_workspace("probe-reporter") / "package.lock.json")
    assert lock["package"]["id"] == "reg-probe-0001"
    assert lock["package"]["parent_id"] is None
    assert lock["source"] == "https://github.com/developer-pat/probe-pkg"


async def test_archive_carries_its_ids_and_a_reinstall_finds_it_by_registration_id(
    tmp_path, test_session, desk
):
    """The desk record changed (e.g. the desk DB was reset): the archive is still found."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(tmp_path / "pkg", package_id="reg-archive-0001")
    first = await install_package(test_session, str(package))
    assert (first.status, first.staff_id) == (CREATED, 41)

    workspace = _workspace("probe-reporter")
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"note": "career"}, "sources": []}), encoding="utf-8"
    )
    uninstalled = await uninstall_package(test_session, "probe-reporter")
    assert uninstalled.status == UNINSTALLED, uninstalled.detail

    archived = Path(str(uninstalled.archived_path))
    meta = _read(archived / "archive.json")
    assert meta["id"] == "reg-archive-0001"
    assert meta["staff_id"] == 41
    assert meta["handle"] == "probe-reporter"
    assert meta["source"] == str(package)

    desk.staff_id = 99  # a different desk record → no archive under staff-99
    again = await install_package(test_session, str(package))

    assert again.status == CREATED, again.detail
    assert again.staff_id == 99
    assert again.archive_attached and "registration id" in again.archive_attached
    assert _read(workspace / "state.json") == {"facts": {"note": "career"}, "sources": []}
    assert not archived.exists()


async def test_a_matching_id_from_another_source_is_flagged_not_attached(
    tmp_path, test_session, desk
):
    """Same registration number, different source = a fork: flagged, never auto-attached."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    pkg_a = write_package(tmp_path / "pkg-a", package_id="reg-fork-0001")
    assert (await install_package(test_session, str(pkg_a))).status == CREATED
    workspace = _workspace("probe-reporter")
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"note": "the original's career"}, "sources": []}), encoding="utf-8"
    )
    assert (await uninstall_package(test_session, "probe-reporter")).status == UNINSTALLED
    original_archive = _paths().agent_archive_dir / "staff-41"
    assert original_archive.is_dir()

    pkg_b = tmp_path / "pkg-b"
    shutil.copytree(pkg_a, pkg_b)
    desk.staff_id = 43
    outcome = await install_package(test_session, str(pkg_b))

    assert outcome.status == CREATED, outcome.detail
    assert outcome.staff_id == 43
    assert outcome.archive_attached is None
    assert _read(workspace / "state.json") == {"facts": {}, "sources": []}
    assert original_archive.is_dir(), "the fork's install must leave the original archive alone"


async def test_adopt_archive_attaches_a_fork_archive_when_asked(tmp_path, test_session, desk):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    pkg_a = write_package(tmp_path / "pkg-a", package_id="reg-fork-0002")
    assert (await install_package(test_session, str(pkg_a))).status == CREATED
    workspace = _workspace("probe-reporter")
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"note": "adopted career"}, "sources": []}), encoding="utf-8"
    )
    assert (await uninstall_package(test_session, "probe-reporter")).status == UNINSTALLED

    pkg_b = tmp_path / "pkg-b"
    shutil.copytree(pkg_a, pkg_b)
    desk.staff_id = 44
    outcome = await install_package(test_session, str(pkg_b), adopt_archive=True)

    assert outcome.status == CREATED, outcome.detail
    assert outcome.archive_attached and "adopted from another source" in outcome.archive_attached
    assert _read(workspace / "state.json") == {"facts": {"note": "adopted career"}, "sources": []}


# ---------------------------------------------------------------------------
# AIP-3 — the install chooses the model: the package's need, or an override
# ---------------------------------------------------------------------------


async def _clear_model_offers(session) -> None:
    """No setup offer, cached model or curated model survives — the match reads all of them."""
    from sqlalchemy import delete

    for model in (SetupPick, ProviderModelCache, CuratedModel):
        await session.execute(delete(model))
    await session.flush()


async def _seed_offer(
    session,
    *,
    provider_name: str = "llama",
    provider_type: str = "llama",
    base_url: str = "http://127.0.0.1:8080/v1",
    model_id: str = "Bonsai-27B-Q1_0",
    key: str = "probe-offer",
    sort_order: int = 10,
) -> Provider:
    """A local-class provider row (keyless → dialable) and one offer naming a model."""
    row = Provider(
        name=provider_name,
        provider_type=provider_type,
        base_url=base_url,
        is_active=True,
        config={},
    )
    session.add(row)
    await session.flush()
    session.add(
        SetupPick(
            key=key,
            label=key,
            provider_name=provider_name,
            provider_type=provider_type,
            model_id=model_id,
            tier="strong",
            needs_kind="local",
            sort_order=sort_order,
            is_active=True,
        )
    )
    await session.flush()
    return row


_MODEL_NEED = {
    "host": "1.2",
    "desk": ">=0.5.0",
    "kits": ["Test Desk Kit"],
    "model": {"tools": True, "thinking": "none"},
}


async def test_a_1_2_package_gets_the_offer_that_meets_its_model_need(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _clear_model_offers(test_session)
    await _seed_offer(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter", format_version="1.2", requires=_MODEL_NEED
    )

    outcome = await install_package(test_session, str(package))

    assert outcome.status == CREATED, outcome.detail
    assert outcome.service == {
        "provider": "llama",
        "model": "Bonsai-27B-Q1_0",
        "source": "matched",
    }
    row = (
        await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter"))
    ).scalars().first()
    assert row is not None
    assert (row.provider, row.model) == ("llama", "Bonsai-27B-Q1_0")


async def test_an_install_override_is_checked_against_the_providers_models(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _clear_model_offers(test_session)
    llama = await _seed_offer(test_session)
    await _seed_wiring(test_session)
    test_session.add(
        ProviderModelCache(
            provider_id=llama.id,
            model_id="/x/llama-models/Bonsai-27B-Q1_0.gguf",
            name="Bonsai-27B-Q1_0.gguf",
        )
    )
    await test_session.commit()
    package = write_package(tmp_path / "probe-reporter")  # 1.1 — the override still applies

    outcome = await install_package(
        test_session, str(package), provider="llama", model="Bonsai-27B-Q1_0"
    )

    assert outcome.status == CREATED, outcome.detail
    assert outcome.service == {
        "provider": "llama",
        "model": "Bonsai-27B-Q1_0",
        "source": "override",
    }


async def test_a_bad_override_refuses_before_anything_is_claimed(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _clear_model_offers(test_session)
    llama = await _seed_offer(test_session)
    await _seed_wiring(test_session)
    test_session.add(
        ProviderModelCache(provider_id=llama.id, model_id="Bonsai-27B-Q1_0.gguf", name="x")
    )
    await test_session.commit()
    package = write_package(tmp_path / "probe-reporter")

    outcome = await install_package(
        test_session, str(package), provider="llama", model="not-a-model"
    )

    assert outcome.status == REJECTED
    assert "not in llama's registered list" in outcome.detail
    assert desk.claims == [], "a refused override leaves no card at the desk"
    row = (
        await test_session.execute(select(Agent).where(Agent.name == "Probe Reporter"))
    ).scalars().first()
    assert row is None


async def test_a_model_need_no_offer_meets_refuses_before_anything_is_claimed(
    tmp_path, test_session, desk
):
    await _clear_providers(test_session)
    await _clear_model_offers(test_session)
    llama = await _seed_offer(test_session)
    await _seed_wiring(test_session)
    # the provider's own listing says tool calling is not supported → the offer fails the need
    test_session.add(
        ProviderModelCache(
            provider_id=llama.id,
            model_id="Bonsai-27B-Q1_0",
            name="Bonsai-27B-Q1_0",
            function_calling=False,
        )
    )
    await test_session.commit()
    package = write_package(
        tmp_path / "probe-reporter", format_version="1.2", requires=_MODEL_NEED
    )

    outcome = await install_package(test_session, str(package))

    assert outcome.status == REJECTED
    assert "no model meets the package's model need" in outcome.detail
    assert "tool calling" in outcome.detail
    assert desk.claims == []


def test_the_install_notice_names_the_decision_and_the_alternatives():
    from app.domain.agents.package_install import InstallOutcome, install_notice

    outcome = InstallOutcome(
        key="bob",
        status=CREATED,
        detail="",
        name="Bob",
        service={"provider": "deepseek", "model": "deepseek-flash", "source": "matched"},
        alternatives=[{"provider": "openrouter", "model": "deepseek/deepseek-v4-flash"}],
    )

    notice = install_notice(outcome)

    assert notice is not None
    assert notice["type"] == "success"
    assert notice["kind"] == "agent-install"
    assert "Bob installed" in notice["title"]
    assert "deepseek / deepseek-flash" in notice["message"]
    assert "matched the package's model need" in notice["message"]
    assert "also qualifying: openrouter / deepseek/deepseek-v4-flash" in notice["message"]


def test_a_rejected_install_notice_is_a_warning_with_the_reason():
    from app.domain.agents.package_install import InstallOutcome, install_notice

    notice = install_notice(
        InstallOutcome(key="bob", status=REJECTED, detail="no model meets …", name="Bob")
    )

    assert notice is not None
    assert notice["type"] == "warning"
    assert "Install refused" in notice["title"]
    assert "no model meets" in notice["message"]


def test_a_present_package_has_no_install_notice():
    from app.domain.agents.package_install import InstallOutcome, install_notice

    assert install_notice(InstallOutcome(key="bob", status=PRESENT, detail="")) is None
