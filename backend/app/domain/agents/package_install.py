"""THE AGENT PACKAGE INSTALLER — install / uninstall / upgrade (the host transaction).

A package is data (the character + its defaults) from a source — a local directory or a git
URL with a tag/commit — and this module is the one host command that turns it into a working
agent, and back again. The contract is the JSON report each call returns (`install(source) →
created / present / rejected`, `uninstall(key)`, `upgrade(key)`); Exa drives the same command.

THE SHAPE OF AN INSTALL (the decisions are in `wiki/dev-notes/design/packaging.md`):

1. Fetch the source to a temp dir (a local directory is read in place) and read the manifest —
   `read_package(..., check_folder_name=False)` validates format, `requires`, persona, kits,
   the face name. A refusal names the reason and leaves nothing behind.
2. Resolve the application's address FROM THE HOST'S OWN WIRING: `requires.kits` names the
   kit; the kit's declarative tools carry the application origin (`http://…:8787` in the
   current install). `--app <base URL>` overrides it for an unprovisioned host. No address
   lives in a package. The manifest at `<base>/api/manifest` is read to check
   `requires.desk` (a version minimum).
3. Claim the staff record from the application (`POST /api/staff`) — before the agent row is
   written, so a refused claim leaves no half-install. The returned `staff_id` is stored in
   the workspace as the agent's credential (`staff.json`, the press pass).
4. Adopt an existing row by key (keeping its `workspace_key` — the ruled adoption: Bob
   adopts as-is, Lois keeps `reporter-probe`) or create a new one through the repository
   seam with the package's workspace key (the handle).
5. Scaffold the workspace, write the package-owned files (persona, `macros/*.json`, pinned
   `skills/*`), copy any `news-beats/*.md` starter the workspace does not already have, attach the
   package's kits and every required kit, and record provenance in
   `workspace/package.lock.json` (source, ref, commit, sha256, owned files, workspace key).
6. A reinstall that re-claims the same staff record reattaches the archive
   (`Paths.agent_archive_dir / staff-<id>/`), then reapplies the package defaults on top —
   the runtime state in the archive is never overwritten by a default.

UNINSTALL reverses only the host's part: best-effort departure notice, archive the workspace
keyed by `staff_id` (never the trash — D-P2), delete the row through the repository (the
purge inventory, so no table naming the agent outlives it), and write an
`uninstalled:<key>` marker in `system_flags` so a later boot does not resurrect the
character.

UPGRADE replaces only the files `package.lock.json` lists as package-owned; runtime state
(`state.json`, beats, grown skills, notes) is never in that list and is never touched.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

import httpx
from sqlalchemy import func, select

from app.core.config import Paths, get_settings
from app.domain.agents.package_format import ModelRequirement, Requires, version_satisfies
from app.domain.agents.repository import get_agent_repository
from app.domain.agents.shipped import (
    ShippedAgent,
    ensure_kit,
    read_package,
    resolve_chat_service,
)
from app.domain.collections.models import Collection, CollectionItem
from app.domain.providers.agent_model_match import match_agent_model, service_override
from app.domain.tools.models import Tool as ToolModel
from app.infrastructure.database.models import Agent, SystemFlag

logger = logging.getLogger(__name__)

LOCK_FILE = "package.lock.json"
STAFF_FILE = "staff.json"
ARCHIVE_FILE = "archive.json"
UNINSTALLED_PREFIX = "uninstalled:"

# The outcomes a caller sees. `created` — a new row; `present` — already installed (or an
# existing row adopted: the detail says which); `rejected` — refused with a reason, nothing
# written; `upgraded` / `uninstalled` / `absent` for the other two commands.
CREATED = "created"
PRESENT = "present"
REJECTED = "rejected"
UPGRADED = "upgraded"
UNINSTALLED = "uninstalled"
ABSENT = "absent"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _paths() -> Paths:
    return Paths.from_settings(get_settings())


def make_desk_client() -> httpx.AsyncClient:
    """The HTTP client the installer uses to reach the application. Tests swap this."""
    return httpx.AsyncClient(timeout=10.0)


# ---------------------------------------------------------------------------
# The outcomes
# ---------------------------------------------------------------------------


@dataclass
class InstallOutcome:
    """What install DID about one package — reported, never summarised away."""

    key: str
    status: str
    detail: str
    name: str = ""
    agent_id: Optional[int] = None
    workspace_key: str = ""
    staff_id: Optional[int] = None
    adopted: bool = False
    source: str = ""
    ref: Optional[str] = None
    commit: Optional[str] = None
    sha256: str = ""
    lockfile: Optional[str] = None
    archive_attached: Optional[str] = None
    # The chat service a NEW row got: {provider, model, source} where source is "matched"
    # (the package's `requires.model` need), "override" (`--provider/--model`) or "capability"
    # (the legacy `chat` capability answer for a pre-1.2 package). None on an adopted row —
    # adoption is as-is. `alternatives` are the other offers that also qualified for the need.
    service: Optional[dict[str, str]] = None
    alternatives: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def install_notice(outcome: InstallOutcome) -> Optional[dict[str, Any]]:
    """The install's DECISION as a notification payload for the app's message center.

    None when there is nothing to announce (an already-installed package). The caller publishes
    it — the CLI POSTs it to `/api/v1/notifications/announce`, which puts it on the notify bus.
    Pure on purpose: what the user is told is tested without a socket.
    """
    if outcome.status == CREATED:
        service = outcome.service or {}
        why = {
            "matched": "matched the package's model need",
            "override": "set by --provider/--model",
            "capability": "the chat capability's answer",
        }.get(str(service.get("source") or ""), "chosen")
        alternatives = ", ".join(
            f"{a['provider']} / {a['model']}" for a in outcome.alternatives[:4]
        )
        message = f"model: {service.get('provider')} / {service.get('model')} — {why}"
        if alternatives:
            message += f" · also qualifying: {alternatives}"
        return {
            "title": f"{outcome.name or outcome.key or 'Agent'} installed",
            "message": message,
            "type": "success",
            "kind": "agent-install",
        }
    if outcome.status == REJECTED:
        return {
            "title": f"Install refused — {outcome.name or outcome.key or 'package'}",
            "message": outcome.detail,
            "type": "warning",
            "kind": "agent-install",
        }
    return None


@dataclass
class UninstallOutcome:
    key: str
    status: str
    detail: str
    agent_id: Optional[int] = None
    staff_id: Optional[int] = None
    archived_path: Optional[str] = None
    departed: Optional[bool] = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class UpgradeOutcome:
    key: str
    status: str
    detail: str
    agent_id: Optional[int] = None
    workspace_key: str = ""
    source: str = ""
    ref: Optional[str] = None
    commit: Optional[str] = None
    sha256: str = ""
    files_replaced: list[str] = field(default_factory=list)
    files_removed: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# Source — a local directory or a git URL
# ---------------------------------------------------------------------------


@dataclass
class PackageSource:
    """The fetched package folder + where it came from."""

    folder: Path
    source: str
    ref: Optional[str]
    commit: Optional[str]
    temporary: Optional[Path] = None

    def close(self) -> None:
        if self.temporary is not None:
            shutil.rmtree(self.temporary, ignore_errors=True)


def _git(cwd: Path, *args: str) -> Optional[str]:
    """Run git in `cwd`; the stripped stdout on success, None on any failure."""
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True,
            text=True,
            timeout=120,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _is_git_url(text: str) -> bool:
    return text.startswith(
        ("http://", "https://", "git@", "ssh://", "git://", "file://")
    ) or text.endswith(".git")


_SCP_GIT_URL = re.compile(r"^[^@\s/]+@[^:\s/]+:.+$")


def canonical_source(url: str) -> str:
    """The canonical form of a package source — one name for one origin.

    A local clone of a repo and its GitHub URL must name the SAME source: the lockfile and
    the staff claim both key on it (the desk's claim is idempotent on `(source, handle)`), so
    `git@github.com:Owner/Repo.git`, `https://github.com/Owner/Repo.git` and
    `https://GitHub.com/owner/repo/` all canonicalise to `https://github.com/owner/repo`.
    Case is folded (host and path — the desk folds too) and the trailing `.git` / slash drop.
    A `file://` URL keeps its scheme; a non-URL string (a local directory) is returned
    unchanged by this helper — a caller with a git worktree passes its origin URL instead.
    """
    text = (url or "").strip()
    if not text:
        return ""
    if _SCP_GIT_URL.match(text):
        host, _, path = text.partition("@")[2].partition(":")
        text = f"https://{host}/{path}"
    parsed = urlparse(text)
    if parsed.scheme in ("http", "https", "ssh", "git"):
        host = (parsed.hostname or "").lower()
        if parsed.port:
            host = f"{host}:{parsed.port}"
        path = parsed.path.rstrip("/")
        if path.endswith(".git"):
            path = path[: -len(".git")]
        scheme = "https" if parsed.scheme in ("ssh", "git") else parsed.scheme
        return f"{scheme}://{host}{path.lower()}"
    if parsed.scheme == "file":
        return text.rstrip("/").removesuffix(".git").lower()
    return text.rstrip("/").removesuffix(".git") or text


def _origin_url(folder: Path) -> Optional[str]:
    """A git worktree's origin remote URL, if it has one."""
    return _git(folder, "remote", "get-url", "origin")


def _git_clone(source: str, target: Path, ref: Optional[str]) -> Optional[str]:
    """Clone `source` into `target`; with `ref`, try it as a branch/tag first.

    Returns None on success, or the trimmed stderr of the failure. A tag or branch clones
    shallow; a raw commit sha is checked out of a full clone (depth-1 cannot reach it).
    """
    def run(args: list[str]) -> Optional[str]:
        try:
            result = subprocess.run(
                ["git", "clone", "--quiet", *args, source, str(target)],
                capture_output=True,
                text=True,
                timeout=300,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return str(exc)
        return None if result.returncode == 0 else (result.stderr or result.stdout).strip()

    if ref:
        error = run(["--depth", "1", "--branch", ref])
        if error is None:
            return None
        shutil.rmtree(target, ignore_errors=True)
        error = run([])
        if error is not None:
            return error
        if _git(target, "checkout", "--quiet", ref) is None:
            return f"checkout of {ref!r} failed"
        return None

    return run(["--depth", "1"])


def open_source(source: str, ref: Optional[str] = None) -> PackageSource:
    """Locate the package folder: a local directory (read in place) or a git URL (cloned).

    Raises ValueError with the reason for anything that cannot be fetched.
    """
    raw = (source or "").strip()
    if not raw:
        raise ValueError("install source is empty — pass a package directory or a git URL")

    candidate = Path(os.path.expanduser(raw))  # path-ok: the user's install source argument, not an app path
    if candidate.is_dir():
        folder = candidate.resolve()
        commit = _git(folder, "rev-parse", "HEAD")
        effective_ref = ref or _git(folder, "describe", "--tags", "--exact-match", "HEAD")
        origin = _origin_url(folder)
        source = canonical_source(origin) if origin else str(folder)
        return PackageSource(folder=folder, source=source, ref=effective_ref, commit=commit)

    if _is_git_url(raw):
        temporary = Path(tempfile.mkdtemp(prefix="cogitate-pkg-"))
        target = temporary / "package"
        error = _git_clone(raw, target, ref)
        if error is not None:
            shutil.rmtree(temporary, ignore_errors=True)
            raise ValueError(f"could not fetch {raw}: {error}")
        commit = _git(target, "rev-parse", "HEAD")
        return PackageSource(
            folder=target,
            source=canonical_source(raw),
            ref=ref,
            commit=commit,
            temporary=temporary,
        )

    raise ValueError(
        f"install source {raw!r} is not a directory or a git URL "
        "(https://…, git@…, or a local package folder)"
    )


# ---------------------------------------------------------------------------
# The package digest — what the lockfile records
# ---------------------------------------------------------------------------


def _package_files(folder: Path) -> list[Path]:
    """Every file in the package folder, relative, sorted, without `.git/`."""
    files: list[Path] = []
    for path in sorted(folder.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(folder)
        if any(part == ".git" for part in rel.parts):
            continue
        files.append(rel)
    return files


def package_digest(folder: Path) -> str:
    """sha256 over the package's files: each relative path + its bytes, in sorted order."""
    digest = hashlib.sha256()
    for rel in _package_files(folder):
        digest.update(rel.as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update((folder / rel).read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# The application: its address (from the host's wiring) and its manifest
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ApplicationAddress:
    """The application an install claims a staff card from."""

    base_url: str
    version: Optional[str] = None
    name: str = ""


def _stored_entity_id(tool_id: str) -> str:
    return str(tool_id).replace("-", "")


def _origin(url: str) -> Optional[str]:
    parsed = urlparse(url)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return None


async def _required_kits(db, names: tuple[str, ...]) -> list[Collection]:
    """The kits `requires.kits` names — refusing the missing ones by name."""
    kits: list[Collection] = []
    missing: list[str] = []
    for name in names:
        kit = (
            await db.execute(
                select(Collection).where(
                    Collection.name == name, Collection.entity_type == "tool"
                )
            )
        ).scalars().first()
        if kit is None:
            missing.append(name)
        else:
            kits.append(kit)
    if missing:
        raise ValueError(
            f"required kit {missing[0]!r} is not installed on this host"
            + (f" (also missing: {', '.join(missing[1:])})" if len(missing) > 1 else "")
            + " — install the application first: scripts/core/provision_app.py --app <base URL>"
        )
    return kits


async def _origins_of_kits(db, kits: list[Collection]) -> set[str]:
    """The origins the kits' declarative tools point at — the application's address."""
    if not kits:
        return set()
    endpoints = (
        await db.execute(select(ToolModel).where(ToolModel.endpoint.is_not(None)))
    ).scalars().all()
    by_id = {_stored_entity_id(tool.id): tool for tool in endpoints}
    origins: set[str] = set()
    for kit in kits:
        member_ids = (
            await db.execute(
                select(CollectionItem.entity_id).where(CollectionItem.collection_id == kit.id)
            )
        ).scalars().all()
        for member in member_ids:
            tool = by_id.get(str(member))
            if tool is None or not tool.endpoint:
                continue
            origin = _origin(tool.endpoint)
            if origin:
                origins.add(origin)
    return origins


async def _check_application(base_url: str, requires: Requires) -> ApplicationAddress:
    """Read the application's manifest and check `requires.desk` against its version."""
    base = base_url.rstrip("/")
    url = f"{base}/api/manifest"
    try:
        async with make_desk_client() as http:
            response = await http.get(url)
            response.raise_for_status()
            manifest = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ValueError(f"application at {base} is not reachable: {exc}") from exc
    if not isinstance(manifest, dict):
        raise ValueError(f"{url} did not return a JSON manifest")

    application = manifest.get("application") or {}
    name = str(application.get("name") or application.get("key") or "application")
    version = str(application.get("version") or "").strip()
    if requires.desk:
        if not version:
            raise ValueError(
                f"application at {base} declares no version — cannot check "
                f"requires.desk {requires.desk!r}"
            )
        try:
            satisfied = version_satisfies(version, requires.desk)
        except ValueError as exc:
            raise ValueError(f"the application at {base} reports {version!r}: {exc}") from exc
        if not satisfied:
            raise ValueError(
                f"requires desk {requires.desk}, the application at {base} is {version}"
            )
    return ApplicationAddress(base_url=base, version=version or None, name=name)


async def resolve_application(
    db, requires: Requires, *, explicit: Optional[str] = None
) -> Optional[ApplicationAddress]:
    """Where the application is: `--app` wins; else the required kits' tool endpoints.

    None when the package needs no application (no `requires.desk` and no required kit
    carrying an HTTP endpoint). Raises ValueError with the reason otherwise.
    """
    kits = await _required_kits(db, requires.kits)
    if explicit:
        return await _check_application(explicit, requires)

    origins = await _origins_of_kits(db, kits)
    if len(origins) > 1:
        raise ValueError(
            f"the required kits name tools at several addresses ({', '.join(sorted(origins))}) "
            "— pass --app <base URL>"
        )
    if not origins:
        if requires.desk:
            names = ", ".join(repr(name) for name in requires.kits) or "(none)"
            raise ValueError(
                f"no application address: the required kit(s) {names} carry no HTTP tool "
                "endpoint — pass --app <base URL>"
            )
        return None
    return await _check_application(next(iter(origins)), requires)


# ---------------------------------------------------------------------------
# The staff claim (the press pass)
# ---------------------------------------------------------------------------


async def claim_staff_record(
    base_url: str, package: ShippedAgent, *, source: str
) -> dict[str, Any]:
    """Claim the package's staff card — idempotent on (source, handle) at the desk."""
    url = f"{base_url.rstrip('/')}/api/staff"
    payload = {
        "handle": package.key,
        "name": package.name,
        "bio": package.description,
        "face": package.face,
        "kind": "agent",
        "source": source,
    }
    try:
        async with make_desk_client() as http:
            response = await http.post(url, json=payload)
            response.raise_for_status()
            card = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ValueError(f"staff claim at {url} failed: {exc}") from exc
    if not isinstance(card, dict) or not isinstance(card.get("staff_id"), int):
        raise ValueError(f"{url} returned no staff_id")
    return card


async def notify_departure(base_url: str, staff_id: int) -> bool:
    """Best-effort departure notice — a status change; the desk keeps the record."""
    url = f"{base_url.rstrip('/')}/api/staff/{staff_id}/depart"
    try:
        async with make_desk_client() as http:
            response = await http.post(url)
            response.raise_for_status()
        return True
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("departure notice for staff %s failed at %s — %s", staff_id, url, exc)
        return False


# ---------------------------------------------------------------------------
# The workspace: the package-owned files and the lockfile
# ---------------------------------------------------------------------------


def _read_json(path: Path) -> Optional[dict[str, Any]]:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_lockfile(workspace: Path) -> Optional[dict[str, Any]]:
    return _read_json(workspace / LOCK_FILE)


def read_staff(workspace: Path) -> Optional[dict[str, Any]]:
    return _read_json(workspace / STAFF_FILE)


def _install_face(folder: Path, package: ShippedAgent) -> Optional[str]:
    """Copy the package's face into the served image store; its serving URL.

    Namespaced by the package key (`<key>-<face>`) so two packages may both ship a
    `face.png` without colliding.
    """
    if not package.face:
        return None
    source = folder / package.face
    if not source.is_file():
        logger.warning(
            "package %s names face %r but the file is missing — faceless",
            package.key,
            package.face,
        )
        return None
    store = Path(get_settings().profile_images_dir)
    store.mkdir(parents=True, exist_ok=True)
    target = store / f"{package.key}-{package.face}"
    shutil.copy2(source, target)
    # THE URL CARRIES THE CONTENT'S FINGERPRINT (2026-12-28): the served name is
    # stable (`<key>-<face>`), so after an upgrade the browser kept showing the
    # old portrait at the same URL — a cached image, not the new one. The digest
    # changes whenever the package ships a different image.
    digest = hashlib.sha256(target.read_bytes()).hexdigest()[:12]
    return f"/static/{target.name}?v={digest}"


def _apply_package_files(
    folder: Path,
    package: ShippedAgent,
    workspace: Path,
    *,
    previous_owned: Optional[list[str]] = None,
) -> tuple[list[str], list[str], dict[str, str]]:
    """Write the files the package owns; returns (owned, removed, starters).

    The owned set is: `persona.md`, every `macros/*.json`, and the pinned `skills/` files.
    Runtime state (`state.json`, beats, grown skills) is never among them. `removed` names
    previously owned files the new package no longer ships — upgrade drops only those.

    The package's DEFAULT BEAT SHEETS (`news-beats/*.md`) are copied when the file is ABSENT
    — starter substance the package ships; a sheet that exists in the workspace (the agent's
    or the user's runtime beat) is never overwritten, and beats are never in `owned_files`.
    `starters` maps each file this call copied (relative path -> sha256 as copied), so the
    lockfile records which `news-beats/` files are untouched package starters.
    """
    workspace.mkdir(parents=True, exist_ok=True)
    owned: list[str] = []

    persona_path = workspace / "persona.md"
    persona_path.write_text(package.persona, encoding="utf-8")
    owned.append("persona.md")

    macros_dir = folder / "macros"
    if macros_dir.is_dir():
        target_dir = workspace / "macros"
        target_dir.mkdir(exist_ok=True)
        for source in sorted(p for p in macros_dir.glob("*.json") if p.is_file()):
            shutil.copy2(source, target_dir / source.name)
            owned.append(f"macros/{source.name}")

    skills_dir = folder / "skills"
    if skills_dir.is_dir():
        target_root = workspace / "skills"
        target_root.mkdir(exist_ok=True)
        for source in sorted(p for p in skills_dir.rglob("*") if p.is_file()):
            rel = source.relative_to(skills_dir)
            target = target_root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            owned.append(f"skills/{rel.as_posix()}")

    starters: dict[str, str] = {}
    beats_dir = folder / "news-beats"
    if beats_dir.is_dir():
        beats_target = workspace / "news-beats"
        for source in sorted(p for p in beats_dir.glob("*.md") if p.is_file()):
            target = beats_target / source.name
            if target.exists():
                continue  # a runtime sheet is the reporter's — a starter never overwrites it
            beats_target.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            starters[f"news-beats/{source.name}"] = hashlib.sha256(
                target.read_bytes()
            ).hexdigest()

    removed: list[str] = []
    if previous_owned:
        for owned_rel in previous_owned:
            if not isinstance(owned_rel, str) or not owned_rel or owned_rel in owned:
                continue
            candidate = (workspace / owned_rel).resolve()
            try:
                candidate.relative_to(workspace.resolve())
            except ValueError:
                continue  # a lockfile path that escapes the workspace is not deleted
            if candidate.is_file():
                candidate.unlink()
            removed.append(owned_rel)
    return owned, removed, starters


def _lock_payload(
    package: ShippedAgent,
    source: PackageSource,
    digest: str,
    owned: list[str],
    workspace_key: str,
    *,
    installed_at: Optional[str] = None,
    upgraded_at: Optional[str] = None,
    starters: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "format_version": "1.0",
        "package": {
            "key": package.key,
            "name": package.name,
            "id": package.id,
            "parent_id": package.parent_id,
        },
        "source": source.source,
        "ref": source.ref,
        "commit": source.commit,
        "sha256": digest,
        "workspace_key": workspace_key,
        "owned_files": owned,
        "installed_at": installed_at or _now(),
    }
    if starters:
        # the untouched package starters (relative path -> sha256 as copied): the career
        # import's freshness test ignores beats/ files still matching these
        payload["starters"] = starters
    if upgraded_at:
        payload["upgraded_at"] = upgraded_at
    return payload


# ---------------------------------------------------------------------------
# Finding the row, applying the package to it
# ---------------------------------------------------------------------------


async def find_agent(db, key: str, name: Optional[str] = None) -> Optional[Agent]:
    """A live row that already IS this package — by workspace key, by its name, or its lockfile.

    The name match is case-folded: a row named `Lois` is the package whose handle is `lois`
    (the ruled adoption keeps its `reporter-probe` workspace key). The lockfile fallback
    covers the general case — an adopted row whose key matches neither its name nor its
    workspace key is still found by the package key the lockfile records.
    """
    clause = Agent.workspace_key == key
    if name:
        clause = clause | (func.lower(Agent.name) == name.lower())
    result = await db.execute(select(Agent).where(clause, Agent.deleted_at.is_(None)))
    found = result.scalars().first()
    if isinstance(found, Agent):
        return found

    root = _paths().agents_dir
    if not root.is_dir():
        return None
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        lock = read_lockfile(folder)
        if not lock or (lock.get("package") or {}).get("key") != key:
            continue
        row = (
            await db.execute(
                select(Agent).where(
                    Agent.workspace_key == folder.name, Agent.deleted_at.is_(None)
                )
            )
        ).scalars().first()
        if isinstance(row, Agent):
            return row
    return None


def _package_row_fields(package: ShippedAgent) -> dict[str, Any]:
    """The row fields the package owns — validated through the same schema the API uses."""
    from app.domain.agents.schemas import AgentUpdate

    validated = AgentUpdate(
        name=package.name,
        description=package.description,
        system_prompt=package.persona,
        skills=list(package.skills),
        tags=list(package.tags),
        parameters=package.parameters or None,
        llm_spec=package.llm_spec or None,
        execution_mode=package.execution_mode,
    )
    return validated.model_dump(exclude_unset=True)


async def _attach_kits(db, agent: Agent, package: ShippedAgent, requires: Requires) -> list[str]:
    """Attach the package's kits (by name) and every required kit. Returns kit names."""
    from app.domain.agent_kits.service import AgentKitService

    kits = AgentKitService(db)
    attached: list[str] = []
    for spec in package.kits:
        kit, unresolved = await ensure_kit(db, spec)
        if unresolved:
            logger.warning(
                "package %s: kit %r names tools this host does not carry — %s",
                package.key,
                spec.name,
                ", ".join(unresolved),
            )
        await kits.attach(agent.id, kit.id)
        attached.append(spec.name)
    for kit in await _required_kits(db, requires.kits):
        await kits.attach(agent.id, kit.id)
        attached.append(kit.name)
    return attached


# ---------------------------------------------------------------------------
# install
# ---------------------------------------------------------------------------


async def install_package(
    db,
    source: str,
    *,
    ref: Optional[str] = None,
    app: Optional[str] = None,
    adopt_archive: bool = False,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> InstallOutcome:
    """Install an agent package from `source` — created / present / rejected.

    `provider`/`model` are the explicit `--provider/--model` override (both together), checked
    against the provider's registered lists. Without them a package that declares
    `requires.model` (format 1.2) gets the first offer that meets the need; a pre-1.2 package
    keeps the legacy `chat` capability answer.
    """
    try:
        prepared = open_source(source, ref)
    except ValueError as exc:
        return InstallOutcome(key="", status=REJECTED, detail=str(exc), source=source)
    try:
        return await _install(
            db,
            prepared,
            app=app,
            adopt_archive=adopt_archive,
            provider=provider,
            model=model,
        )
    finally:
        prepared.close()


def _reject(source: str, detail: str, key: str = "", name: str = "") -> InstallOutcome:
    return InstallOutcome(
        key=key, status=REJECTED, detail=detail, name=name, source=source
    )


@dataclass
class _ServiceChoice:
    """The chat service decision for a NEW row — see `_choose_service`."""

    service: Optional[tuple[str, str]] = None
    source: str = ""
    alternatives: list[dict[str, str]] = field(default_factory=list)
    refusal: str = ""


async def _choose_service(
    db,
    requirement: Optional[ModelRequirement],
    provider: Optional[str],
    model: Optional[str],
) -> _ServiceChoice:
    """The chat service for a new row.

    Order: the explicit `--provider/--model` override (validated against the provider's
    registered lists), else the package's declared model need (`requires.model`, matched over
    the install's offers), else the legacy `chat` capability answer. A failure is returned as
    `refusal` so the caller rejects before anything is claimed.
    """
    if provider or model:
        override, reason = await service_override(db, provider, model)
        if override is None:
            return _ServiceChoice(refusal=f"model override: {reason}")
        return _ServiceChoice(service=override, source="override")

    if requirement is not None:
        match = await match_agent_model(db, requirement)
        if match.service is None:
            return _ServiceChoice(
                refusal=f"no model meets the package's model need — {match.reason}"
            )
        return _ServiceChoice(
            service=match.service,
            source="matched",
            alternatives=[{"provider": p, "model": m} for p, m in match.alternatives],
        )

    service, reason = await resolve_chat_service(db)
    if service is None:
        try:
            from app.domain.providers.capabilities import unresolved_statement

            statement = unresolved_statement("chat", reason)
        except Exception:  # noqa: BLE001 — the reason itself is still reportable
            statement = f"no chat service resolves ({reason})"
        return _ServiceChoice(refusal=f"no chat service: {statement}")
    return _ServiceChoice(service=service, source="capability")


async def _install(
    db,
    prepared: PackageSource,
    *,
    app: Optional[str],
    adopt_archive: bool = False,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> InstallOutcome:
    try:
        package = read_package(prepared.folder, check_folder_name=False)
    except (ValueError, OSError) as exc:
        return _reject(prepared.source, str(exc))

    try:
        await _required_kits(db, package.requires.kits)
        address = await resolve_application(db, package.requires, explicit=app)
    except ValueError as exc:
        return _reject(prepared.source, str(exc), package.key, package.name)

    existing = await find_agent(db, package.key, package.name)
    if existing is not None:
        workspace = _paths().agents_dir / (existing.workspace_key or package.key)
        lock = read_lockfile(workspace)
        if lock is not None:
            return InstallOutcome(
                key=package.key,
                status=PRESENT,
                detail=(
                    f"already installed — agent #{existing.id}, workspace "
                    f"{existing.workspace_key!r}, source {lock.get('source')}"
                ),
                name=package.name,
                agent_id=existing.id,
                workspace_key=existing.workspace_key or "",
                staff_id=(read_staff(workspace) or {}).get("staff_id"),
                source=prepared.source,
                ref=lock.get("ref"),
                commit=lock.get("commit"),
                sha256=str(lock.get("sha256") or ""),
                lockfile=str(workspace / LOCK_FILE),
            )

    # New install: a chat service must resolve before anything is claimed or written (the
    # install's own answer, never invented) — a refused install leaves no card at the desk.
    # Order: the --provider/--model override, the package's declared model need (format 1.2),
    # then the legacy `chat` capability answer (pre-1.2 packages).
    choice = _ServiceChoice()
    if existing is None:
        choice = await _choose_service(db, package.requires.model, provider, model)
        if choice.service is None:
            return _reject(prepared.source, choice.refusal, package.key, package.name)

    # Claim the staff card BEFORE any row or file is written: a refused claim leaves nothing.
    card: Optional[dict[str, Any]] = None
    if address is not None:
        try:
            card = await claim_staff_record(address.base_url, package, source=prepared.source)
        except ValueError as exc:
            return _reject(prepared.source, str(exc), package.key, package.name)
    staff_id = int(card["staff_id"]) if card is not None else None

    adopted = existing is not None
    workspace_key = (
        (existing.workspace_key or package.key) if existing is not None else package.key
    )
    archive, archive_basis = find_archive(
        package, staff_id, prepared.source, adopt=adopt_archive
    )
    archive_attached: Optional[str] = None

    try:
        if existing is not None:
            agent = existing
            # ADOPTION IS AS-IS (the ruled wording: "Bob adopts as-is"): the row's own
            # configuration — prompt, skills, sampling, budget — is never rewritten by an
            # adoption; only a field the row is missing is filled from the package.
            fills: dict[str, Any] = {}
            if not agent.description:
                fills["description"] = package.description
            if not agent.system_prompt:
                fills["system_prompt"] = package.persona
            if not agent.skills:
                fills["skills"] = list(package.skills)
            if not agent.tags:
                fills["tags"] = list(package.tags)
            if fills:
                from app.domain.agents.schemas import AgentUpdate

                validated = AgentUpdate(**fills).model_dump(exclude_unset=True)
                for field_name, value in validated.items():
                    setattr(agent, field_name, value)
                await db.flush()
                await db.refresh(agent)
        else:
            if choice.service is None:  # refused above — narrowed for the type checker
                return _reject(prepared.source, "no chat service", package.key, package.name)
            row_provider, row_model = choice.service
            agent = await get_agent_repository(db).create_agent(
                {
                    "name": package.name,
                    "description": package.description,
                    "provider": row_provider,
                    "model": row_model,
                    "system_prompt": package.persona,
                    "skills": list(package.skills),
                    "tags": list(package.tags),
                    "parameters": package.parameters or None,
                    "llm_spec": package.llm_spec or None,
                    "execution_mode": package.execution_mode,
                    "profile_image_url": _install_face(prepared.folder, package),
                    "workspace_key": package.key,
                }
            )
            workspace_key = agent.workspace_key or package.key
        agent_id = agent.id
        workspace = _paths().agents_dir / workspace_key

        # A reinstall of the same staff record reattaches the archive before the defaults
        # are reapplied, so the runtime state it carries wins over a fresh scaffold.
        if archive is not None and archive.is_dir():
            workspace.mkdir(parents=True, exist_ok=True)
            for child in sorted(archive.iterdir()):
                target = workspace / child.name
                if child.is_dir():
                    shutil.copytree(child, target, dirs_exist_ok=True)
                else:
                    shutil.copy2(child, target)
            (workspace / ARCHIVE_FILE).unlink(missing_ok=True)
            shutil.rmtree(archive, ignore_errors=True)
            archive_attached = f"{archive} ({archive_basis})"

        previous_owned: Optional[list[str]] = None
        previous_lock = read_lockfile(workspace)
        if previous_lock and isinstance(previous_lock.get("owned_files"), list):
            previous_owned = [str(p) for p in previous_lock["owned_files"]]
        previous_starters = (
            dict(previous_lock.get("starters") or {})
            if previous_lock and isinstance(previous_lock.get("starters"), dict)
            else {}
        )

        from app.domain.agents.workspace import scaffold

        scaffold(agent)
        owned, _removed, starters_written = _apply_package_files(
            prepared.folder, package, workspace, previous_owned=previous_owned
        )
        starters = {**previous_starters, **starters_written}
        await _attach_kits(db, agent, package, package.requires)

        if staff_id is not None and address is not None:
            _write_json(
                workspace / STAFF_FILE,
                {
                    "staff_id": staff_id,
                    "handle": package.key,
                    "name": package.name,
                    "source": prepared.source,
                    "application": address.name,
                    "base_url": address.base_url,
                    "claimed_at": _now(),
                },
            )

        digest = package_digest(prepared.folder)
        installed_at = (previous_lock or {}).get("installed_at")
        _write_json(
            workspace / LOCK_FILE,
            _lock_payload(
                package,
                prepared,
                digest,
                owned,
                workspace_key,
                installed_at=str(installed_at) if installed_at else None,
                starters=starters,
            ),
        )

        # A reinstall clears the uninstall marker.
        marker = await db.get(SystemFlag, f"{UNINSTALLED_PREFIX}{package.key}")
        if marker is not None:
            await db.delete(marker)

        await db.flush()
        await db.commit()
    except ValueError as exc:
        await db.rollback()
        return _reject(prepared.source, str(exc), package.key, package.name)
    except Exception as exc:  # noqa: BLE001 — reported, never swallowed
        await db.rollback()
        return _reject(
            prepared.source, f"install failed: {exc}", package.key, package.name
        )

    detail = (
        f"adopted agent #{agent_id} (workspace {workspace_key!r})"
        if adopted
        else f"agent #{agent_id} — workspace {workspace_key!r}"
    )
    if staff_id is not None:
        detail += f"; staff card #{staff_id}"
    if archive_attached:
        detail += f"; archive reattached ({archive_basis})"
    return InstallOutcome(
        key=package.key,
        status=CREATED if not adopted else PRESENT,
        detail=detail,
        name=package.name,
        agent_id=agent_id,
        workspace_key=workspace_key,
        staff_id=staff_id,
        adopted=adopted,
        source=prepared.source,
        ref=prepared.ref,
        commit=prepared.commit,
        sha256=digest,
        lockfile=str(workspace / LOCK_FILE),
        archive_attached=archive_attached,
        service=(
            {
                "provider": choice.service[0],
                "model": choice.service[1],
                "source": choice.source,
            }
            if choice.service is not None
            else None
        ),
        alternatives=choice.alternatives,
    )


# ---------------------------------------------------------------------------
# uninstall / upgrade
# ---------------------------------------------------------------------------


def _archive_path(staff_id: Optional[int]) -> Optional[Path]:
    if staff_id is None:
        return None
    return _paths().agent_archive_dir / f"staff-{staff_id}"


def _archive_record(workspace: Path, *, staff_id: Optional[int]) -> dict[str, Any]:
    """The card that rides INSIDE an archive — how a reinstall finds its career by
    registration id even when the desk's staff record is not the one that archived it."""
    lock = read_lockfile(workspace) or {}
    package = lock.get("package") or {}
    return {
        "id": package.get("id"),
        "parent_id": package.get("parent_id"),
        "handle": package.get("key") or workspace.name,
        "staff_id": staff_id,
        "source": lock.get("source"),
        "archived_at": _now(),
    }


def find_archive(
    package: ShippedAgent,
    staff_id: Optional[int],
    source: str,
    *,
    adopt: bool = False,
) -> tuple[Optional[Path], str]:
    """The archive to reattach: the staff record's own first, then the registration id's.

    A same-source registration-id match is preferred; a registration-id match from a
    DIFFERENT source is a fork as far as the host can tell — it is logged and NOT attached
    unless `adopt` is set (the flagged, never-silent rule).
    """
    direct = _archive_path(staff_id) if staff_id is not None else None
    if direct is not None and direct.is_dir():
        return direct, "staff record"

    root = _paths().agent_archive_dir
    if not package.id or not root.is_dir():
        return None, ""
    canonical = canonical_source(source)
    differing: Optional[Path] = None
    for folder in sorted(p for p in root.iterdir() if p.is_dir()):
        meta = _read_json(folder / ARCHIVE_FILE)
        if not meta or meta.get("id") != package.id:
            continue
        archived_source = str(meta.get("source") or "")
        if canonical_source(archived_source) == canonical:
            return folder, "registration id"
        if differing is None:
            differing = folder
            logger.warning(
                "archive %s carries the registration id of %s but comes from %r — a fork? "
                "not reattached (pass --adopt-archive to attach it deliberately)",
                folder.name,
                package.key,
                archived_source or "(unknown source)",
            )
    if differing is not None and adopt:
        return differing, "registration id (adopted from another source)"
    return None, ""


def _free_path(target: Path) -> Path:
    """`target` if free, else `target-2`, `target-3`, … — never clobber an archive."""
    if not target.exists():
        return target
    n = 2
    while (candidate := target.with_name(f"{target.name}-{n}")).exists():
        n += 1
    return candidate


async def uninstall_package(
    db,
    key: str,
    *,
    app: Optional[str] = None,
) -> UninstallOutcome:
    """Uninstall the package for `key`: depart notice, archive by staff_id, row gone, marker."""
    key = (key or "").strip()
    if not key:
        return UninstallOutcome(key="", status=REJECTED, detail="uninstall key is empty")

    agent = await find_agent(db, key, key)
    marker = await db.get(SystemFlag, f"{UNINSTALLED_PREFIX}{key}")
    if agent is None:
        detail = "already uninstalled — no agent row" if marker is not None else f"no agent for {key!r}"
        return UninstallOutcome(key=key, status=ABSENT, detail=detail)

    workspace_key = agent.workspace_key or key
    workspace = _paths().agents_dir / workspace_key
    staff = read_staff(workspace) or {}
    staff_id = staff.get("staff_id") if isinstance(staff.get("staff_id"), int) else None
    base_url = app or staff.get("base_url")

    departed: Optional[bool] = None
    if staff_id is not None and isinstance(base_url, str) and base_url:
        departed = await notify_departure(base_url, int(staff_id))

    archived_path: Optional[str] = None
    if workspace.is_dir():
        root = _paths().agent_archive_dir
        root.mkdir(parents=True, exist_ok=True)
        _write_json(workspace / ARCHIVE_FILE, _archive_record(workspace, staff_id=staff_id))
        target = _free_path(root / (f"staff-{staff_id}" if staff_id is not None else workspace_key))
        shutil.move(str(workspace), str(target))
        archived_path = str(target)

    try:
        await get_agent_repository(db).hard_delete_agent(agent.id)
    except Exception as exc:  # noqa: BLE001
        await db.rollback()
        return UninstallOutcome(
            key=key, status=REJECTED, detail=f"uninstall failed: {exc}", agent_id=agent.id
        )

    if marker is None:
        db.add(SystemFlag(key=f"{UNINSTALLED_PREFIX}{key}", value=str(staff_id or "")))
    await db.flush()
    await db.commit()

    detail = f"agent #{agent.id} removed"
    if staff_id is not None:
        detail += f"; staff card #{staff_id} " + ("departed" if departed else "departure not confirmed")
    if archived_path:
        detail += f"; workspace archived at {archived_path}"
    logger.info("uninstalled package %s — %s", key, detail)
    return UninstallOutcome(
        key=key,
        status=UNINSTALLED,
        detail=detail,
        agent_id=agent.id,
        staff_id=staff_id,
        archived_path=archived_path,
        departed=departed,
    )


async def upgrade_package(
    db,
    key: str,
    *,
    source: Optional[str] = None,
    ref: Optional[str] = None,
    app: Optional[str] = None,
) -> UpgradeOutcome:
    """Upgrade the installed package for `key` — package-owned files only."""
    key = (key or "").strip()
    if not key:
        return UpgradeOutcome(key="", status=REJECTED, detail="upgrade key is empty")

    agent = await find_agent(db, key, key)
    if agent is None:
        return UpgradeOutcome(key=key, status=REJECTED, detail=f"no agent for {key!r}")
    workspace_key = agent.workspace_key or key
    workspace = _paths().agents_dir / workspace_key
    lock = read_lockfile(workspace)
    if lock is None:
        return UpgradeOutcome(
            key=key,
            status=REJECTED,
            detail=(
                f"agent #{agent.id} was not installed by the package installer "
                "(no package.lock.json) — nothing to upgrade"
            ),
            agent_id=agent.id,
            workspace_key=workspace_key,
        )

    origin = source or str(lock.get("source") or "")
    try:
        prepared = open_source(origin, ref)
    except ValueError as exc:
        return UpgradeOutcome(key=key, status=REJECTED, detail=str(exc), source=origin)
    try:
        return await _upgrade(db, agent, workspace, lock, prepared, app=app)
    finally:
        prepared.close()


def _record_provenance(
    workspace: Path, lock: dict[str, Any], prepared: PackageSource
) -> list[str]:
    """Write the resolved source/ref/commit into a lockfile whose digest is unchanged.

    The lockfile records WHERE the installed files came from; when the content is
    identical only those fields can be new. A field is written only when the resolved
    value is present and differs from the recorded one, so a repeat run rewrites
    nothing. Returns the field names written (empty when there was nothing to record).
    """
    resolved = {
        "source": prepared.source,
        "ref": prepared.ref,
        "commit": prepared.commit,
    }
    changed = {
        name: value
        for name, value in resolved.items()
        if value and lock.get(name) != value
    }
    if not changed:
        return []
    lock.update(changed)
    _write_json(workspace / LOCK_FILE, lock)
    return sorted(changed)


async def _upgrade(
    db,
    agent: Agent,
    workspace: Path,
    lock: dict[str, Any],
    prepared: PackageSource,
    *,
    app: Optional[str],
) -> UpgradeOutcome:
    key = str(lock.get("package", {}).get("key") or agent.workspace_key or agent.name)
    try:
        package = read_package(prepared.folder, check_folder_name=False)
        address = await resolve_application(db, package.requires, explicit=app)
    except (ValueError, OSError) as exc:
        return UpgradeOutcome(key=key, status=REJECTED, detail=str(exc), source=prepared.source)

    digest = package_digest(prepared.folder)
    if digest == lock.get("sha256"):
        # The FILES are already installed — only the record of where they came from can
        # move. A tag cut after the install (the character repos carried none: `ref: null`)
        # or a `--source` naming the same bytes leaves the digest unchanged, so the ref
        # the operator asked for is written here rather than lost with no upgrade.
        already = str(lock.get("ref") or lock.get("commit") or digest)[:12]
        recorded = _record_provenance(workspace, lock, prepared)
        detail = f"already at {already}"
        if recorded:
            detail = f"{detail} — recorded {', '.join(recorded)}"
        return UpgradeOutcome(
            key=key,
            status=PRESENT,
            detail=detail,
            agent_id=agent.id,
            workspace_key=agent.workspace_key or "",
            source=prepared.source,
            ref=lock.get("ref"),
            commit=lock.get("commit"),
            sha256=digest,
        )

    # Refresh the staff card when the package carries one (best-effort on upgrade).
    staff = read_staff(workspace) or {}
    if address is not None and isinstance(staff.get("staff_id"), int):
        try:
            card = await claim_staff_record(address.base_url, package, source=prepared.source)
            staff["staff_id"] = int(card["staff_id"])
            staff["name"] = package.name
            _write_json(workspace / STAFF_FILE, staff)
        except ValueError as exc:
            logger.warning("upgrade of %s: staff re-claim failed — %s", key, exc)

    try:
        for field_name, value in _package_row_fields(package).items():
            setattr(agent, field_name, value)
        face_url = _install_face(prepared.folder, package)
        if face_url:
            agent.profile_image_url = face_url
        await db.flush()
        await db.refresh(agent)

        from app.domain.agents.workspace import scaffold

        scaffold(agent)
        previous_owned = [
            str(p) for p in (lock.get("owned_files") or []) if isinstance(p, str)
        ]
        previous_starters = (
            dict(lock.get("starters") or {})
            if isinstance(lock.get("starters"), dict)
            else {}
        )
        owned, removed, starters_written = _apply_package_files(
            prepared.folder, package, workspace, previous_owned=previous_owned
        )
        starters = {**previous_starters, **starters_written}
        await _attach_kits(db, agent, package, package.requires)

        _write_json(
            workspace / LOCK_FILE,
            _lock_payload(
                package,
                prepared,
                digest,
                owned,
                agent.workspace_key or key,
                installed_at=str(lock.get("installed_at") or _now()),
                upgraded_at=_now(),
                starters=starters,
            ),
        )
        await db.flush()
        await db.commit()
    except Exception as exc:  # noqa: BLE001
        await db.rollback()
        return UpgradeOutcome(
            key=key,
            status=REJECTED,
            detail=f"upgrade failed: {exc}",
            agent_id=agent.id,
            workspace_key=agent.workspace_key or "",
            source=prepared.source,
        )

    return UpgradeOutcome(
        key=key,
        status=UPGRADED,
        detail=(
            f"agent #{agent.id} upgraded — {len(owned)} package-owned file(s), "
            f"{len(removed)} removed; runtime state untouched"
        ),
        agent_id=agent.id,
        workspace_key=agent.workspace_key or "",
        source=prepared.source,
        ref=prepared.ref,
        commit=prepared.commit,
        sha256=digest,
        files_replaced=owned,
        files_removed=removed,
    )
