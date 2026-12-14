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
