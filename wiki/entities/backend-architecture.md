---
title: Backend Architecture
type: atlas-entity
path: backend/app/
confidence: medium
verified: 2026-11-29
updated: 2026-12-15
tags: [type/entity, domain/entities]
---

# Backend Architecture

## Overview

FastAPI application, layered: API (routers) → domain (services) →
infrastructure (DB/LLM). Python 3.14 (the project pin; `backend/`
requires >=3.12), SQLAlchemy 2.1 async, Pydantic v2, Alembic
migrations, uvicorn.

## Directory layout

```
backend/
├── app/
│   ├── main.py               # create_app + lifespan
│   ├── api/v1/               # API layer — one package per domain
│   │   ├── router.py         # aggregates every v1 router
│   │   ├── agents/ agent_chat/ agent_lists/ agent_packages/
│   │   ├── agent_registry/ analytics/ chat/ collections/
│   │   ├── cognitive_memory/ cognitive_pipeline/ cognitive_vectors/
│   │   ├── dashboard/ debug/ diagnostics/ health/ knowledge/ logs/
│   │   ├── macros/ messaging/ providers/ rag/ runtime_config/
│   │   ├── sessions/ settings/ setup/ system/ teams/ testing/
│   │   ├── tool_permissions/ tools/ trash/ wiki/ workflow_lists/
│   │   └── *_router.py       # flat routers: ab_tests, curated_models,
│   │                         # external_agent, images, notifications,
│   │                         # skills, sounds, stt, tts, versions,
│   │                         # workflow_kinds
│   ├── domain/               # business logic, one package per domain
│   │   ├── agents/ agent_kits/ agent_lists/ agent_packages/
│   │   ├── agent_registry/ analytics/ assets/ audit/ chat/
│   │   ├── collections/ documents/ external_agent/ graph/ logs/
│   │   ├── macros/ messaging/ providers/ pseudo_agents/ rag/
│   │   ├── runtime_config/ sessions/ settings/ stt/ testing/ title/
│   │   ├── tools/ trash/ tts/ verification/ workflow_lists/ workflows/
│   ├── infrastructure/       # database models + llm integrations
│   ├── services/             # cross-cutting: cognitive_pipeline/,
│   │                         # agent_list_service, workflow_list_service
│   ├── skills/  workflows/   # skill sources, LangGraph workflow graphs
│   ├── core/                 # config, database, dependencies
├── alembic/                  # migrations (chain 0001_baseline .. 0004)
├── tests/  scripts/  logs/
```

## Lifecycle

`main.py` lifespan, in order: `init_db()` (create_all — the same schema
the alembic chain builds, see
[[dev-notes/configuration/alembic-migrations]]), then
`apply_pending_migrations()` (stamp or upgrade the alembic chain —
forward only), then the documents
DB, then the seeds (external-access flag, agent packages, shipped
macro packs, A-Key macros, packaged kits), `AgentKitService
.sync_from_agent_slots()`, `auto_sync_tools()`, and
`verify_tool_invariants()`. Shutdown records the shutdown and closes
the DB.

Order is the contract: the seeds read and write tables, so a fresh
install that seeded before `init_db` died on `no such table`.

## API layer

- `router.py` aggregates domain routers under `/api/v1`.
- **Route-order matters**: literal routes register BEFORE parameterized
  ones or they get shadowed — every provider sub-router
  (`/providers/config`, `/providers/usage`, `/providers/health`, …)
  is included ahead of `providers_router`, whose `/{provider_id}`
  would otherwise swallow them. `router.py` states the reason on
  each include line.
- Streaming (SSE): chat router (`generate_stream`) and
  `chat/cognitive_sse.py`.

## Domain layer

Service pattern: `class XService(db: AsyncSession)` with async
methods; the router holds it for the request. Examples: AgentService,
ProviderConfigService, DefaultProviderService, AgentMacroService,
ToolRegistryService (`domain/tools/services.py`), RagIngestService,
TitleService.

## Infrastructure

- SQLAlchemy models: `backend/app/infrastructure/database/models.py`
- Stores: main `cogitate.db`, documents
  `data/cogitate_docs_en.db`, pipeline traces
  `data/pipeline_traces.db`, per-agent
  `agents/<workspace_key>/cognitive_memory.db`, RAG index
  `data/system_docs_vector.db` + code index
  `data/system_code_vector.db`.

## Dependency injection conventions

- **DB session**: `get_db()` (`backend/app/core/dependencies.py`) —
  yields an `AsyncSession` per request (FastAPI `Depends`).
- **Service factories**: each router module defines its own
  `get_<domain>_service(db=Depends(get_db))` next to its routes;
  a few domains own theirs on the service module
  (`get_title_service`, `get_trash_service`) and cross-cutting ones
  sit in `core/dependencies.py` (`get_cache_service`).
- **Pattern**: router → `Depends(get_x_service)` → service owns
  business logic + DB access. Tests inject the same factories with
  fakes.

## Middleware + auth model

- **CORS** middleware (`main.py`, configurable `CORS_ORIGINS`).
- **External-access toggle** middleware
  (`api/v1/agent_chat/middleware.py`): checks
  `system_flags.external_access_enabled` per request → 403 when
  disabled (request-cached).
- **No user accounts** — single-operator local-first system; API
  keys live in `.env` (EnvKeyStore), the API reports key presence
  only.

## Full API surface

- Routers: `backend/app/api/v1/` (33 domain packages + 11 flat
  router modules, registered in `router.py`) + workflow routers
  under `backend/app/workflows/api/`.
- Endpoint inventory: see [[atlas/api/API Atlas|API Atlas]] (44
  router pages).
