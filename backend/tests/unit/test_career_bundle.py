"""The career bundle (P5 part 2) — export a character's career as a tarball, import it back.

The career is what the character accumulated (state, beats, reports, own macros/skills, the
memory DB), NOT the package-owned files (reinstalled with the package) and NOT the derived
manifest / credential. Bundles bind to the package registration id; import refuses rather than
guessing (no target, a mismatching package id, an existing career without --force, a bad
checksum, a path escape).
"""

from __future__ import annotations

import io
import json
import shutil
import sqlite3
import tarfile
from pathlib import Path

import pytest

from app.domain.agents import package_install as installer
from app.domain.agents.career_bundle import (
    EXPORTED,
    IMPORTED,
    MANIFEST_NAME,
    REJECTED,
    export_career,
    import_career,
)
from app.domain.agents.package_install import (
    CREATED,
    UNINSTALLED,
    install_package,
    uninstall_package,
)
from app.services.cognitive_pipeline.memory_manager import KVStoreMemoryManager
from app.services.cognitive_pipeline.models import AgentDescriptor, Context
from app.infrastructure.database.models import Agent
from tests.unit.test_package_install import (
    FakeDesk,
    _clear_providers,
    _default_row,
    _paths,
    _read,
    _seed_wiring,
    _workspace,
    write_package,
)


@pytest.fixture
def desk(monkeypatch):
    fake = FakeDesk()
    monkeypatch.setattr(installer, "make_desk_client", fake.client)
    return fake


@pytest.fixture(autouse=True)
def _clean_package_dirs():
    for root in (_paths().agents_dir, _paths().agent_archive_dir):
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
    yield


async def _install_probe(tmp_path, session, desk, *, package_id="reg-probe-0001", key="probe-reporter", name="Probe Reporter"):
    await _clear_providers(session)
    await _default_row(session)
    await _seed_wiring(session)
    package = write_package(
        tmp_path / key,
        key=key,
        name=name,
        package_id=package_id,
        macros={"local-watch": {"topic": "Local Watch"}},
    )
    outcome = await install_package(session, str(package))
    assert outcome.status == CREATED, outcome.detail
    return package


async def _give_career(workspace: Path, *, folder: str = "probe-reporter", session=None):
    """State facts, a beat sheet, an own macro set, a grown skill and one memory turn."""
    (workspace / "state.json").write_text(
        json.dumps({"facts": {"beat": "city hall"}, "sources": ["a-source"]}), encoding="utf-8"
    )
    (workspace / "news-beats").mkdir(exist_ok=True)
    (workspace / "news-beats" / "local.md").write_text("the local beat sheet", encoding="utf-8")
    (workspace / "macros" / "own-macro.json").write_text(
        json.dumps({"topic": "Own Watch"}), encoding="utf-8"
    )
    (workspace / "skills" / "grown.skill.md").write_text("learned on the job", encoding="utf-8")
    memory = KVStoreMemoryManager(db_path=str(workspace / "cognitive_memory.db"))
    await memory.remember(
        context=Context(user_message="Remember: my favourite city is Omaha."),
        response="Noted.",
        agent=AgentDescriptor(id=999, name="Probe Reporter", folder=folder),
    )


def _tar_names(path: Path) -> list[str]:
    with tarfile.open(path) as tar:
        return sorted(m.name for m in tar.getmembers())


def _manifest(path: Path) -> dict:
    with tarfile.open(path) as tar:
        return json.loads(tar.extractfile(MANIFEST_NAME).read())


async def test_export_writes_the_manifest_and_only_the_career_files(tmp_path, test_session, desk):
    await _install_probe(tmp_path, test_session, desk)
    workspace = _workspace("probe-reporter")
    await _give_career(workspace)

    out = tmp_path / "career.tar.gz"
    result = await export_career(test_session, "probe-reporter", out)

    assert result.status == EXPORTED, result.detail
    assert result.path == str(out)
    assert (result.handle, result.package_id, result.staff_id) == ("probe-reporter", "reg-probe-0001", 41)

    names = _tar_names(out)
    manifest = _manifest(out)
    assert MANIFEST_NAME in names
    assert manifest["kind"] == "career-bundle"
    assert manifest["package"]["id"] == "reg-probe-0001"
    assert manifest["handle"] == "probe-reporter"
    assert manifest["staff_id"] == 41
    assert manifest["exported_at"]

    # the career files travel
    for name in (
        "state.json",
        "news-beats/local.md",
        "macros/own-macro.json",
        "skills/grown.skill.md",
        "cognitive_memory.db",
    ):
        assert name in names, name
    # the package-owned, the derived manifest and the credential do not
    for excluded in (
        "persona.md",
        "macros/local-watch.json",
        "package.lock.json",
        "staff.json",
        "agent.json",
    ):
        assert excluded not in names, excluded
    # the manifest lists every packaged file with its checksum
    assert {f["path"] for f in manifest["files"]} == set(names) - {MANIFEST_NAME}
    assert all(len(f["sha256"]) == 64 for f in manifest["files"])


async def test_a_career_bundle_restores_a_wiped_workspace_including_its_memory(
    tmp_path, test_session, desk
):
    package = await _install_probe(tmp_path, test_session, desk)
    workspace = _workspace("probe-reporter")
    await _give_career(workspace)

    out = tmp_path / "career.tar.gz"
    assert (await export_career(test_session, "probe-reporter", out)).status == EXPORTED

    # the archive is LOST (the other-install case): uninstall, drop the archive, reinstall
    assert (await uninstall_package(test_session, "probe-reporter")).status == UNINSTALLED
    shutil.rmtree(_paths().agent_archive_dir / "staff-41", ignore_errors=True)
    fresh = await install_package(test_session, str(package))
    assert fresh.status == CREATED, fresh.detail
    workspace = _workspace("probe-reporter")
    assert _read(workspace / "state.json") == {"facts": {}, "sources": []}

    result = await import_career(test_session, out)

    assert result.status == IMPORTED, result.detail
    assert (result.handle, result.package_id) == ("probe-reporter", "reg-probe-0001")
    assert _read(workspace / "state.json") == {
        "facts": {"beat": "city hall"},
        "sources": ["a-source"],
    }
    assert (workspace / "news-beats" / "local.md").read_text(encoding="utf-8") == (
        "the local beat sheet"
    )
    assert _read(workspace / "macros" / "own-macro.json")["topic"] == "Own Watch"
    assert (workspace / "skills" / "grown.skill.md").is_file()
    # the host's own files are untouched by the import
    assert (workspace / "package.lock.json").is_file()
    assert (workspace / "staff.json").is_file()

    # the memory came back and is readable under a DIFFERENT agent id (keyed by the handle)
    memory = KVStoreMemoryManager(db_path=str(workspace / "cognitive_memory.db"))
    try:
        turns = await memory.recall(
            AgentDescriptor(id=2345, name="Probe Reporter", folder="probe-reporter")
        )
    finally:
        pass
    assert [t["content"] for t in turns] == [
        "Remember: my favourite city is Omaha.",
        "Noted.",
    ]


async def test_import_refuses_an_existing_career_unless_forced(tmp_path, test_session, desk):
    await _install_probe(tmp_path, test_session, desk)
    workspace = _workspace("probe-reporter")
    await _give_career(workspace)
    out = tmp_path / "career.tar.gz"
    assert (await export_career(test_session, "probe-reporter", out)).status == EXPORTED
    # the workspace still holds that career
    refused = await import_career(test_session, out, key="probe-reporter")
    assert refused.status == REJECTED
    assert "already holds a career" in refused.detail and "--force" in refused.detail

    (workspace / "state.json").write_text(json.dumps({"facts": {}, "sources": []}), encoding="utf-8")
    forced = await import_career(test_session, out, key="probe-reporter", force=True)
    assert forced.status == IMPORTED, forced.detail
    assert forced.replaced is True
    assert _read(workspace / "state.json")["facts"] == {"beat": "city hall"}


async def test_a_fresh_install_with_starter_beats_imports_without_force(
    tmp_path, test_session, desk
):
    """The package's untouched starter beats are not a career: a fresh install (which
    copies news-beats/*.md starters) accepts a career import without --force."""
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter",
        package_id="reg-probe-0001",
        key="probe-reporter",
        name="Probe Reporter",
        macros={"local-watch": {"topic": "Local Watch"}},
        beats={"tabloid-weird.md": "# Beat Sheet — tabloid-weird\n"},
    )
    assert (await install_package(test_session, str(package))).status == CREATED
    workspace = _workspace("probe-reporter")
    assert (workspace / "news-beats" / "tabloid-weird.md").is_file()

    out = tmp_path / "fresh-career.tar.gz"
    assert (await export_career(test_session, "probe-reporter", out)).status == EXPORTED

    imported = await import_career(test_session, out, key="probe-reporter")  # no --force
    assert imported.status == IMPORTED, imported.detail
    assert imported.replaced is False


async def test_an_edited_starter_beat_counts_as_a_career(tmp_path, test_session, desk):
    await _clear_providers(test_session)
    await _default_row(test_session)
    await _seed_wiring(test_session)
    package = write_package(
        tmp_path / "probe-reporter",
        package_id="reg-probe-0001",
        key="probe-reporter",
        name="Probe Reporter",
        macros={"local-watch": {"topic": "Local Watch"}},
        beats={"tabloid-weird.md": "starter text"},
    )
    assert (await install_package(test_session, str(package))).status == CREATED
    workspace = _workspace("probe-reporter")
    out = tmp_path / "fresh-career.tar.gz"
    assert (await export_career(test_session, "probe-reporter", out)).status == EXPORTED

    # the reporter edits the starter sheet — now it IS a career
    (workspace / "news-beats" / "tabloid-weird.md").write_text("edited", encoding="utf-8")
    refused = await import_career(test_session, out, key="probe-reporter")
    assert refused.status == REJECTED
    assert "already holds a career" in refused.detail


async def test_import_refuses_a_bundle_for_another_package_id(tmp_path, test_session, desk):
    await _install_probe(tmp_path, test_session, desk, package_id="reg-alpha-0001", key="alpha", name="Alpha")
    alpha_ws = _workspace("alpha")
    await _give_career(alpha_ws, folder="alpha")
    out = tmp_path / "alpha.tar.gz"
    assert (await export_career(test_session, "alpha", out)).status == EXPORTED

    await _clear_providers(test_session)
    await _default_row(test_session)
    beta = write_package(
        tmp_path / "beta", key="beta", name="Beta", package_id="reg-beta-0002"
    )
    assert (await install_package(test_session, str(beta))).status == CREATED

    result = await import_career(test_session, out, key="beta")

    assert result.status == REJECTED
    assert "reg-alpha-0001" in result.detail and "reg-beta-0002" in result.detail


async def test_import_refuses_when_no_installed_agent_carries_the_package_id(
    tmp_path, test_session, desk
):
    await _install_probe(tmp_path, test_session, desk)
    await _give_career(_workspace("probe-reporter"))
    out = tmp_path / "career.tar.gz"
    assert (await export_career(test_session, "probe-reporter", out)).status == EXPORTED

    assert (await uninstall_package(test_session, "probe-reporter")).status == UNINSTALLED
    shutil.rmtree(_paths().agent_archive_dir / "staff-41", ignore_errors=True)

    result = await import_career(test_session, out)

    assert result.status == REJECTED
    assert "install the package first" in result.detail


async def test_export_refuses_an_agent_not_installed_from_a_package(tmp_path, test_session, desk):
    await _seed_wiring(test_session)
    handmade = _workspace("handmade")
    handmade.mkdir(parents=True, exist_ok=True)
    test_session.add(
        Agent(
            name="Handmade",
            description="",
            provider="p",
            model="m",
            workspace_key="handmade",
            is_active=True,
        )
    )
    await test_session.flush()

    result = await export_career(test_session, "handmade", tmp_path / "x.tar.gz")

    assert result.status == REJECTED
    assert "package.lock.json" in result.detail


def _write_tar(path: Path, manifest: dict, members: dict[str, bytes]) -> None:
    payload = json.dumps(manifest).encode("utf-8")
    with tarfile.open(path, "w:gz") as tar:
        info = tarfile.TarInfo(MANIFEST_NAME)
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))


async def test_import_refuses_a_bad_checksum_and_a_path_escape(tmp_path, test_session, desk):
    await _install_probe(tmp_path, test_session, desk)
    workspace = _workspace("probe-reporter")

    import hashlib

    good = {"path": "state.json", "size": 5, "sha256": hashlib.sha256(b"hello").hexdigest()}
    manifest = {
        "format_version": "1.0",
        "kind": "career-bundle",
        "package": {"key": "probe-reporter", "id": "reg-probe-0001"},
        "handle": "probe-reporter",
        "files": [good],
    }
    bad = tmp_path / "bad.tar.gz"
    _write_tar(bad, manifest, {"state.json": b"HELLO"})  # same size, different bytes
    refused = await import_career(test_session, bad, key="probe-reporter")
    assert refused.status == REJECTED
    assert "checksum" in refused.detail

    escape = dict(manifest, files=[dict(good, path="../evil.txt")])
    escaping = tmp_path / "escape.tar.gz"
    _write_tar(escaping, escape, {"../evil.txt": b"hello"})
    refused = await import_career(test_session, escaping, key="probe-reporter", force=True)
    assert refused.status == REJECTED
    assert "escapes" in refused.detail
    assert not (workspace.parent / "evil.txt").exists()
