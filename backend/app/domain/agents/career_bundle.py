"""THE CAREER BUNDLE — a character's career record as one portable tarball (P5).

A reinstall that reattaches its archive keeps the workspace, and memory is keyed by the handle
(P5 part 1) so it survives a new agent id. The career bundle is the other half of D-P2: make
that record **portable and backup-able** — export it from one install, import it into another
(or back into the same one after a wipe).

WHAT TRAVELS (the career) — everything in the workspace the character accumulated, EXCEPT
what the package owns and what the host derives:

- `state.json` (facts, sources), `news-beats/`, `reports/`, `news-reports/`, `assignments/`,
  `issues/`, `macro-selection.json`, macro sets and skills the character grew itself,
  `cognitive_memory.db` (snapshotted with sqlite's backup API), and any other file not below;
- NOT the package-owned files (`package.lock.json.owned_files`: `persona.md`, the shipped
  `macros/*.json`, pinned `skills/**`), NOT `package.lock.json`, `staff.json` (the crew
  credential), `archive.json` (the archive's own card) or the derived `agent.json`.

The bundle is a gzip tar: `bundle.json` (manifest) + the files at their workspace-relative
paths. The manifest names the package (`key`, registration `id`), the handle, the staff id, the
source, `exported_at`, and every file's sha256 + size.

IMPORT is explicit and refuses rather than guesses:

- the target is the installed agent whose lockfile carries the manifest's package `id` (or an
  explicit `key`; a `key` whose package `id` differs is a refusal — the bundle is for another
  character);
- a workspace that already holds a career is a refusal unless `force=True` (replace);
- every file's sha256/size must match the manifest, and no member may escape the workspace.

The command surface is `scripts/core/install_agent.py export <key> --out <file>.tar.gz` and
`import <file>.tar.gz [--key <key>] [--force]` (one JSON object on stdout, like the
installer's).
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
import sqlite3
import tarfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from sqlalchemy import select

from app.core.config import Paths, get_settings
from app.domain.agents.package_install import find_agent, read_lockfile
from app.infrastructure.database.models import Agent

logger = logging.getLogger(__name__)

MANIFEST_NAME = "bundle.json"
MANIFEST_KIND = "career-bundle"
FORMAT_VERSION = "1.0"

# Top-level files the host derives or the package owns — never part of the career.
EXCLUDED_NAMES = frozenset(
    {"agent.json", "package.lock.json", "staff.json", "archive.json"}
)
SQLITE_SIDECARS = ("-wal", "-shm", "-journal")
CAREER_DIRS = ("news-beats", "reports", "news-reports", "assignments", "issues")

EXPORTED = "exported"
IMPORTED = "imported"
REJECTED = "rejected"


def _paths() -> Paths:
    return Paths.from_settings(get_settings())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class ExportOutcome:
    key: str
    status: str
    detail: str
    path: str = ""
    handle: str = ""
    package_id: Optional[str] = None
    staff_id: Optional[int] = None
    files: int = 0
    bytes: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ImportOutcome:
    key: str
    status: str
    detail: str
    handle: str = ""
    package_id: Optional[str] = None
    files: int = 0
    replaced: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# What belongs to the career
# ---------------------------------------------------------------------------


def _owned_set(lock: Optional[dict[str, Any]]) -> set[str]:
    owned = (lock or {}).get("owned_files")
    return {str(p) for p in owned} if isinstance(owned, list) else set()


def _is_excluded(rel: Path, owned: set[str]) -> bool:
    if len(rel.parts) == 1 and rel.as_posix() in EXCLUDED_NAMES:
        return True
    if rel.as_posix() in owned:
        return True
    if rel.name.endswith(SQLITE_SIDECARS):
        return True
    return False


def _career_files(workspace: Path, owned: set[str]) -> list[Path]:
    """Every career file in the workspace, relative + sorted (the memory DB handled apart)."""
    files: list[Path] = []
    if not workspace.is_dir():
        return files
    for path in sorted(workspace.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(workspace)
        if _is_excluded(rel, owned):
            continue
        if rel.as_posix() == "cognitive_memory.db":
            continue  # snapshotted separately (a consistent sqlite backup)
        files.append(rel)
    return files


def _sqlite_snapshot_bytes(db_path: Path) -> bytes:
    """A consistent snapshot of a sqlite file (WAL included) as bytes."""
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as handle:
        tmp = Path(handle.name)
    try:
        src = sqlite3.connect(str(db_path))
        dst = sqlite3.connect(str(tmp))
        try:
            src.backup(dst)
        finally:
            src.close()
            dst.close()
        return tmp.read_bytes()
    finally:
        tmp.unlink(missing_ok=True)


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------


def _read_json(path: Path) -> Optional[dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _reject_export(key: str, detail: str, **extra: Any) -> ExportOutcome:
    return ExportOutcome(key=key, status=REJECTED, detail=detail, **extra)


async def export_career(db, key: str, out_path: str | Path) -> ExportOutcome:
    """Write a career bundle for the installed package `key` to `out_path`."""
    key = (key or "").strip()
    if not key:
        return _reject_export("", "export key is empty")
    agent = await find_agent(db, key, key)
    if agent is None:
        return _reject_export(key, f"no agent for {key!r}")
    workspace_key = agent.workspace_key or key
    workspace = _paths().agents_dir / workspace_key
    if not workspace.is_dir():
        return _reject_export(key, f"workspace {workspace_key!r} has no folder on disk")
    lock = read_lockfile(workspace)
    if lock is None:
        return _reject_export(
            key,
            f"agent #{agent.id} was not installed by the package installer (no "
            "package.lock.json) — no package identity to bind a career bundle to",
            handle=workspace_key,
        )

    owned = _owned_set(lock)
    package = lock.get("package") or {}
    staff = _read_json(workspace / "staff.json") or {}
    rel_files = _career_files(workspace, owned)

    entries: list[tuple[str, bytes]] = []
    for rel in rel_files:
        entries.append((rel.as_posix(), (workspace / rel).read_bytes()))
    memory_db = workspace / "cognitive_memory.db"
    if memory_db.is_file():
        entries.append(("cognitive_memory.db", _sqlite_snapshot_bytes(memory_db)))

    manifest: dict[str, Any] = {
        "format_version": FORMAT_VERSION,
        "kind": MANIFEST_KIND,
        "package": {
            "key": package.get("key") or workspace_key,
            "id": package.get("id"),
            "parent_id": package.get("parent_id"),
        },
        "handle": workspace_key,
        "staff_id": staff.get("staff_id"),
        "source": lock.get("source"),
        "exported_at": _now(),
        "files": [
            {"path": name, "sha256": _sha256(data), "size": len(data)}
            for name, data in entries
        ],
    }
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")

    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    total_bytes = len(manifest_bytes)
    with tarfile.open(target, "w:gz") as tar:
        info = tarfile.TarInfo(MANIFEST_NAME)
        info.size = len(manifest_bytes)
        info.mtime = int(datetime.now(timezone.utc).timestamp())
        tar.addfile(info, io.BytesIO(manifest_bytes))
        for name, data in entries:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mtime = int(datetime.now(timezone.utc).timestamp())
            tar.addfile(info, io.BytesIO(data))
            total_bytes += len(data)

    detail = f"{len(entries)} file(s) from {workspace_key!r} → {target}"
    logger.info("career bundle exported: %s", detail)
    return ExportOutcome(
        key=str(package.get("key") or workspace_key),
        status=EXPORTED,
        detail=detail,
        path=str(target),
        handle=workspace_key,
        package_id=package.get("id"),
        staff_id=staff.get("staff_id") if isinstance(staff.get("staff_id"), int) else None,
        files=len(entries),
        bytes=total_bytes,
    )


# ---------------------------------------------------------------------------
# import
# ---------------------------------------------------------------------------


def _reject_import(key: str, detail: str, **extra: Any) -> ImportOutcome:
    return ImportOutcome(key=key, status=REJECTED, detail=detail, **extra)


def _safe_relpath(name: str) -> Optional[Path]:
    """A bundle member's path as a workspace-relative Path, or None when it escapes."""
    candidate = Path(name)
    if candidate.is_absolute() or ".." in candidate.parts:
        return None
    if name in ("", ".", MANIFEST_NAME):
        return None
    return candidate


def _has_career(workspace: Path, owned: set[str]) -> Optional[str]:
    """Why the workspace already holds a career (None when it is fresh).

    The package's UNTOUCHED starter beat sheets are not a career: the lockfile lists
    them (`starters`: relative path -> sha256 as copied) and a `news-beats/` file
    still matching its recorded hash is the package's starter, not the reporter's.
    An edited or added sheet — or any file the lockfile does not name — IS a career.
    """
    state = _read_json(workspace / "state.json")
    if isinstance(state, dict) and (state.get("facts") or state.get("sources")):
        return "state.json holds facts or sources"
    memory_db = workspace / "cognitive_memory.db"
    if memory_db.is_file():
        try:
            conn = sqlite3.connect(str(memory_db))
            try:
                rows = conn.execute("SELECT COUNT(*) FROM cognitive_memory").fetchone()[0]
            finally:
                conn.close()
            if rows:
                return f"cognitive memory holds {rows} row(s)"
        except sqlite3.Error:
            pass
    lock = read_lockfile(workspace) or {}
    starters_raw = lock.get("starters")
    starters = (
        {str(k): str(v) for k, v in starters_raw.items()}
        if isinstance(starters_raw, dict)
        else {}
    )
    for dirname in CAREER_DIRS:
        if (workspace / dirname).is_dir():
            if dirname == "news-beats" and _untouched_starters(workspace, dirname, starters):
                continue
            return f"workspace holds {dirname}/"
    if (workspace / "macro-selection.json").is_file():
        return "workspace holds macro-selection.json"
    # a macro set or skill the character grew itself (not package-owned, not a shared skill)
    shared_skill_names = _shared_skill_names()
    for path in sorted(workspace.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(workspace)
        if _is_excluded(rel, owned):
            continue
        if rel.as_posix() == "cognitive_memory.db" or rel.as_posix() == "state.json":
            continue
        if rel.parts[0] == "macros" and rel.as_posix() not in owned:
            return f"workspace holds {rel.as_posix()}"
        if rel.parts[0] == "skills" and path.name not in shared_skill_names:
            return f"workspace holds {rel.as_posix()}"
    return None


def _untouched_starters(workspace: Path, dirname: str, starters: dict[str, str]) -> bool:
    """True when every file under `dirname` is an untouched package starter."""
    for path in sorted((workspace / dirname).rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(workspace).as_posix()
        expected = starters.get(rel)
        if expected is None:
            return False
        if _sha256(path.read_bytes()) != expected:
            return False
    return True


def _shared_skill_names() -> set[str]:
    root = _paths().skills_dir
    if not root.is_dir():
        return set()
    return {p.name for p in root.rglob("*") if p.is_file()}


async def _import_target(
    db, manifest_package_id: Optional[str], key: Optional[str]
) -> tuple[Optional[Agent], str]:
    """The installed agent a bundle is restored into, or (None, reason)."""
    if key:
        agent = await find_agent(db, key, key)
        if agent is None:
            return None, f"no agent for key {key!r} — install the package first"
        return agent, ""
    if not manifest_package_id:
        return None, (
            "the bundle names no package id — pass --key <key> to name the target agent"
        )
    root = _paths().agents_dir
    if not root.is_dir():
        return None, "no agent workspaces on this install"
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        lock = read_lockfile(folder)
        if not lock or (lock.get("package") or {}).get("id") != manifest_package_id:
            continue
        row = (
            await db.execute(
                select(Agent).where(
                    Agent.workspace_key == folder.name, Agent.deleted_at.is_(None)
                )
            )
        ).scalars().first()
        if isinstance(row, Agent):
            return row, ""
    return None, (
        f"no installed agent carries package id {manifest_package_id!r} — install the "
        "package first"
    )


async def import_career(
    db, bundle_path: str | Path, *, key: Optional[str] = None, force: bool = False
) -> ImportOutcome:
    """Restore a career bundle into the installed agent's workspace."""
    path = Path(bundle_path)
    if not path.is_file():
        return _reject_import(key or "", f"bundle not found: {path}")
    try:
        tar = tarfile.open(path, "r:gz")
    except (tarfile.TarError, OSError) as exc:
        return _reject_import(key or "", f"unreadable bundle {path}: {exc}")

    with tar:
        members = {m.name: m for m in tar.getmembers() if m.isfile()}
        if MANIFEST_NAME not in members:
            return _reject_import(key or "", f"{path} carries no {MANIFEST_NAME} manifest")
        try:
            manifest = json.loads(tar.extractfile(members[MANIFEST_NAME]).read())  # type: ignore[union-attr]
        except (json.JSONDecodeError, AttributeError) as exc:
            return _reject_import(key or "", f"{MANIFEST_NAME} is unreadable: {exc}")
        if not isinstance(manifest, dict) or manifest.get("kind") != MANIFEST_KIND:
            return _reject_import(key or "", f"{path} is not a career bundle")
        if str(manifest.get("format_version")) != FORMAT_VERSION:
            return _reject_import(
                key or "",
                f"bundle format_version {manifest.get('format_version')!r} is not "
                f"{FORMAT_VERSION!r}",
            )
        package = manifest.get("package") or {}
        manifest_id = package.get("id")
        manifest_handle = str(manifest.get("handle") or "")
        listed = manifest.get("files")
        if not isinstance(listed, list):
            return _reject_import(key or "", "bundle manifest lists no files")

        agent, reason = await _import_target(db, manifest_id, key)
        if agent is None:
            return _reject_import(key or manifest_handle, reason)
        workspace_key = agent.workspace_key or str((key or manifest_handle or "").strip())
        workspace = _paths().agents_dir / workspace_key
        lock = read_lockfile(workspace) or {}
        target_id = (lock.get("package") or {}).get("id")
        if manifest_id and target_id and manifest_id != target_id:
            return _reject_import(
                str((lock.get("package") or {}).get("key") or workspace_key),
                f"bundle is for package id {manifest_id!r} but the agent {workspace_key!r} "
                f"carries {target_id!r}",
                handle=workspace_key,
            )

        owned = _owned_set(lock)
        if not force:
            held = _has_career(workspace, owned) if workspace.is_dir() else None
            if held is not None:
                return _reject_import(
                    str((lock.get("package") or {}).get("key") or workspace_key),
                    f"the target workspace {workspace_key!r} already holds a career ({held}) — "
                    "pass --force to replace it",
                    handle=workspace_key,
                )

        # verify every member against the manifest BEFORE writing anything
        payload: list[tuple[str, bytes]] = []
        expected = list(listed)
        for entry in expected:
            if not isinstance(entry, dict):
                return _reject_import(key or "", "bundle manifest has a malformed file entry")
            name = str(entry.get("path") or "")
            rel = _safe_relpath(name)
            if rel is None:
                return _reject_import(
                    key or "", f"bundle member {name!r} escapes the workspace"
                )
            member = members.get(name)
            if member is None:
                return _reject_import(key or "", f"bundle is missing {name!r}")
            handle = tar.extractfile(member)
            if handle is None:
                return _reject_import(key or "", f"bundle file {name!r} is unreadable")
            data = handle.read()
            if len(data) != entry.get("size") or _sha256(data) != entry.get("sha256"):
                return _reject_import(
                    key or "", f"bundle file {name!r} does not match its manifest checksum"
                )
            payload.append((name, data))

        workspace.mkdir(parents=True, exist_ok=True)
        for name, data in payload:
            target = workspace / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            if name == "cognitive_memory.db":
                for suffix in SQLITE_SIDECARS:
                    (workspace / f"cognitive_memory.db{suffix}").unlink(missing_ok=True)

    handle_key = str((lock.get("package") or {}).get("key") or workspace_key)
    detail = f"{len(payload)} file(s) restored into {workspace_key!r}"
    if force:
        detail += " (--force: existing career replaced)"
    logger.info("career bundle imported: %s", detail)
    return ImportOutcome(
        key=handle_key,
        status=IMPORTED,
        detail=detail,
        handle=workspace_key,
        package_id=manifest_id,
        files=len(payload),
        replaced=bool(force),
    )
