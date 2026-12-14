---
title: Database Topology
type: atlas-devnote
category: configuration
order: 3
confidence: high
updated: 2026-12-14
tags: [type/dev-notes, domain/configuration]
---

# Database Topology

How the system's databases are organized. Cogitate is database-centric: the main
SQLite file is the source of truth for identity and configuration, and every other
database is a derived or high-volume side store. The guiding principle:

> **The main DB holds what the system IS (identity + config).
> Side journals hold what the system DID (high-volume state).**

## The layout

| DB | What it holds | Writes |
|---|---|---|
| `cogitate.db` (project root) | identity + config: agents, sessions, chat messages, providers, curated models, tools, macros, workflows, A/B configs, execution records, usage logs | per request |
| `data/cogitate_docs_en.db` | the documents DB — the documents corpus (`Document`, `DocumentRelation`, `DocumentAnalytics`; its own engine and base, default `documents_database_url`) | on document write |
| `checkpoints.db` (project root; `WORKFLOW_CHECKPOINT_DB` overrides) | LangGraph workflow journal (checkpoint + writes per thread) | per workflow step |
| `data/pipeline_traces.db` | cognitive pipeline traces (30-day TTL, pruned on write) | per pipeline run |
| `data/cognitive_memory.db` | the shared KV memory store — what a non-deep profile writes to; keys are prefixed `agent_<id>:` | per memory op |
| `agents/<workspace_key>/cognitive_memory.db` | a deep agent's own KV memory — the real per-agent isolation | per agent op |
| `agents/<workspace_key>/vector_index/chunks.db` | a deep agent's per-turn vector index (sqlite-vec; the width comes from the resolved embedding model) | per indexed turn |
| `data/system_docs_vector.db` + `data/system_code_vector.db` | RAG embedding indexes | on ingestion |
| `data/verification_store.db` | the honesty loop: `verified_facts` (90-day TTL) + the track record (claimed vs verified vs outcome, 365-day TTL) — see [[dev-notes/design/honesty-loop|The Honesty Loop]] | per verified op |

## The main DB's shape

The models are the single source of truth. `create_all` builds a fresh database
from them at startup, and the startup seam then applies pending alembic revisions
(forward only) — the chain, the seam and the two schema gates are in
[[dev-notes/configuration/alembic-migrations|Alembic Migrations]].

## Why this split

- **Identity/config belongs in one place** — it needs joins
  (agents ↔ sessions ↔ usage ↔ executions). A fragmented main DB makes those
  queries impossible.
- **High-volume journals get their own files** — checkpoint and trace growth
  shouldn't contend with the main DB's reads, and a misbehaving journal
  (unbounded growth, TTL bugs) is isolated.
- **Per-agent isolation = memory, not a DB clone** — a deep agent keeps its own
  `cognitive_memory.db` and vector index under `agents/<workspace_key>/`; there
  is no per-agent `cogitate.db` and no `agents/.templates/`.
- **One home per fact** — traces live in `data/pipeline_traces.db` only (the main
  DB carries no `cognitive_traces` table); the checkpoint journal lives in
  `checkpoints.db`; verified facts live in `data/verification_store.db`.

## Pitfalls

- **Agents are found by `workspace_key`, not by display name.** The workspace
  folder is `agents/<workspace_key>/` — read the key off the agent row.
- **Ghost databases.** A script that opens a relative DB path from the wrong cwd
  leaves a stray `*.db` (e.g. `backend/cogitate.db`, `data/cogitate.db`). The
  integrity audit's `ghost_db_files` check warns on every non-canonical `.db`
  under the repo root smaller than 1 KB; `backend/cogitate.db` and
  `backend/checkpoints.db` are named stale copies with their reasons.
- **The test checkpointer** is redirected to a tmp path by the test conftest, so
  tests never write the root `checkpoints.db`.
- **TTL lives in the store, not in a sweeper** — `pipeline_traces.db` prunes
  traces older than 30 days on write, and `verification_store.db` prunes facts
  (90d) and the track record (365d) on write.

## Related

- [[entities/database-schema|Database Schema]] — the full table-by-table reference
- [[dev-notes/configuration/alembic-migrations|Alembic Migrations]] — the migration chain, the startup seam and the gates
- [[dev-notes/tracing/trace-store|Trace Store]] — the trace journal
- [[dev-notes/workflows/checkpointing|Workflow Checkpointing]] — the checkpoint journal
