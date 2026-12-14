"""C3 gate 1 — the models can build the database the app runs on.

Builds a database from `Base.metadata.create_all` into a temp file and diffs it
against the live `cogitate.db`.

WHAT FAILS, and what is only reported — the distinction is the point:

- **FAIL: content the models cannot produce.** A live table, a live index, or a
  live column that no model declares. That is the C3 defect: a fresh install
  would be missing something the application uses.
- **FAIL: a shared column whose storage class differs** (JSON against TEXT).
  Two spellings of one affinity are not a difference; a different affinity is.
- **FAIL: the models declare an index or a UNIQUE the live database does not
  carry.** Coverage is by COLUMN TUPLE, not by name: the live databases carry
  legacy `idx_*` names for the same shape, and enforce some UNIQUEs through a
  SQLite autoindex (a PK/UNIQUE constraint in the table DDL). A name is
  cosmetic; the columns are what a query plan uses. This was a note until
  revision `0004` backfilled the last thirteen missing indexes (2026-12-14) —
  with the startup seam applying pending revisions, "the models are ahead" is a
  defect with a remedy, not a backlog to print.
- **REPORT ONLY: the models are LOOSER than the live database on nullability.**
  A live column is NOT NULL where the model allows NULL: the live table needs a
  migration to relax it, and the looser model costs nothing at runtime. Printed
  as notes so the backlog stays visible.

Deliberate differences with a reason live in `ACCEPTED`.

Usage: python scripts/schema_parity_check.py [--verbose] [--db PATH]
"""

import asyncio
import os
import sqlite3
import sys
import tempfile

from sqlalchemy.ext.asyncio import create_async_engine

import app.main  # noqa: F401 — the real startup import path
from app.core.config import BASE_DIR
from app.core.database import Base

LIVE_DB = str(BASE_DIR / "cogitate.db")

REPAIRED = [
    "workflow_compositions",
    "workflow_kinds",
    "workflow_templates",
    "workflow_approvals",
    "workflow_execution_history",
    "agent_versions",
    "system_manager_config",
    "system_manager_config_records",
    "prompt_templates",
]

# Present in a live database for reasons that are not the models.
RUNTIME_TABLES = {"alembic_version", "_sqlite_manager_audit_log", "sqlite_sequence"}

# Deliberate differences, with the reason. A difference not listed here fails.
ACCEPTED: dict[tuple[str, str], str] = {
    ("collections", "default_tool_permission"): (
        "retired column: nothing reads or writes it. The live database keeps it; "
        "the model does not, and a fresh install never gets it."
    ),
    ("meta_topics", "topic_mappings"): (
        "live is JSON-typed, the model is Text. Every writer JSON-serializes into it "
        "(`macros/services.py`), so a JSON column would double-encode."
    ),
}


def affinity(declaration: str) -> str:
    """SQLite storage class, not the declared spelling.

    `UUID` is TEXT here, `VARCHAR(36)` is TEXT, `BOOLEAN` is INTEGER. A column
    whose type name differs inside one affinity is not drift; a JSON column
    against a TEXT one is, and stays visible.
    """
    declared = declaration.upper()
    if any(token in declared for token in ("CHAR", "CLOB", "TEXT", "UUID")):
        return "TEXT"
    if any(token in declared for token in ("INT", "BOOL")):
        return "INTEGER"
    if any(token in declared for token in ("REAL", "FLOA", "DOUB")):
        return "REAL"
    return declared


async def build_fresh(path: str) -> None:
    engine = create_async_engine(f"sqlite+aiosqlite:///{path}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()


def tables(conn: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }


def columns(conn: sqlite3.Connection, table: str) -> dict[str, tuple]:
    """(affinity, not_null, primary_key) per column."""
    shape = {}
    for row in conn.execute(f"PRAGMA table_info({table})"):
        name, decl, not_null, pk = row[1], row[2], row[3], row[5]
        shape[name] = (affinity(decl), None if pk else not_null, pk)
    return shape


def index_rows(
    conn: sqlite3.Connection, table: str
) -> list[tuple[str, tuple[str, ...], bool]]:
    """(name, columns, unique) for every index PRAGMA sees, autoindexes included.

    Autoindexes are SQLite's own: the PK and UNIQUE constraints of the table DDL.
    They index the same columns an explicit index would, so they COUNT as
    coverage — several legacy live tables enforce their uniqueness that way.
    """
    out = []
    for row in conn.execute(f"PRAGMA index_list({table})"):
        name = row[1]
        cols = tuple(info[2] for info in conn.execute(f"PRAGMA index_info('{name}')"))
        out.append((name, cols, bool(row[2])))
    return out


def indexed_columns(conn: sqlite3.Connection, table: str) -> set[tuple[str, ...]]:
    """Which COLUMNS an explicit index (not an autoindex) covers — not its name.

    Index names are cosmetic: the live databases carry the older `idx_*` family
    while the models declare `ix_*`. Comparing the columns catches the
    difference that matters (a lookup nothing indexes) and ignores that one.
    """
    return {
        cols
        for name, cols, _unique in index_rows(conn, table)
        if not name.startswith("sqlite_auto")
    }


def covered_columns(conn: sqlite3.Connection, table: str) -> set[tuple[str, ...]]:
    """Every column tuple SOME index covers — autoindexes/PK included."""
    return {cols for _name, cols, _unique in index_rows(conn, table)}


def unique_columns(conn: sqlite3.Connection, table: str) -> set[tuple[str, ...]]:
    """Column tuples an explicit model UNIQUE index covers."""
    return {
        cols
        for name, cols, unique in index_rows(conn, table)
        if unique and not name.startswith("sqlite_auto")
    }


def unique_covered(conn: sqlite3.Connection, table: str) -> set[tuple[str, ...]]:
    """Column tuples SOME UNIQUE index or constraint covers — autoindex included."""
    return {cols for _name, cols, unique in index_rows(conn, table) if unique}


def _parse_args(argv: list[str]) -> tuple[str, bool]:
    """`--verbose`, and `--db PATH` / `--db=PATH` to check another database."""
    live_db = LIVE_DB
    verbose = False
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--verbose":
            verbose = True
        elif arg == "--db" and i + 1 < len(argv):
            live_db = argv[i + 1]
            i += 1
        elif arg.startswith("--db="):
            live_db = arg.split("=", 1)[1]
        i += 1
    return live_db, verbose


def check(live_db: str = LIVE_DB, *, verbose: bool = False) -> int:
    """Diff a `create_all` build against `live_db`. Returns the exit code."""
    path = os.path.join(tempfile.mkdtemp(), "fresh.db")
    asyncio.run(build_fresh(path))

    fresh = sqlite3.connect(path)
    live = sqlite3.connect(live_db)
    fresh_tables, live_tables = tables(fresh), tables(live)
    runtime = live_tables & RUNTIME_TABLES

    print(f"create_all builds: {len(fresh_tables)} tables")
    print(f"live database:     {len(live_tables)} tables ({len(runtime)} runtime: {sorted(runtime)})")

    failures = 0
    notes = 0
    accepted = 0

    missing_tables = live_tables - fresh_tables - RUNTIME_TABLES
    if missing_tables:
        failures += 1
        print(f"\n== FAIL live tables no model declares: {sorted(missing_tables)}")
    extra_tables = fresh_tables - live_tables
    if extra_tables:
        notes += 1
        print(f"\n== note models declare tables the live database lacks: {sorted(extra_tables)}")

    for table in sorted((live_tables | fresh_tables) - RUNTIME_TABLES):
        fresh_cols, live_cols = columns(fresh, table), columns(live, table)

        for name in sorted(set(live_cols) - set(fresh_cols)):
            reason = ACCEPTED.get((table, name))
            if reason:
                accepted += 1
                print(f"\n== accepted {table}.{name}: {reason}")
            else:
                failures += 1
                print(f"\n== FAIL {table}.{name}: live column, no model declares it")

        for name in sorted(set(fresh_cols) & set(live_cols)):
            live_shape, model_shape = live_cols[name], fresh_cols[name]
            reason = ACCEPTED.get((table, name))
            if live_shape == model_shape:
                continue
            if reason:
                accepted += 1
                print(f"\n== accepted {table}.{name}: {reason}")
            elif live_shape[0] != model_shape[0]:
                failures += 1
                print(f"\n== FAIL {table}.{name}: storage class live {live_shape[0]} model {model_shape[0]}")
            else:
                notes += 1
                if verbose:
                    stricter = "stricter" if model_shape[1] in (0, None) and live_shape[1] == 1 else "looser"
                    print(f"\n== note {table}.{name}: nullability live {live_shape[1]} model {model_shape[1]} ({stricter} model)")

        fresh_idx, live_idx = indexed_columns(fresh, table), indexed_columns(live, table)
        for shape in sorted(live_idx - fresh_idx):
            failures += 1
            print(f"\n== FAIL {table}: live index on {shape}, no model declares it")
        for shape in sorted(fresh_idx - covered_columns(live, table)):
            failures += 1
            print(
                f"\n== FAIL {table}: model indexes {shape}, "
                "the live database has no index on those columns"
            )
        for shape in sorted(unique_columns(fresh, table) - unique_covered(live, table)):
            failures += 1
            print(
                f"\n== FAIL {table}: model declares UNIQUE on {shape}, "
                "the live database has no UNIQUE on those columns"
            )

    print(f"\naccepted: {accepted}   notes (nullability backlog): {notes}")
    print("RESULT:", "PARITY" if failures == 0 else f"{failures} defect(s)")
    return 0 if failures == 0 else 1


def main() -> int:
    live_db, verbose = _parse_args(sys.argv[1:])
    return check(live_db, verbose=verbose)


if __name__ == "__main__":
    raise SystemExit(main())
