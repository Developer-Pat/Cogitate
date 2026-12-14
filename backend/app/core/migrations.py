"""The schema's own history, applied on the way up.

`init_db()` is `Base.metadata.create_all`: it builds MISSING tables from the models
and never alters an existing one. A schema change that ships as a revision therefore
cannot reach a database that already exists — the loader then writes the new shape
into the old column and startup dies. That is not hypothetical: on 2026-12-13
`setup_picks.model_id` was still NOT NULL, `load_packaged` wrote a NULL local pick,
five starts failed and the backend was down while every gate stayed green.

ONE SEAM, AND IT IS THE LIFESPAN. It runs immediately after `init_db()` and before
the seeds, which is the order that failed. The lifespan is the only place every
entry path passes: the launcher, the bare `uvicorn app.main:app` that
`scripts/maintenance/recover_database.sh` points a user at, and the test suite's own
boot. `cogitate.sh` would have covered one of those three.

FORWARD ONLY, BY CONSTRUCTION. This module exposes no downgrade: the chain's
downgrades destroy data by design (`0002`'s deletes the picks it cannot keep). A
database sitting at a revision this code does not know is reported and left alone —
never "corrected" by guessing.

AN UNSTAMPED DATABASE IS STAMPED AT HEAD, NOT UPGRADED. `create_all` has just built
it from the models, so head is what it is, and replaying the baseline's 53
`create_table`s against tables that already exist would fail on the first one.
(Measured: the chain builds 53 of the model's 54 tables; `setup_picks` has no
revision at all. That gap is a tracked item — this module does not paper over it.)

NO INI FILE IS LOADED. `alembic.ini` carries a `[loggers]` block, and `env.py` calls
`fileConfig(config.config_file_name)`, whose default `disable_existing_loggers=True`
would switch off the application's own loggers in the middle of startup. A Config
built without a file leaves `config_file_name` as None, so that call is skipped and
the URL comes from `settings` exactly as it does for the CLI.
"""

import asyncio
import logging
from dataclasses import dataclass
from typing import Literal

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from alembic.util.exc import CommandError
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import NullPool

from app.core.config import Paths, get_settings

logger = logging.getLogger(__name__)

# Through the locator, never through __file__ arithmetic — `Paths` is the one place
# that knows where the tree is (see its docstring: the phantom-DB bug class).
_ALEMBIC_DIR = Paths().alembic_dir
_IGNORED_TABLES = {"alembic_version", "sqlite_sequence"}

Action = Literal["stamped", "upgraded", "at-head", "unknown-revision"]


@dataclass(frozen=True)
class SchemaRevision:
    """What the seam found and what it did — the evidence a start log carries."""

    from_rev: str | None
    to_rev: str
    action: Action

    def describe(self) -> str:
        if self.action == "stamped":
            return f"unstamped database — create_all built it, stamped {self.to_rev}"
        if self.action == "upgraded":
            return f"{self.from_rev} -> {self.to_rev}"
        if self.action == "unknown-revision":
            return (
                f"database is at {self.from_rev}, which this code does not know — "
                "left alone (forward only)"
            )
        return f"{self.to_rev} (head) — nothing to apply"


def _sync_url(url: str) -> str:
    """The URL alembic's synchronous engine can open."""
    return url.replace("+aiosqlite", "")


def _alembic_config(sync_url: str) -> Config:
    """A Config with no ini file — see the module docstring on why that matters."""
    config = Config()
    config.set_main_option("script_location", str(_ALEMBIC_DIR))
    config.set_main_option("sqlalchemy.url", sync_url.replace("%", "%%"))
    return config


def _current_revision(sync_url: str) -> str | None:
    engine = create_engine(sync_url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision()
    finally:
        engine.dispose()


def _table_count(sync_url: str) -> int:
    engine = create_engine(sync_url, poolclass=NullPool)
    try:
        with engine.connect() as connection:
            names = inspect(connection).get_table_names()
    finally:
        engine.dispose()
    return len([name for name in names if name not in _IGNORED_TABLES])


def _apply(sync_url: str) -> SchemaRevision:
    """The blocking half. Runs in a worker thread — alembic is synchronous."""
    config = _alembic_config(sync_url)
    script = ScriptDirectory.from_config(config)
    head = script.get_current_head()
    if head is None:
        raise RuntimeError(
            "schema migrations: the revision chain has no head — the alembic/versions "
            "directory is missing or every revision is branched."
        )
    current = _current_revision(sync_url)

    if current is None:
        if _table_count(sync_url) == 0:
            raise RuntimeError(
                "schema migrations: the database has no tables and no revision. "
                "init_db() must build the schema before this runs."
            )
        command.stamp(config, head)
        return SchemaRevision(None, head, "stamped")

    if current == head:
        return SchemaRevision(current, current, "at-head")

    try:
        script.get_revision(current)
    except CommandError:
        return SchemaRevision(current, current, "unknown-revision")

    try:
        command.upgrade(config, "head")
    except Exception as exc:  # noqa: BLE001 — the message is the value here
        raise RuntimeError(
            f"schema migration {current} -> {head} failed, so startup cannot continue: {exc}"
        ) from exc
    return SchemaRevision(current, head, "upgraded")


async def apply_pending_migrations(database_url: str | None = None) -> SchemaRevision:
    """Bring the schema to head, forward only. Never applied to a downgrade.

    `database_url` exists for tests and one-off verification; the app passes nothing
    and migrates `settings.database_url` — the same database the app will open.
    """
    sync_url = _sync_url(database_url or get_settings().database_url)
    outcome = await asyncio.to_thread(_apply, sync_url)
    logger.info("schema: %s", outcome.describe())
    return outcome
