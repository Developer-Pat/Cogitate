"""The startup seam: one branch per shape of database it can meet.

Every test here owns a throwaway database — that is the subject, not an
incident. The seam's whole job is deciding what an EXISTING database needs, so the
suite's own copy (already at head, with data) cannot stand in for the states under
test: unstamped, at 0001 with the old NOT NULL column, at an unknown revision, and
empty. Hence `shared_db`, which waives the guard's "stay inside the installation"
rule for tests that deliberately open a database of their own.
"""

import logging
import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

import app.infrastructure.database.models  # noqa: F401 — registers every model
from app.core.config import Paths
from app.core.database import Base
from app.core.migrations import apply_pending_migrations

pytestmark = pytest.mark.shared_db

ALEMBIC_DIR = Paths().alembic_dir


def _config(url: str) -> Config:
    """Built here rather than reused from the module, so a broken helper shows up."""
    config = Config()
    config.set_main_option("script_location", str(ALEMBIC_DIR))
    config.set_main_option("sqlalchemy.url", url)
    return config


def _url(path: Path) -> str:
    return f"sqlite:///{path}"


def _head() -> str:
    return ScriptDirectory.from_config(_config("sqlite://")).get_current_head()


def _create_all(url: str) -> None:
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    engine.dispose()


def _version(url: str) -> list[str]:
    engine = sqlite3.connect(url.replace("sqlite:///", ""))
    try:
        return [row[0] for row in engine.execute("SELECT version_num FROM alembic_version")]
    finally:
        engine.close()


async def test_a_database_create_all_built_is_stamped_not_upgraded(tmp_path):
    """A fresh install has tables and no revision: stamp head, never replay 0001."""
    url = _url(tmp_path / "fresh.db")
    _create_all(url)

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "stamped"
    assert outcome.from_rev is None
    assert outcome.to_rev == _head()
    assert _version(url) == [_head()]


async def test_a_pending_revision_is_applied_and_relaxes_the_column_the_loader_writes(
    tmp_path,
):
    """The 2026-12-13 incident: revision 0001 + NOT NULL on model_id.

    The loader writes a local pick with no model, the old column rejects it, and
    startup dies. The seam must move the revision forward and make the write legal.
    """
    url = _url(tmp_path / "stale.db")
    connection = sqlite3.connect(url.replace("sqlite:///", ""))
    connection.execute(
        "CREATE TABLE setup_picks ("
        "id INTEGER PRIMARY KEY, key VARCHAR(100) NOT NULL, "
        "model_id VARCHAR(200) NOT NULL)"
    )
    connection.commit()
    connection.close()
    command.stamp(_config(url), "0001")

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "upgraded"
    assert (outcome.from_rev, outcome.to_rev) == ("0001", _head())
    assert _version(url) == [_head()]

    connection = sqlite3.connect(url.replace("sqlite:///", ""))
    try:
        columns = {row[1]: row for row in connection.execute("PRAGMA table_info(setup_picks)")}
        assert columns["model_id"][3] == 0, "model_id is still NOT NULL"
        connection.execute("INSERT INTO setup_picks (key, model_id) VALUES ('local', NULL)")
        connection.commit()
    finally:
        connection.close()


async def test_a_database_at_head_is_left_alone(tmp_path):
    url = _url(tmp_path / "head.db")
    _create_all(url)
    command.stamp(_config(url), "head")

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "at-head"
    assert (outcome.from_rev, outcome.to_rev) == (_head(), _head())


async def test_a_revision_this_code_does_not_know_is_reported_not_corrected(tmp_path):
    """An older app over a newer database: say so, touch nothing."""
    url = _url(tmp_path / "future.db")
    _create_all(url)
    connection = sqlite3.connect(url.replace("sqlite:///", ""))
    connection.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL)")
    connection.execute("INSERT INTO alembic_version VALUES ('from-the-future')")
    connection.commit()
    connection.close()

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "unknown-revision"
    assert outcome.from_rev == "from-the-future"
    assert "does not know" in outcome.describe()
    assert _version(url) == ["from-the-future"], "the revision row was rewritten"


async def test_an_empty_database_is_refused_rather_than_stamped(tmp_path):
    """Stamping a database with no schema would claim a shape that is not there."""
    url = _url(tmp_path / "empty.db")

    with pytest.raises(RuntimeError, match="no tables and no revision"):
        await apply_pending_migrations(url)


async def test_the_new_revision_leaves_an_install_that_already_has_the_table_alone(tmp_path):
    """Every install since 2026-11-21 got `setup_picks` from create_all.

    A guardless `create_table` in 0003 would fail on all of them — an outage at the
    next start, which is the opposite of what the revision is for. The revision must
    record itself and touch nothing: the loaded picks are the user's data.
    """
    url = _url(tmp_path / "install.db")
    _create_all(url)
    command.stamp(_config(url), "0002")

    connection = sqlite3.connect(url.replace("sqlite:///", ""))
    connection.execute(
        "INSERT INTO setup_picks (key, label, provider_name, provider_type, model_id,"
        " tier, needs_kind, sort_order, is_active)"
        " VALUES ('deepseek-flash', 'DeepSeek', 'deepseek', 'deepseek', 'deepseek-flash',"
        " 'strong', 'key', 10, 1)"
    )
    connection.commit()
    connection.close()

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "upgraded"
    assert (outcome.from_rev, outcome.to_rev) == ("0002", _head())
    connection = sqlite3.connect(url.replace("sqlite:///", ""))
    try:
        picks = [row[0] for row in connection.execute("SELECT key FROM setup_picks")]
    finally:
        connection.close()
    assert picks == ["deepseek-flash"], "the revision disturbed the loaded picks"


async def test_the_migration_does_not_disable_the_apps_loggers(tmp_path):
    """`alembic.ini`'s [loggers] block plus env.py's fileConfig would do exactly that.

    fileConfig defaults to disable_existing_loggers=True, so pointing the Config at
    the ini file switches off every logger the app already has — mid-startup, before
    the seeds. The module builds its Config without a file, and this holds it there.
    """
    probe = logging.getLogger("cogitate.test.probe")
    assert not probe.disabled

    url = _url(tmp_path / "logging.db")
    _create_all(url)
    await apply_pending_migrations(url)

    assert not probe.disabled


# The thirteen indexes 0004 backfills: the model's declarations that never reached the
# live database (create_all adds no index to a table that already exists). Hard-coded
# here as the independent list — a 0004 that drops one must fail this test.
_BACKFILLED_INDEXES = {
    ("agents", "ix_agents_cognitive_profile_id"),
    ("agents", "ix_agents_kit_id"),
    ("agents", "ix_agents_package_id"),
    ("agents", "ix_agents_workspace_key"),
    ("chat_messages", "ix_chat_messages_created_at"),
    ("chat_messages", "ix_chat_messages_role"),
    ("chat_messages", "ix_chat_messages_session_id"),
    ("chat_sessions", "ix_chat_sessions_is_active"),
    ("usage_logs", "ix_usage_logs_agent_id"),
    ("usage_logs", "ix_usage_logs_created_at"),
    ("usage_logs", "ix_usage_logs_model"),
    ("usage_logs", "ix_usage_logs_provider"),
    ("usage_logs", "ix_usage_logs_session_id"),
}


def _index_names(path: Path) -> set[tuple[str, str]]:
    connection = sqlite3.connect(path)
    try:
        return {
            (row[0], row[1])
            for row in connection.execute(
                "SELECT tbl_name, name FROM sqlite_master WHERE type='index'"
            )
        }
    finally:
        connection.close()


async def test_the_index_backfill_adds_the_thirteen_to_a_database_that_lacks_them(tmp_path):
    """The live shape before 0004: the tables exist, `create_all` never added the indexes.

    Dropping the thirteen reproduces it — `usage_logs` and `chat_messages` with no index
    at all. 0004 must create every one of them and record the revision.
    """
    url = _url(tmp_path / "indexes.db")
    path = Path(url.replace("sqlite:///", ""))
    _create_all(url)
    connection = sqlite3.connect(path)
    for _table, name in sorted(_BACKFILLED_INDEXES):
        connection.execute(f"DROP INDEX {name}")
    connection.commit()
    connection.close()
    command.stamp(_config(url), "0003")

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "upgraded"
    assert (outcome.from_rev, outcome.to_rev) == ("0003", _head())
    assert _BACKFILLED_INDEXES <= _index_names(path)


async def test_the_index_backfill_leaves_a_complete_database_alone(tmp_path):
    """Every create_all-built install already carries all thirteen; skip them, never fail."""
    url = _url(tmp_path / "complete.db")
    path = Path(url.replace("sqlite:///", ""))
    _create_all(url)
    command.stamp(_config(url), "0003")
    before = _index_names(path)

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "upgraded"
    assert _version(url) == [_head()]
    assert _index_names(path) == before, "the guarded revision changed an index set it should skip"


async def test_the_index_backfill_downgrade_keeps_the_thirteen(tmp_path):
    """`0001` owns these thirteen, so 0004's downgrade must leave them alone.

    A chain-built database gets them from `0001`; dropping them in 0004's downgrade
    would break `0001`'s own downgrade (`no such index`). The pre-0004 state of a
    legacy database — missing indexes — is the defect, not a shape to restore.
    """
    url = _url(tmp_path / "downgrade.db")
    path = Path(url.replace("sqlite:///", ""))
    _create_all(url)
    command.stamp(_config(url), "0003")
    await apply_pending_migrations(url)

    command.downgrade(_config(url), "0003")

    assert _BACKFILLED_INDEXES <= _index_names(path)
    assert _version(url) == ["0003"]


def _name_index_unique(path: Path) -> bool:
    connection = sqlite3.connect(path)
    try:
        for row in connection.execute("PRAGMA index_list(collections)"):
            if row[1] == "ix_collections_name_user":
                return bool(row[2])
        return False
    finally:
        connection.close()


def _make_collection_name_index_non_unique(path: Path) -> None:
    """The pre-0005 shape: the same index name, `unique=0`."""
    connection = sqlite3.connect(path)
    try:
        connection.execute("DROP INDEX ix_collections_name_user")
        connection.execute("CREATE INDEX ix_collections_name_user ON collections (user_key, name)")
        connection.commit()
    finally:
        connection.close()


async def test_0005_makes_the_collection_name_index_unique_on_a_stale_install(tmp_path):
    """A pre-0005 database carries the non-unique index — 0005 swaps it for the UNIQUE one."""
    url = _url(tmp_path / "collections-stale.db")
    path = Path(url.replace("sqlite:///", ""))
    _create_all(url)
    _make_collection_name_index_non_unique(path)
    command.stamp(_config(url), "0004")

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "upgraded"
    assert (outcome.from_rev, outcome.to_rev) == ("0004", _head())
    assert _name_index_unique(path)


async def test_0005_leaves_a_create_all_built_unique_index_alone(tmp_path):
    """A database built after the model change already has the UNIQUE index: guard, don't fail."""
    url = _url(tmp_path / "collections-fresh.db")
    path = Path(url.replace("sqlite:///", ""))
    _create_all(url)
    command.stamp(_config(url), "0004")

    outcome = await apply_pending_migrations(url)

    assert outcome.action == "upgraded"
    assert _version(url) == [_head()]
    assert _name_index_unique(path)


async def test_0005_downgrade_restores_the_non_unique_index(tmp_path):
    url = _url(tmp_path / "collections-downgrade.db")
    path = Path(url.replace("sqlite:///", ""))
    _create_all(url)
    _make_collection_name_index_non_unique(path)
    command.stamp(_config(url), "0004")
    await apply_pending_migrations(url)
    assert _name_index_unique(path)

    command.downgrade(_config(url), "0004")

    assert ("collections", "ix_collections_name_user") in _index_names(path)
    assert not _name_index_unique(path)
