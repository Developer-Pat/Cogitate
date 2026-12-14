---
title: Alembic Migrations
type: atlas-devnote
category: configuration
order: 4
confidence: high
updated: 2026-12-14
tags: [type/dev-notes, domain/configuration]
---

# Alembic Migrations

## The models are the schema; the chain carries an existing database forward

`Base.metadata` (the SQLAlchemy models, imported through the registration point
`app/infrastructure/database/__init__.py`) is the single source of truth.
`create_all` builds a fresh database from it at startup; the revisions under
`backend/alembic/versions/` are what move an EXISTING database to the current
shape — `create_all` never alters a table or adds an index to one that already
exists.

`alembic upgrade head` and `init_db`'s `create_all` build the same schema by
construction — 54 tables, the same columns and indexes — and two gates prove it
stays that way (below). **A schema change is a new revision on top of the
chain** — never an edit to `0001_baseline.py`; a revision is a record of what
it did, not a re-runnable description of the current schema.

## The chain

| revision | what it does | guard |
|---|---|---|
| `0001_baseline.py` | the baseline — every table the application declares (53 tables, 144 indexes) | none: it IS the baseline |
| `0002_setup_pick_model_nullable.py` | `setup_picks.model_id` → NULLABLE (a local pick names a server, not a model) | skips when the table is absent or the column is already nullable |
| `0003_setup_picks_table.py` | creates `setup_picks` — the table the baseline never learned | skips when the table exists (every install built by `create_all` has it) |
| `0004_backfill_missing_indexes.py` | the thirteen indexes the live database never received: `agents` ×4 (`kit_id`, `package_id`, `cognitive_profile_id`, `workspace_key`), `chat_messages` ×3 (`session_id`, `role`, `created_at`), `usage_logs` ×5 (`session_id`, `agent_id`, `provider`, `model`, `created_at`), `chat_sessions` ×1 (`is_active`) | skips an index already present and a table that does not exist; its downgrade is a no-op (`0001` owns those indexes) |

**Guarded means idempotent against a real install.** Every existing install is
built by `create_all`, so its tables and indexes already exist when a revision
first runs there; a guardless `create_table` / `create_index` would fail on every
install and take startup down. A revision checks what is there and changes only
what is missing — the `0003` / `0004` shape.

## The startup seam

`app/core/migrations.py` (`apply_pending_migrations`) runs from the `main.py`
lifespan immediately **after** `init_db()` (`create_all`) and **before** any
seed:

- no `alembic_version` row → **stamp head**. `create_all` has just built the
  schema from the models, so head is what it is; replaying `0001` over existing
  tables would fail on the first one.
- a revision this code knows → **`upgrade head`**, forward only. The module
  exposes no downgrade: the chain's downgrades destroy data by design (`0002`'s
  deletes the picks it cannot keep).
- an unknown revision → reported and left alone, never "corrected" by guessing.
- one log line per start: `schema: 0001 -> 0004`, `schema: unstamped database —
  create_all built it, stamped 0004`, or `schema: 0004 (head) — nothing to
  apply`.

The lifespan is the one seam every entry path passes — the launcher, the bare
`uvicorn app.main:app` that the recovery script points a user at, and the pytest
boot. `alembic.ini` carries a `[loggers]` block and `env.py` calls `fileConfig`,
whose default `disable_existing_loggers=True` would switch off the application's
loggers mid-startup — so the seam builds its `Config` without a file.

## The pieces that must stay in step

| piece | what it does |
|---|---|
| `app/infrastructure/database/models.py` | declares the tables |
| `app/infrastructure/database/__init__.py` | the **registration point** — every model module is imported here, which is what puts the table on `Base.metadata` |
| `alembic/env.py` | imports that same package, so autogenerate's `target_metadata` is the real schema; takes `sqlalchemy.url` from a caller when one was named, otherwise from `settings.database_url` (`DATABASE_URL` wins when set) |
| `app/core/migrations.py` + `main.py` lifespan | the startup seam |
| `backend/scripts/schema_parity_check.py` | gate 1 — `create_all` == the live database |
| `backend/scripts/alembic_roundtrip.py` | gate 2 — `upgrade head → downgrade base → upgrade head` is symmetric and equal to `create_all` |

A model whose module is never imported is invisible: `create_all` will not create
its table, autogenerate will not see it, and a foreign key pointing at it fails
at metadata-sort time with `NoReferencedTableError`.

## Commands

```bash
cd backend
alembic current                    # the revision recorded in alembic_version
alembic upgrade head               # apply pending revisions
alembic downgrade base             # drop everything the baseline creates
alembic revision --autogenerate -m "what changed" --rev-id 0005
alembic stamp --purge head         # re-stamp a database whose recorded revision no longer resolves
```

Revision ids continue the numeric series (`0005`, `0006`, …) — pass `--rev-id`
because autogenerate defaults to a random hash.

## Verifying the schema path

```bash
cd backend
uv run python scripts/schema_parity_check.py [--verbose] [--db PATH]
uv run python scripts/alembic_roundtrip.py
```

**`schema_parity_check.py`** builds a `create_all` reference and diffs it against
the live `cogitate.db` (`--db PATH` checks another file). It FAILS when:

- the live database carries a table, column or index the models cannot produce;
- a shared column's storage class differs (JSON against TEXT — the two accepted
  exceptions live in `ACCEPTED` with their reasons);
- the models declare an index or a UNIQUE the live database does not carry.
  Index coverage is by **column tuple**, not by name: a legacy `idx_*` name or a
  SQLite autoindex (a PK / table UNIQUE constraint) on the same columns counts,
  and a non-unique index does not satisfy a model UNIQUE.

Notes — not failures — are printed only when the models are **looser** than the
live database on nullability (`NOT NULL` live, nullable in the model).

**`alembic_roundtrip.py`** runs on a throwaway file only: `upgrade head →
downgrade base → upgrade head`, compared against `create_all` (tables, columns,
index names), with every model opened against the migrated database. It refuses
to downgrade unless the upgrade's DDL landed in its own temp file, because
`env.py` honours a caller's URL and the live database must never be touched.

Both must print `PARITY` / `SYMMETRIC`. Run both after any model change and
after any new revision.

## Existing databases

No manual stamping is needed on the normal path: the startup seam stamps a
database that `create_all` has built and that has no `alembic_version` row, and
upgrades one sitting at a known revision. `alembic stamp --purge head` is the
manual recovery when the recorded revision names a deleted file — `--purge`
matters, or alembic refuses to resolve the current version.

## Pitfalls

- **Autogenerate refuses an empty database** ("Target database is not up to
  date"). Stamp the throwaway database at head first, or generate against a copy
  of a migrated one.
- **Do not point autogenerate at the live database** to generate a whole-schema
  revision: it produces a diff and will propose dropping the runtime tables
  (`_sqlite_manager_audit_log`, `alembic_version`).
- **Autogenerate emits `alter_column` noise for UUID columns on SQLite**
  (`existing_type=NUMERIC` → `UUID`): keep the real operations, drop the rest.
- **SQLite cannot alter most things**; use `op.batch_alter_table` for column
  changes, and table-rebuild patterns for renames.
- **A migration is a record of what it did** — never import live app code into
  one, or the file silently changes meaning later.
- **A downgrade must not drop what an earlier revision owns.** `0001` creates
  the indexes `0004` backfills, so `0004`'s downgrade is a no-op; dropping them
  broke `0001`'s own downgrade (`no such index`), which the roundtrip gate
  caught.
- **A gate that prints a note instead of failing is not a gate.** The thirteen
  missing indexes sat behind a `PARITY` line while a note said so; a missing
  model index or UNIQUE is now a failure.
