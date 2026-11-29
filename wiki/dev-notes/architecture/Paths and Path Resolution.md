---
title: Paths and Path Resolution
type: devnote
path: backend/app/core/config.py + frontend/src/services/apiClient.ts
confidence: high
verified: 2026-11-29
updated: 2026-11-29
tags: [type/dev-notes, domain/architecture]
---

# Paths and Path Resolution

How the application resolves its important paths — the discipline
that prevents the phantom-DB bug class (hand-computed paths opening
a wrong or empty file).

## The rule

**Never compute an app path by hand.** Modules import the locator;
they do not re-derive paths from `__file__` arithmetic, `cwd`, or
`BASE_DIR / "name"` recomputation.

The rule has one exception worth stating, because triage keeps meeting it: a parent-walk that locates
the **source tree to read source files** is fine — a path used as *data* is what must come from the
locator.

## The backend locator — `Paths` (`core/config.py`)

`Paths.from_settings(settings)` builds the locator, and the fact that makes it work is:

> **The root follows the database.** The shared DB sits at the root of an installation, so its parent
> *is* that root — and every other field hangs off it.

That is why aiming `DATABASE_URL` at a temporary file moves the whole installation (agent workspaces,
per-agent memory DBs, traces, logs) instead of only the database, which is what test isolation
depends on.

| group | fields |
|---|---|
| the installation | `root`, `shared_db` (parsed from `settings.database_url` — the industrial-fork seam: Postgres is an env change, not a code change), `data_dir`, `logs_dir`, `access_log`, `backups_dir` |
| agents | `agents_dir` (per-install workspaces), `agent_seed_dir` (the tracked packages a fresh install seeds from), `agent_images_dir`, `skills_dir` |
| macro packs | `macro_packs_dir`, `macro_templates_dir` |
| media | `notification_sounds_dir`, `curated_sounds_dir`, `piper_dir` |
| docs | `wiki_dir` |
| tests | `tests_dir`, `selftest_dir`, `test_runs_dir`, `test_reports_dir`, `sweep_dir` |
| RAG | `rag_index_path`, `code_vector_path`, `rag_status_file` |
| delivery | `monitor_dir` (the product/report delivery dir) |
| the external agent | `exa_home` (`.hermes` — the agent's private Hermes home), `exa_workspace` (`.exa-workspace` — the inbox/reports/drafts desk) |
| trash | `trash_dir`, `trash_dir_for(domain)` |

**The trash's split is deliberate.** The ROOT is the locator's; the shelf NAMES belong to the trash
domain registry (`app/domain/trash/registry.py`), so the locator carries no second copy of that
vocabulary. `trash_dir_for` enforces the *shape* of a key — one clean path segment, no separators, no
parent references, no dot-leading name — so a misspelling fails at the registry and a malformed key
fails here, instead of quietly planting `trash/agnts/` that nothing renders.

Every module that opens the shared DB imports `Paths` — the workflow services, routers, nodes, graphs,
the list service, and the tools that touch `cogitate.db`.

## The frontend locator — `API_BASE_URL` (`services/apiClient.ts`)

One exported constant for the backend base URL:

```ts
export const API_BASE_URL = import.meta.env.VITE_API_URL || window.location.origin
```

`window.location.origin`, not a hardcoded port: development and production serve the **same** origin
on purpose (auth, the persisted stores and the cross-tab channel are origin-scoped, so a second port
would sign the user out). `VITE_API_URL` is the escape hatch for a split deployment. Services and
fetch sites import the constant instead of repeating the env fallback.

## The classes it caught

- **Parent-walk arithmetic off by one** — `parent×5` resolved to `<install-root>.db`, one directory too
  high: a phantom empty DB (0 bytes) whose queries silently returned nothing.
- **cwd-dependent paths** — `Path.cwd() / "cogitate.db"` broke under a different working directory
  (the sweep runs from `backend/`).
- **A hardcoded absolute path** in a provisioning router wrote a test agent into the production DB
  during a test run — the resurrection bug: deleted rows coming back because a test wrote to the real
  file.
- **Raw `fetch('http://localhost:8000/...')` sites** in the frontend that bypassed the env config.

## The health check

`GET /api/v1/health/comprehensive` reports each canonical path's resolution — `shared_db`, `data_dir`,
`monitor_dir`, `agents_dir`, `logs_dir`, `exa_home` — each checked for existence and writability, so a
missing shared DB (the phantom class) surfaces as "degraded" instead of as silent wrong behaviour.
