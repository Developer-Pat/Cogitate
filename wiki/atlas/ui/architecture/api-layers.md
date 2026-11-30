---
title: Backend API Layers
type: atlas-architecture
path: backend/app/api/v1 + backend/app/domain + backend/app/infrastructure
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/architecture, domain/atlas-ui]
---

# Backend API Layers

**Path**: `backend/app/api/v1/` (HTTP layer) + `backend/app/domain/` (business logic) + `backend/app/infrastructure/` (data access)
**Type**: architecture

## Overview

The Cogitate backend is a FastAPI application (Python 3.14, async throughout)
whose entry point is `backend/app/main.py`. Every feature follows the same
three-layer shape:

1. **API layer** — `backend/app/api/v1/` holds thin routers that parse
   requests, validate payloads against Pydantic schemas, and delegate to
   domain services. Routers contain no business logic.
2. **Domain layer** — `backend/app/domain/` holds the actual business logic:
   services, Pydantic schemas, and (where needed) their own ORM models. Each
   feature area (agents, chat, providers, tools, workflows, messaging, …) is a
   package.
3. **Infrastructure layer** — `backend/app/infrastructure/` holds the shared
   ORM models: SQLAlchemy models in `infrastructure/database/models.py`. The
   declarative bases, async engines and session factories live in
   `backend/app/core/database.py`.

The API surface is a single versioned router. `backend/app/api/v1/router.py`
includes **64 routers** under the `/api/v1` prefix and mounts them on the app
in `main.py` via `app.include_router(api_v1_router)`; the assembled app
exposes **518 routes** under `/api/v1` (233 GET, 177 POST, 66 DELETE, 41 PUT,
1 PATCH — measured from the imported app).

```mermaid
flowchart TD
    subgraph HTTP["HTTP Clients (frontend UI, scripts)"]
        H[Browser / curl / SSE clients]
    end

    subgraph API["API Layer — backend/app/api/v1"]
        V1["router.py<br/>(aggregator, 64 includes, prefix /api/v1)"]
        R1[health · setup · system · settings · runtime-config]
        R2[agents · agent-lists · agent-registry · agent-chat · chat · sessions]
        R3[providers (9) · tools · collections · teams · agent-packages]
        R4[workflows · templates · multi-agent · approvals · triggers · webhooks]
        R5[wiki · knowledge · macros · rag · cognitive · analytics]
        R6[images · tts · stt · sounds · notifications · skills · messaging]
    end

    subgraph DOMAIN["Domain Layer — backend/app/domain"]
        S1[agents · chat · sessions · title · providers]
        S2[tools · collections · workflows · agent_kits · agent_packages]
        S3[macros · rag · documents · messaging · external_agent]
        S4[settings · runtime_config · analytics · graph · audit · verification]
    end

    subgraph INFRA["Infrastructure — backend/app/infrastructure"]
        MOD[(SQLAlchemy models<br/>infrastructure/database/models.py)]
    end

    subgraph CORE["Core plumbing — backend/app/core"]
        DB[(bases + async engines<br/>core/database.py)]
        CFG[config.py · dependencies.py]
    end

    subgraph EXT["External"]
        LLM[LiteLLM → provider APIs]
        DOCS[(documents DB<br/>cogitate_docs_en.db)]
    end

    H --> V1
    V1 --> R1 & R2 & R3 & R4 & R5 & R6
    R1 --> S1
    R2 --> S1
    R3 --> S2
    R4 --> S2
    R5 --> S3
    R6 --> S3
    S1 & S2 & S3 & S4 --> MOD
    MOD --> DB
    DB --> DOCS
    S1 --> LLM
    S3 --> DOCS
    DB --> CFG
```

## Layer map

### API layer (`backend/app/api/v1/`)

The aggregator `router.py` is the skeleton of the whole API. It imports every
feature router, then includes them in a deliberate order — **specific routes
are always registered before dynamic routes** so that, e.g.,
`/providers/capabilities` and `/providers/sync-schedule` are matched before
`/providers/{provider_id}`, and `/workflows/templates/*` and
`/workflows/multi-agent/*` before `/workflows/{workflow_id}/...`. The file
annotates this ordering requirement inline at each include call.

Notably, routers for the workflow feature do **not** all live under
`api/v1/` — they are split across `backend/app/workflows/api/`
(workflow, templates, multi-agent, compositions, approvals, triggers,
webhooks) and `backend/app/workflows/agent_versioning/api/` (agent
versioning), plus `backend/app/api/v1/versions_router.py` /
`ab_tests_router.py` (versioning & A/B testing), then aggregated into the
same `/api/v1` router. The workflows package also contains the execution
engine (`graphs/`, `nodes/`, `dispatcher.py`), checkpointing, retention and
the trigger scheduler (`triggers/scheduler.py`).

### Domain layer (`backend/app/domain/`)

Each feature area is a package with a consistent shape:

- `services.py` (or `service.py`) — the business logic: orchestrating reads,
  writes, and cross-entity rules.
- `schemas.py` — Pydantic v2 request/response models shared by routers and
  services.
- Feature-specific extras, by area: `repository.py` / `export_service.py` /
  `persona.py` / `clone.py` / `purge.py` / `trash.py` / `workspace.py` for
  agents; the provider stack (`config_service.py`, `completion_service.py`,
  `discovery_service.py`, `factory.py`, `llm_factory.py`, per-provider
  clients and browsers, `cache_service.py`, `scheduler.py`, `capabilities.py`,
  `availability.py`, `readiness.py`, `refusal.py`, `local_occupancy_service.py`,
  `curated_models_service.py`, `embeddings.py`, `express_setup.py`) for
  providers; `registry.py` + `execution_service.py` + `builtin/` handlers for
  tools; `services.py` (event bus) + `notifications.py` + `sounds.py` for
  messaging; `timer_service.py` for the external agent.

### Infrastructure layer (`backend/app/infrastructure/`)

- `database/models.py` — the shared ORM models: **43 tables**, three of them
  on `DocumentsBase` (`Document`, `DocumentRelation`, `DocumentAnalytics`).
  Tool tables live with their domain (`domain/tools/models.py`, 5 tables), so
  the full schema is 48 tables plus the documents trio.
- The declarative bases are **not** declared here: `Base` and `DocumentsBase`
  are defined in `backend/app/core/database.py`, and `models.py` imports
  them. There is no `repositories.py` in this package; the one repository
  class is `domain/agents/repository.py`.

The async engines and session factories live in
`backend/app/core/database.py`, which manages **two** databases: the main app
DB (`sqlite+aiosqlite`, `cogitate.db`, overridable through `DATABASE_URL`) and
the documents DB (`cogitate_docs_en.db`, resolved through `Paths` under the
data dir rather than the process CWD).

## Request lifecycle

A request flows: middleware → router → Pydantic validation → domain service →
ORM → database → serialized response. Database sessions are injected via
FastAPI dependencies (`Depends(get_db_session)`), and the session dependency
commits on success and rolls back on failure.

```mermaid
sequenceDiagram
    participant C as HTTP client
    participant M as Middleware (CORS, external-access toggle, access journal)
    participant R as Router (api/v1/...)
    participant S as Pydantic schemas (domain/*/schemas.py)
    participant D as Domain service (domain/*/services.py)
    participant ORM as ORM models (infrastructure/database/models.py)
    participant DB as Async DB engine (core/database.py)

    C->>M: HTTP request (e.g. GET /api/v1/agents/42)
    M->>M: CORS check; external-access gate (system_flags); access journal
    M->>R: routed to matching endpoint
    R->>S: parse + validate body/query/path params
    S-->>R: validated models (or 422)
    R->>D: call service method
    D->>ORM: query / mutate (AsyncSession)
    ORM->>DB: execute SQL via async engine
    DB-->>ORM: rows
    ORM-->>D: ORM instances
    D-->>R: result (business objects)
    R->>S: serialize to response schema
    S-->>R: response model
    R-->>M: HTTP response (JSON / streaming)
    M-->>C: 2xx response
```

Key mechanics:

- **Session injection** — `get_db_session()` in
  `backend/app/core/database.py` is the standard dependency: it opens a
  session from `AsyncSessionLocal`, yields it to the endpoint, commits on
  clean return, and rolls back + re-raises on exception. It logs transaction
  state for diagnosis (`_session_state_str`) on commit/rollback paths.
- **Validation boundary** — every router imports request/response models from
  its domain package's `schemas.py`. Invalid input is rejected with FastAPI's
  standard 422 before any service code runs.
- **Streaming surfaces** — several endpoints stream instead of returning one
  JSON body: `POST /chat/stream` (the chat SSE stream), `GET
  /agent-chat/trace-stream` (cognitive traces), `/agent-chat/ws`
  (WebSocket), `GET /messaging/stream` (the event-bus SSE),
  `GET /logs/stream` (log tail), and `GET /testing/runs/{run_id}/events`
  (a run's event file, replayable from an offset). `POST /images/export`
  streams a zip of the image assets.
- **Error propagation** — services raise `HTTPException` (or let
  infrastructure exceptions surface); the session dependency guarantees
  rollback, and FastAPI's default handlers map them to JSON error bodies.

## Router inventory

All routers are aggregated in `backend/app/api/v1/router.py` under the
`/api/v1` prefix. Prefixes below are the **effective** paths (as declared in
each router file, plus the `/api/v1` prefix added by the aggregator). Route
counts are deliberately omitted — the app serves 518 `/api/v1` routes in
total, measured from the assembled app, and per-router counts move with every
feature commit.

### Core platform

| Router module | Prefix | Purpose |
|---|---|---|
| `api/v1/health/router.py` | `/health` | Liveness/readiness probes (no prefix of its own; tags `health`) |
| `api/v1/setup/router.py` | `/setup` | Install readiness — the install's one verdict |
| `api/v1/system/router.py` | `/system` | System info, environment, runtime state |
| `api/v1/settings/router.py` | `/settings` | User settings read/update |
| `api/v1/runtime_config/router.py` | `/runtime-config` | Runtime-tunable configuration |
| `api/v1/dashboard/router.py` | `/dashboard` | Dashboard summary stats |
| `api/v1/logs/router.py` | `/logs` | Log browsing, retrieval, SSE tail |
| `api/v1/debug/router.py` | `/debug` | Debug endpoints |
| `api/v1/diagnostics/router.py` | `/diagnostics` | Diagnostics tools & reports |
| `api/v1/testing/router.py` | `/testing` | The user-testing surfaces (runs, streams) |
| `api/v1/trash/router.py` | `/trash` | The shelf registry's one surface (retired content) |

### Agents & chat

| Router module | Prefix | Purpose |
|---|---|---|
| `api/v1/agents/router.py` | `/agents` | Agent CRUD, persona, clone, purge |
| `api/v1/agents/provisioning_router.py` | `/agents` | Agent provisioning (`/agents/{name}/provision`) |
| `api/v1/agent_lists/router.py` | `/agent-lists` | Curated agent lists (included *before* `/agents`) |
| `api/v1/agent_registry/router.py` | `/agent-registry` | Agent registry |
| `api/v1/agent_packages/router.py` | `/agent-packages` | Package blueprints |
| `workflows/agent_versioning/api/router.py` | `/agents` | Agent versioning routes |
| `api/v1/agent_chat/router.py` | `/agent-chat` | The agent chat surface + its event stream |
| `api/v1/chat/router.py` | `/chat` | Chat messages & stream control |
| `api/v1/chat/title_router.py` | `/chat` | Title-service endpoints |
| `api/v1/chat/attachments_router.py` | `/chat/{session_id}/attachments` | Attachment upload/listing |
| `api/v1/sessions/router.py` | `/sessions` | Session CRUD |
| `api/v1/external_agent_router.py` | `/external-agent` | The ACP side panel's surface |

### Providers

| Router module | Prefix | Purpose |
|---|---|---|
| `api/v1/providers/config_router.py` | `/providers/config` | Provider configuration (included *first*) |
| `api/v1/providers/usage_router.py` | `/providers/usage` | Usage tracking |
| `api/v1/providers/occupancy_router.py` | `/providers` | Local model occupancy (`/providers/local/occupancy`) |
| `api/v1/providers/scheduler_router.py` | `/providers/sync-schedule` | Provider model sync scheduling |
| `api/v1/providers/management_router.py` | `/providers` | Managed-provider endpoints |
| `api/v1/providers/completion_router.py` | `/providers` | Abstraction layer: health, `/complete` |
| `api/v1/providers/models_router.py` | `/providers` | Model listing per provider |
| `api/v1/providers/capabilities_router.py` | `/providers/capabilities` | Capability read-out |
| `api/v1/providers/router.py` | `/providers` | Generic provider routes incl. `/{provider_id}` — **must be last** |
| `api/v1/curated_models_router.py` | `/curated-models` | The curated model list (own prefix) |

### Tools, collections & teams

| Router module | Prefix | Purpose |
|---|---|---|
| `api/v1/tools/router.py` | `/tools` | Tool registry CRUD + execution |
| `api/v1/tool_permissions/router.py` | `/tools` | Tool permission grants (also under `/tools`) |
| `api/v1/collections/router.py` | `/collections` | Collections (tagged entity groups) |
| `api/v1/teams/router.py` | `/teams` | Teams (collections of `entity_type='agent'`) + team-tool assignments |
| `api/v1/workflow_lists/router.py` | `/workflow-lists` | Curated workflow lists |

### Workflows (routers split across `workflows/api/`, aggregated into `/api/v1`)

| Router module | Prefix | Purpose |
|---|---|---|
| `workflows/api/template_router.py` | `/workflows/templates` | Workflow templates (specific — included first) |
| `workflows/api/multi_agent_router.py` | `/multi-agent` | Multi-agent workflow execution (specific) |
| `workflows/api/workflow_router.py` | `/workflows` | Generic workflow CRUD/execution — **must be last** under `/workflows` |
| `workflows/api/composition_router.py` | `/compositions` | Workflow compositions |
| `workflows/api/approval_router.py` | `/approvals` | Human-in-the-loop approvals |
| `workflows/api/triggers_router.py` | `/triggers` | Workflow triggers |
| `workflows/api/webhooks_router.py` | `/webhooks` | Inbound webhook dispatch |
| `api/v1/versions_router.py` | `/workflows` | Workflow versions (`{template_id}/versions`) |
| `api/v1/ab_tests_router.py` | `/ab-tests` | A/B test configs & results |
| `api/v1/workflow_kinds_router.py` | `/workflow-kinds` | The workflow-kind catalogue |

### Knowledge & cognitive

| Router module | Prefix | Purpose |
|---|---|---|
| `api/v1/wiki/router.py` | `/wiki` | Wiki/help pages (serves the docs DB) |
| `api/v1/knowledge/router.py` | `/knowledge` | The expertise wiring |
| `api/v1/macros/router.py` | `/macros` | Macro sets, action-key dispatch, export/backup |
| `api/v1/rag/router.py` | `/rag` | Retrieval-augmented generation queries (no prefix of its own; mounted at `/rag`) |
| `api/v1/cognitive_pipeline/memory_profiles.py` | `/memory-profiles` | Memory profiles |
| `api/v1/cognitive_pipeline/cognitive_profiles.py` | `/cognitive-profiles` | Cognitive profiles |
| `api/v1/cognitive_memory/router.py` | `/cognitive/memory` | Cognitive memory management |
| `api/v1/cognitive_vectors/router.py` | `/cognitive/vectors` | Cognitive vector store |
| `api/v1/analytics/router.py` | `/analytics` | Analytics endpoints |

### Media, messaging & notifications

| Router module | Prefix | Purpose |
|---|---|---|
| `api/v1/images_router.py` | `/images` | Image asset store: upload, delete, export/import, curated restore |
| `api/v1/tts_router.py` | `/tts` | Text-to-speech |
| `api/v1/stt_router.py` | `/stt` | Speech-to-text |
| `api/v1/sounds_router.py` | `/sounds` | The notification-sound store |
| `api/v1/notifications_router.py` | `/notifications` | Notification preferences/config |
| `api/v1/skills_router.py` | `/skills` | Skill listing |
| `api/v1/messaging/router.py` | `/messaging` | The SSE bridge over the event bus |

### Router map (subset)

```mermaid
flowchart LR
    subgraph API["/api/v1"]
        H["/health + /setup"]
        AG["/agents + /agent-lists + /agent-registry + /agent-packages"]
        CH["/chat + /agent-chat (stream)"]
        SE["/sessions"]
        SY["/system + /settings + /runtime-config"]
        LO["/logs + /debug + /diagnostics"]
        PR["/providers* (10 routers) + /curated-models"]
        TO["/tools + /tool-permissions"]
        CO["/collections + /teams"]
        WF["/workflows + /compositions + /approvals + /triggers + /webhooks + /ab-tests"]
        WI["/wiki + /knowledge + /macros + /rag"]
        AN["/analytics + /cognitive/* + /*-profiles"]
        ME["/messaging + /notifications + /sounds + /images + /tts + /stt"]
        EA["/external-agent"]
    end

    subgraph DOM["Domain services"]
        DS_AG[domain/agents · agent_registry · agent_kits · agent_packages]
        DS_CH[domain/chat · sessions · title]
        DS_PR[domain/providers]
        DS_TO[domain/tools · collections]
        DS_WF[domain/workflows/services · workflows engine]
        DS_WK[domain/rag · macros · documents · graph]
        DS_MS[domain/messaging · external_agent · stt · tts]
        DS_ST[domain/settings · runtime_config · analytics · audit]
    end

    subgraph INF["Infrastructure"]
        DB[(main DB + documents DB)]
        CACHE[cache_service + ProviderModelCache]
    end

    H & SY & LO & ST --> DS_ST
    AG --> DS_AG
    CH & SE --> DS_CH
    PR --> DS_PR
    TO & CO --> DS_TO
    WF --> DS_WF
    WI --> DS_WK
    AN --> DS_ST
    ME --> DS_MS
    EA --> DS_MS

    DS_AG & DS_CH & DS_PR & DS_TO & DS_WF & DS_WK & DS_MS --> DB
    DS_PR & DS_TO --> CACHE
```

## Domain services overview

The domain layer holds 31 packages. The ones a reader will meet first:

### Agents (`domain/agents/`, `domain/agent_kits/`, `domain/agent_packages/`, `domain/agent_registry/`)
- `agents/services.py` — agent CRUD, execution-mode handling (`llm` /
  `simulated` / `hybrid`), provider/model wiring; `repository.py` — the one
  repository class in the tree; `persona.py`, `clone.py`, `purge.py`,
  `trash.py`, `workspace.py`, `export_service.py`, `shipped.py`,
  `selection_service.py`.
- `agent_kits/service.py` — the kit JOIN; `AgentKitService.sync_from_agent_slots()`
  converges the legacy `agents.kit_id` slot at every boot.
- `agent_packages/seeds.py` — the canned package blueprints, seeded idempotently.

### Chat & sessions (`domain/chat/`, `domain/sessions/`, `domain/title/`)
- `chat/services.py` — message persistence and stream support;
  `chat/token_budget.py` — per-conversation token accounting.
- `sessions/services.py` — session lifecycle (create/load/delete).
- `title/services.py` — auto-generated conversation titles.

### Providers (`domain/providers/`)
The largest service area. `services.py` + `config_service.py` +
`completion_service.py` manage provider CRUD, model discovery, and
completion abstraction. Supporting pieces: `discovery_service.py`,
`model_browser_service.py`, per-provider clients and browsers
(`openrouter_*`, `groq_client.py`, `deepseek_*`, `ollama_browser.py`,
`ollama_cloud_browser.py`), `factory.py` / `llm_factory.py` /
`litellm_route.py` for client construction, `scheduler.py` for opt-in model
sync, `rate_limiter.py`, `usage_tracker.py`, `cache_service.py` (in-memory +
`ProviderModelCache` table), `capabilities.py`, `availability.py`,
`readiness.py`, `refusal.py`, `local_occupancy_service.py`,
`curated_models_service.py`, `embeddings.py`, `env_key_store.py`,
`express_setup.py`.

### Tools (`domain/tools/`)
- `registry.py` — the in-memory `ToolRegistry`, single source of truth for
  tool schemas; `init_default_registry()` seeds built-in handlers.
- `execution_service.py` — runs tool calls; `validators.py` + `llm_schema.py`
  for schema shaping.
- `builtin/` — the built-in tool handlers (doc reader, vector stores,
  file/dir management, search, macro manager, sequential thinking, mode
  catalog, …).
- `models.py` — the tool tables (`tools`, `tool_categories`,
  `agent_tool_grants`, `agent_tools`, `tool_usage_logs`).
- `team_tools*.py`, `tool_permission*.py` — team toolboxes and permission
  grants (consumed by the teams router).

### Workflows (`domain/workflows/` + `backend/app/workflows/`)
- `domain/workflows/services/` — `orchestration_service.py` (multi-agent
  orchestration), `routing_service.py`, `composition_service.py`,
  `approval_service.py`, `trigger_service.py`, `version_service.py`,
  `ab_test_service.py`; schemas in `domain/workflows/schemas/`.
- `workflows/` (engine) — graph definitions (`graphs/`), node primitives
  (`nodes/`), `dispatcher.py`, checkpointing, retention
  (`retention.py`, `execution_history.py`), distribution to agents'
  inboxes, observability (Langfuse tracing), and the trigger scheduler
  (`triggers/scheduler.py`) with webhook dispatch
  (`triggers/webhook_handler.py`).

### Knowledge (`domain/macros/`, `domain/rag/`, `domain/documents/`, `domain/graph/`)
- `macros/services.py` — macro-set CRUD; `cmn_resolver.py` resolves
  `{{cmn:...}}` placeholders; `packs.py` + `seeds.py` install the shipped
  macro banks at boot; `export_service.py` + `backup_service.py` handle macro
  export/restore (with `db_retry_utils.py`).
- `rag/service.py` + `rag/schemas.py` — retrieval over the documents DB.
- `documents/` — docs-domain support for the wiki/help system
  (`Document`, `DocumentRelation`, `DocumentAnalytics` models).
- `graph/` — the derived knowledge graph (`derived.py`, `wiki.py`).

### Messaging & external agent (`domain/messaging/`, `domain/external_agent/`)
- `messaging/services.py` — `EventBusService` and the module-level
  `publish(topic, payload)` that every producer uses; the `/messaging` SSE
  endpoint subscribes to it. `notifications.py` + `notifications_config.py`
  hold the toaster's config, mute and restore heal; `sounds.py` the sound
  store.
- `external_agent/` — the ACP side panel's backend: `services.py`,
  `activation.py`, `timer_service.py` (pending timers rebuilt at boot).

### Platform (`domain/settings/`, `domain/runtime_config/`, `domain/analytics/`, `domain/logs/`, `domain/audit/`, `domain/verification/`)
- `settings/services.py`, `runtime_config/services.py` — persisted
  user/runtime configuration.
- `analytics/services.py` — aggregation queries for the dashboard/analytics
  endpoints.
- `logs/services.py` + `schemas.py` — structured log retrieval.
- `audit/` (`integrity.py`, `scrub.py`) and `verification/store.py` — the
  read-back checks and their records.
- Thin packages: `agent_lists/`, `workflow_lists/`, `assets/`, `testing/`,
  `trash/` (mostly schema-only or one service).

## Infrastructure

### Database (`backend/app/core/database.py`, `backend/app/infrastructure/database/`)

Two async SQLAlchemy engines run side by side:

1. **Main app DB** — `engine` + `AsyncSessionLocal`. Holds agents, sessions,
   messages, providers, tools, collections, macros, workflows, cognitive
   traces, system flags, … SQLite (`sqlite+aiosqlite`) with
   `check_same_thread=False`, a 30s lock timeout, `pool_pre_ping`, and
   `pool_recycle=3600`. The engine factory branches for a non-SQLite
   `DATABASE_URL`, but the shipped configuration is SQLite.
2. **Documents DB** — `documents_engine` + `DocumentsSessionLocal`,
   backing the wiki/help system. Same SQLite settings, separate URL
   (`documents_database_url`, else `data/cogitate_docs_en.db`).

Two SQLite-specific mechanics matter:

- **Foreign keys are enforced.** A `connect` listener runs
  `PRAGMA foreign_keys=ON` on every main-DB connection — without it SQLite
  silently ignores the declared `ondelete='CASCADE'`, and deleting a session
  orphans its messages.
- **Sessions own the transaction.** Both factories use
  `expire_on_commit=False`; commit/rollback happen in `get_db_session()` /
  `get_documents_session()`, never in endpoints.

All shared ORM models are declared in
`infrastructure/database/models.py` — **43 tables**, three of them on
`DocumentsBase`. `Base` tables include `Agent`, `ChatSession`, `ChatMessage`, `ChatAttachment`,
`RuntimeConfig`, `Provider`, `UsageLog`, `Log`, `ProviderModelCache`,
`ProviderSyncSchedule`, `UserSettings`, `MacroSet`, `AgentList`,
`WorkflowList`, `WorkflowTrigger`, `WorkflowVersion`, `ABTestConfig`,
`ABTestResult`, `CheatSheet`, `CognitiveTrace`, `SystemFlag`,
`CognitivePreset`, `MemoryProfile`, `CognitiveProfile`,
`FrontendAgentPackage`, …) plus the three `DocumentsBase` tables. The tool
tables sit in `domain/tools/models.py`. `core/database.py` imports the models
into `init_db()` / `init_documents_db()` so every model is registered on its
metadata before `create_all` runs.

### Caching

There is no separate caching package under `infrastructure/`; caching is
implemented in the domain layer:
- `domain/providers/cache_service.py` — provider/model response caching.
- `core/dependencies.py` — a lightweight `CacheService` (TTL from
  `settings.cache_ttl_seconds`, 300s default) exposed as a FastAPI dependency
  (`get_cache_service()`).
- `ProviderModelCache` table — persisted provider model listings, refreshed
  only by the sync schedules a user enables.

### Data access

There is no shared repository layer. Services query the ORM directly;
`domain/agents/repository.py` is the one repository class, used where a query
has multiple consumers.

## Startup sequence

`create_app()` in `backend/app/main.py` builds the app (CORS middleware,
the `/static` mount for profile images, the notification-sound seed — copies
missing curated `.wav` files only, never overwrites), includes the router,
then registers the external-access toggle and the access-evidence journal
(which rotates `access.log`). The `lifespan` context manager then runs
boot-time work:

```mermaid
sequenceDiagram
    participant L as lifespan (main.py)
    participant DB as core/database.py
    participant SEED as seeds (packages, macros, setup)
    participant REG as domain/tools/registry.py
    participant SCH as workflows/triggers/scheduler.py
    participant BUS as domain/messaging

    L->>DB: init_db() → create_all (schema FIRST)
    L->>SEED: external-access flag, agent packages, shipped macro packs, A-key macros, express setup
    L->>L: litellm.num_retries=3, retry_delay=2
    L->>L: report_last_shutdown() then mark_running()
    L->>DB: init_documents_db() → create_all (docs DB)
    L->>L: AgentKitService.sync_from_agent_slots()
    L->>REG: auto_sync_tools(session) — upsert registry tools → DB
    L->>REG: verify_tool_invariants(session) — observability check
    L->>SEED: seed_shipped_agents() (after tool sync)
    L->>SCH: scheduler.start() + load_triggers_from_database()
    L->>SCH: retention reconcile + hourly prune; provider sync; availability poll
    L->>L: ensure_pending_timers() (exa timers)
    L->>SCH: system sweep (one-shot, gated) + mute restore heal
    L->>BUS: inbox processor loop (gated)
    L-->>L: yield → serve requests
```

Step by step:

1. **Logging** — `setup_logging()` configures file-based logging before the
   app exists.
2. **Settings** — `get_settings()` (from `app.core.config`) is evaluated at
   import time and reused throughout.
3. **Schema first** — `init_db()` runs before any seed: every step below
   reads or writes tables, and a fresh install has none.
4. **Seeds** — external-access flag (`system_flags`); agent packages;
   shipped macro packs (before the A-key seed, because the pack carries the
   complete bank); A-key macro meta-topic + starter sets; the packaged
   express-setup picks (`express_setup.json` → `setup_picks`). All
   idempotent; none overwrites user edits.
5. **LiteLLM retry defaults** — `num_retries=3`, `retry_delay=2`, applied
   once as module globals. Per-request retry kwargs are forbidden: LiteLLM
   forwards unknown kwargs to provider APIs.
6. **Shutdown record** — `report_last_shutdown()` reads the previous
   instance's row *before* `mark_running()` writes ours; a failure here is
   logged, never fatal.
7. **Documents DB** — `init_documents_db()` creates/verifies the docs tables.
8. **Kit-slot sync** — `AgentKitService.sync_from_agent_slots()` converges
   the legacy `agents.kit_id` slot into the `agent_kits` JOIN (missing rows
   only, guarded).
9. **Tool sync + invariants** — `auto_sync_tools(session)` initializes the
   in-memory `ToolRegistry` and upserts each definition into the DB so
   `resolve_tools()` finds populated schema records;
   `verify_tool_invariants(session)` warns (non-blocking) about tool slugs
   missing DB records or null `arguments_schema`.
10. **Shipped agents** — `seed_shipped_agents()` runs *after* the tool sync
    because a kit is a tool-typed collection; it defers on an install where
    nothing answers chat yet.
11. **Trigger scheduler** — starts and loads persisted triggers; three
    maintenance jobs are then registered: workflow-run retention (hourly,
    self-gating, with a truthful `abandoned` reconciliation at boot), the
    provider catalog refresh (hourly, inert until a user enables a schedule),
    and the availability bridge's loopback poll.
12. **Exa timers** — `ensure_pending_timers()` rebuilds the pending timer
    records into scheduler jobs so they survive a restart.
13. **Startup sweep** — the system-audit graph is scheduled as a one-shot
    (`SYSTEM_SWEEP_DELAY_SECONDS`, 60s default), but only when both
    `startup_sweep_enabled` and the Exa background drain are on — a report
    filed into an inbox nothing empties is not scheduled, and the log says so.
    The mute restore heal runs regardless.
14. **Inbox processor** — a background loop
    (`INBOX_PROCESSOR_INTERVAL_SECONDS`, 900s default) moves Exa's inbox
    reports to `system-reports/` and toasts only when a report carries a
    warning; gated by the same Exa background flag.
15. **Shutdown** — a two-phase shutdown record (`begin_shutdown_record()`
    before draining, `complete_shutdown_record()` naming what finished and
    what was abandoned), the inbox task drained with a bound, the scheduler
    shut down `wait=True`, then `close_db()` disposes both engines.

## Conventions

- **Thin routers, fat services** — endpoints only validate + delegate; all
  business rules live in `domain/*/services.py`.
- **Pydantic at the boundary** — every router imports its schemas from the
  matching `domain/*/schemas.py`; responses are serialized through response
  models, never raw ORM objects.
- **Async everywhere** — `async def` endpoints, async SQLAlchemy sessions,
  `async with` session scoping.
- **Injection, not singletons** — DB sessions via
  `Depends(get_db_session)` / `Depends(get_documents_session)`;
  settings via `get_app_settings()`; cache via `get_cache_service()`.
- **Order matters in the aggregator** — specific prefixes
  (`/providers/config`, `/providers/usage`, `/providers/capabilities`,
  `/providers/sync-schedule`, `/workflows/templates`, `/multi-agent`,
  `/agent-lists`) are included before their generic counterparts
  (`/providers/{provider_id}`, `/workflows/{workflow_id}/...`, `/agents/...`).
  The comments in `router.py` document each ordering constraint.
- **Two databases, two bases** — main tables inherit `Base`; docs tables
  inherit `DocumentsBase`; sessions never cross databases.
- **Commit/rollback owned by the dependency** — endpoints do not call
  `commit()`; the session dependency commits on success and rolls back +
  re-raises on failure.
- **Startup sync keeps code truth** — the tool registry (code) is the single
  source of truth for tool schemas; `auto_sync_tools` pushes it into the DB
  at boot, and `verify_tool_invariants` surfaces drift.
- **Workflow API split** — workflow routers live in
  `backend/app/workflows/api/` rather than `api/v1/`, but are aggregated into
  the same `/api/v1` tree.
- **Producers publish, the UI subscribes** — cross-cutting events go through
  `domain.messaging.services.publish(topic, payload)`; the `/messaging` SSE
  endpoint is the one transport to the frontend.

## Related

- `backend/app/main.py` — app factory, middleware, lifespan
- `backend/app/api/v1/router.py` — the full router inventory (this doc's skeleton)
- `backend/app/core/database.py` — bases, engines, session factories, dependencies
- `backend/app/infrastructure/database/models.py` — the shared ORM models
- `backend/app/domain/` — service layer by feature area
- `backend/app/workflows/` — workflow engine + trigger scheduler + Phase 2/4 routers
- `wiki/atlas/ui/architecture/chat-architecture.md` — the chat stream contract in detail
