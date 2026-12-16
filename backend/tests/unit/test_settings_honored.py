"""THE SETTINGS-HONOURED GUARD — a Settings field is honoured, not shadowed.

The sweep this file pins (THE HARDCODED-VALUES SWEEP):

- a **literal** that repeats a concern a `Settings` field owns makes the
  configuration look as if it governs and does not. The measured cases: the
  backend's own address was `http://localhost:8000` in a dozen call sites while
  the port came from `COGITATE_BACKEND_PORT`; the ingest child logged at
  `logging.INFO` while `LOG_LEVEL` governed the app; the ghost-DB allow-list
  named `data/cogitate_docs_en.db` while `DOCUMENTS_DATABASE_URL` placed it.
  The fix is ONE resolver (`app.core.config.backend_base_url`), one setting
  read per site — the literals are gone, and this file keeps them gone.
- a **Settings field nothing reads** is the same lie in reverse ("configuration
  appears to govern"). The fields with no reader in the tree are an explicit
  allowlist below, each with its reason; a new dead field fails here until it is
  wired or listed.

The source is read through `Paths.root` (never a `__file__` climb — the repo's
own pathing guard refuses those, in tests too). Docstrings are excluded: the
`curl http://localhost:8000/...` examples in an API docstring are prose, not a
call site.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from app.core.config import Paths, Settings

REPO = Path(str(Paths.root))
APP = REPO / "backend" / "app"

#: Settings fields with NO reader outside config.py — the known-inert list.
#: EMPTY on purpose: every dead field was removed (or wired) by the ruling of
#: the hardcoded-values sweep. A new dead field fails the test below until it
#: is wired or deleted — do not add to this table without saying which.
KNOWN_INERT: dict[str, str] = {}

#: A backend self-call hardcoded to the default port. The one resolver is
#: `backend_base_url()`; no other site composes its own address.
_BACKEND_ADDRESS = re.compile(r"(?:localhost|127\.0\.0\.1):8000\b")

_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
_LEVEL_NUMBERS = {10, 20, 30, 40, 50}


def _files() -> list[Path]:
    return sorted(
        p for p in APP.rglob("*.py") if "__pycache__" not in p.parts
    )


def _trees() -> list[tuple[Path, ast.AST]]:
    out: list[tuple[Path, ast.AST]] = []
    for path in _files():
        out.append((path, ast.parse(path.read_text(errors="ignore"))))
    return out


def _docstring_ids(tree: ast.AST) -> set[int]:
    """The id() of every docstring Constant node — prose, not code."""
    out: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                out.add(id(body[0].value))
    return out


def test_no_hardcoded_backend_address_literal():
    """No module composes the backend's own address from a `:8000` literal.

    `COGITATE_BACKEND_PORT=8100` must move every callback — the restart tool,
    the health probe, the tool handlers, the chat delegation path, and the
    conftest probe — because one resolver reads the launcher's port.
    """
    offenders: list[str] = []
    for path, tree in _trees():
        docs = _docstring_ids(tree)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in docs
                and _BACKEND_ADDRESS.search(node.value)
            ):
                rel = path.relative_to(REPO)
                offenders.append(f"{rel}:{node.lineno}: {node.value[:80]!r}")
    assert not offenders, (
        "a hardcoded backend address literal — use "
        "`app.core.config.backend_base_url()`:\n" + "\n".join(offenders)
    )


def test_no_literal_logging_level():
    """`logging.basicConfig`/`setLevel` take the level from `Settings.log_level`.

    The Phase C shape: a sibling subsystem with its own handler pinned to
    `INFO` while `LOG_LEVEL` governs the app. `logging_config` reads the
    setting through `getattr(logging, settings.log_level.upper())`; the ingest
    CLI does the same. A literal `logging.<LEVEL>` in either call fails here.
    """
    offenders: list[str] = []
    for path, tree in _trees():
        rel = path.relative_to(REPO)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if name not in ("setLevel", "basicConfig"):
                continue
            values: list[ast.AST] = list(node.args)
            values += [kw.value for kw in node.keywords if kw.arg == "level"]
            for value in values:
                bad = False
                if (
                    isinstance(value, ast.Attribute)
                    and isinstance(value.value, ast.Name)
                    and value.value.id == "logging"
                    and value.attr in _LEVELS
                ):
                    bad = True
                if (
                    isinstance(value, ast.Constant)
                    and (
                        (isinstance(value.value, str) and value.value.upper() in _LEVELS)
                        or (isinstance(value.value, int) and value.value in _LEVEL_NUMBERS)
                    )
                ):
                    bad = True
                if bad:
                    offenders.append(f"{rel}:{node.lineno}: {name}(...)")
    assert not offenders, (
        "a literal logging level shadows Settings.log_level — read the setting "
        "instead:\n" + "\n".join(offenders)
    )


def test_every_settings_field_is_consumed():
    """Every Settings field has a reader — or is on the explicit inert list.

    A field nothing reads is the configuration promising more than the code
    does (`PORT`/`HOST` before the backend-address resolver). The consumption
    test is source evidence, not a runtime probe: `settings.<field>`,
    `get_settings().<field>`, `getattr(get_settings(), "<field>")`, or a code
    string naming the field (`langfuse_config._setting("langfuse_base_url")`).
    """
    doc_consts: dict[Path, set[int]] = {}
    trees = _trees()
    for path, tree in trees:
        doc_consts[path] = _docstring_ids(tree)

    fields = set(Settings.model_fields)
    used: set[str] = set()

    for path, tree in trees:
        docs = doc_consts[path]
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in fields:
                owner = node.value
                if (
                    isinstance(owner, ast.Name)
                    and owner.id == "settings"
                ) or (
                    isinstance(owner, ast.Call)
                    and isinstance(owner.func, ast.Name)
                    and owner.func.id == "get_settings"
                ):
                    used.add(node.attr)
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and node.args
                and isinstance(node.args[0], ast.Call)
                and isinstance(node.args[0].func, ast.Name)
                and node.args[0].func.id == "get_settings"
                and len(node.args) > 1
                and isinstance(node.args[1], ast.Constant)
                and isinstance(node.args[1].value, str)
            ):
                used.add(node.args[1].value)
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in docs
                and node.value in fields
            ):
                used.add(node.value)

    inert = fields - used
    unexpected = sorted(inert - set(KNOWN_INERT))
    assert not unexpected, (
        "Settings field(s) with no reader — wire them or add a reason to "
        "KNOWN_INERT:\n" + "\n".join(unexpected)
    )
    stale = sorted(set(KNOWN_INERT) - inert)
    assert not stale, (
        "KNOWN_INERT lists field(s) that now HAVE a reader — drop them from "
        "the allowlist:\n" + "\n".join(stale)
    )


# ── the resolver itself ──────────────────────────────────────────────────────


def test_backend_base_url_follows_the_launcher_port(monkeypatch):
    monkeypatch.delenv("COGITATE_BACKEND_URL", raising=False)
    monkeypatch.setenv("COGITATE_BACKEND_PORT", "8100")
    from app.core.config import backend_base_url

    assert backend_base_url() == "http://localhost:8100"


def test_backend_base_url_prefers_the_documented_url_override(monkeypatch):
    monkeypatch.setenv("COGITATE_BACKEND_URL", "http://127.0.0.1:9100/")
    monkeypatch.setenv("COGITATE_BACKEND_PORT", "8100")
    from app.core.config import backend_base_url

    assert backend_base_url() == "http://127.0.0.1:9100"


def test_backend_port_falls_back_to_settings(monkeypatch):
    monkeypatch.delenv("COGITATE_BACKEND_PORT", raising=False)
    from app.core.config import backend_port, get_settings

    assert backend_port() == get_settings().port


def test_sqlite_file_path_understands_both_slash_forms(tmp_path):
    from app.core.config import sqlite_file_path

    absolute = tmp_path / "docs.db"
    assert sqlite_file_path(f"sqlite+aiosqlite:///{absolute}") == absolute
    assert sqlite_file_path("sqlite+aiosqlite:///relative.db") == Path("relative.db")
    assert sqlite_file_path("postgresql://host/db") is None


def test_integrity_ghost_scan_allows_the_configured_docs_db(tmp_path, monkeypatch):
    """`ghost_db_files` allows the DB the setting places, not the old default."""
    import sqlite3

    from app.core.config import get_settings
    from app.domain.audit.integrity import IntegrityAudit

    main_db = tmp_path / "main.db"
    sqlite3.connect(main_db).close()
    docs_db = tmp_path / "elsewhere-docs.db"
    docs_db.write_bytes(b"")  # under the 1 KB ghost threshold if not allowlisted

    monkeypatch.setenv(
        "DOCUMENTS_DATABASE_URL", f"sqlite+aiosqlite:///{docs_db}"
    )
    get_settings.cache_clear()
    findings = IntegrityAudit(main_db).ghost_db_files()
    assert all("elsewhere-docs.db" not in f.get("message", "") for f in findings)


# ── the per-domain caps and the served limits ────────────────────────────────


def test_upload_caps_are_settings_not_module_constants():
    """Attachments and STT read their cap from Settings, not module literals."""
    from app.api.v1 import stt_router
    from app.api.v1.chat import attachments_router

    assert not hasattr(attachments_router, "MAX_FILE_SIZE")
    assert not hasattr(stt_router, "AUDIO_MAX_BYTES")


async def test_upload_limits_endpoint_mirrors_settings():
    """`GET /settings/limits` serves the caps the frontend checks against."""
    from app.api.v1.settings.router import get_upload_limits
    from app.core.config import get_settings

    limits = await get_upload_limits()
    settings = get_settings()
    assert limits.max_upload_size == settings.max_upload_size
    assert limits.max_attachment_size == settings.max_attachment_size
    assert limits.max_audio_size == settings.max_audio_size
    assert limits.max_sound_upload_size == settings.max_sound_upload_size
    assert limits.allowed_image_types == list(settings.allowed_image_types)
    assert limits.allowed_sound_types == list(settings.allowed_sound_types)
    assert ".png" in limits.attachment_extensions
