"""The schema-parity gate: a model index the database lacks is RED, not a note.

`schema_parity_check.py` used to print a model index the live database did not
carry as a NOTE — which is how thirteen indexes went missing unnoticed:
`usage_logs` and `chat_messages` carried none at all and the gate still printed
PARITY. Revision `0004` backfilled them (2026-12-14) and the gate now fails on
that class, so it cannot silently regrow.

These tests pin the rule in both directions: a database MISSING a model index or
UNIQUE fails, while the same columns under a legacy `idx_*` name or a SQLite
autoindex (a PK / table UNIQUE constraint) pass.

Every test builds its own throwaway database — the subject is the gate against a
database of its own, hence `shared_db`.
"""

import asyncio
import sqlite3
import sys

import pytest

from app.core.config import Paths

sys.path.insert(0, str(Paths.root / "backend" / "scripts"))

import schema_parity_check as parity  # noqa: E402

pytestmark = pytest.mark.shared_db


def _fresh_database(tmp_path) -> str:
    path = tmp_path / "live.db"
    asyncio.run(parity.build_fresh(str(path)))
    return str(path)


def test_a_database_built_from_the_models_is_parity(tmp_path, capsys):
    assert parity.check(_fresh_database(tmp_path)) == 0
    assert "RESULT: PARITY" in capsys.readouterr().out


def test_a_missing_model_index_fails_the_gate(tmp_path, capsys):
    """The live defect: a model-declared index the database does not carry."""
    db = _fresh_database(tmp_path)
    connection = sqlite3.connect(db)
    connection.execute("DROP INDEX ix_usage_logs_session_id")
    connection.commit()
    connection.close()

    assert parity.check(db) == 1
    out = capsys.readouterr().out
    assert "FAIL usage_logs: model indexes ('session_id',)" in out


def test_a_legacy_index_name_still_counts_as_coverage(tmp_path):
    """The live databases carry `idx_*` names for the same columns — not a defect."""
    db = _fresh_database(tmp_path)
    connection = sqlite3.connect(db)
    connection.execute("DROP INDEX ix_agents_kit_id")
    connection.execute("CREATE INDEX idx_agents_kit_id ON agents (kit_id)")
    connection.commit()
    connection.close()

    assert parity.check(db) == 0


def test_a_pk_autoindex_counts_as_coverage(tmp_path):
    """A model index on the primary key's column is covered by SQLite's own PK index."""
    db = _fresh_database(tmp_path)
    connection = sqlite3.connect(db)
    connection.execute("DROP INDEX ix_ab_test_configs_id")
    connection.commit()
    connection.close()

    assert parity.check(db) == 0


def test_a_non_unique_index_does_not_satisfy_a_model_unique(tmp_path, capsys):
    db = _fresh_database(tmp_path)
    connection = sqlite3.connect(db)
    connection.execute("DROP INDEX ix_agents_name")
    connection.execute("CREATE INDEX ix_agents_name ON agents (name)")
    connection.commit()
    connection.close()

    assert parity.check(db) == 1
    assert "model declares UNIQUE on ('name',)" in capsys.readouterr().out


def test_autoindexes_count_as_coverage_and_uniqueness(tmp_path):
    """A PK / table UNIQUE constraint is a real index — legacy live DBs rely on them."""
    connection = sqlite3.connect(tmp_path / "auto.db")
    try:
        connection.execute(
            "CREATE TABLE demo (code TEXT PRIMARY KEY, name TEXT, UNIQUE (name))"
        )
        assert parity.covered_columns(connection, "demo") == {("code",), ("name",)}
        assert parity.unique_covered(connection, "demo") == {("code",), ("name",)}
        assert parity.indexed_columns(connection, "demo") == set()
    finally:
        connection.close()
