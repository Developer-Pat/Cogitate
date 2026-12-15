---
title: Database Schema
type: atlas-entity
path: backend/app/infrastructure/database/models.py
confidence: medium
verified: 2026-11-29
updated: 2026-12-15
tags: [type/entity, domain/entities]
---

# Database Schema

Row counts below are the live install measured at this walk; table and
column lists are the schema itself (54 tables built by the models —
43 in `infrastructure/database/models.py`, the rest on their domain
modules).

## Database inventory

| DB | Location | Purpose |
|---|---|---|
| Main app | `cogitate.db` (project root) | **56 tables on a live install** — the 54 the models build, plus `alembic_version` and the runtime `_sqlite_manager_audit_log` (57 with SQLite's own `sqlite_sequence`) — agents, chat, sessions, providers, curated_models, tools, macros, workflows, collections, capabilities (alembic chain `0001`–`0004`) |
| Workflow checkpoint journal | `checkpoints.db` (project root, the default rooted path) | LangGraph workflow state (SqliteSaver); separate from the main DB |
| Documents | `data/cogitate_docs_en.db` | document corpus for RAG |
| Pipeline traces | `data/pipeline_traces.db` | per-request pipeline traces (30-day TTL) — **the single trace store** |
| Cognitive memory | `data/cognitive_memory.db` | shared memory store (the KV store's default) |
| Vector | `data/system_docs_vector.db`, `data/system_code_vector.db` | RAG/doc and code indexing embeddings |
| Per-agent memory | `agents/<workspace_key>/cognitive_memory.db` | deep-agent memory |

**Topology principle** (see
[[dev-notes/configuration/database-topology|Database Topology]]):
the main DB holds identity + config (what the system IS); side
journals hold high-volume state (what the system DID):
`checkpoints.db` (workflow state), `pipeline_traces.db` (traces).
Each has exactly one home:

- **Traces** — `pipeline_traces.db` only. The main DB carries no
  `cognitive_traces` table, and the agent-chat trace reads point
  there.
- **Per-agent isolation** — each deep agent's `cognitive_memory.db`
  under its workspace key. There is no per-agent `cogitate.db` and no
  `agents/.templates/`.
- **The test checkpointer** — redirected to a tmp path by the test
  conftest, so tests never write the root `checkpoints.db`.

## Main schema notes

- **Migration-managed**: `init_db`'s `create_all` builds a fresh
  database from the models, and the alembic chain carries an existing
  one forward: `0001` baseline → `0002` `setup_picks.model_id` nullable
  → `0003` `setup_picks` table → `0004` the thirteen missing indexes.
  The startup seam (`apply_pending_migrations`, after `init_db` and
  before the seeds) stamps or upgrades an existing database. See
  [[dev-notes/configuration/alembic-migrations]].
- **Curated models**: `curated_models` (provider_id FK, model_id,
  name, category, verified, thinking, location) — the DB is the
  source of truth; the frontend seed is the fallback.
- **Providers**: `providers` + keys in `.env`
  ([[dev-notes/configuration/configuration-surface|Configuration
  Surface]]) — the table carries no key column at all.
- **Agents**: `agents` + `agent_versions` + `agent_templates` +
  `agent_tools` (enablement) + `agent_tool_grants` (keyed-tool
  grants) + `agent_kits` + `health_dismissed_at`.
- **Macros**: `macro_sets` + `meta_topics` (AgentMacroService).
- **Workflows**: `workflow_kinds` + `workflow_*` tables +
  `workflow_execution_history` (execution identity — see
  [[dev-notes/tracing/trace-store]] and the execution-identity
  proposal) + the dormant `ab_test_*` family.

## Table-by-table reference

### Core: agents & chat

**agents** (2 rows, 28 cols) — agent registry:
`id, name, description, provider, model, system_prompt, is_active,
profile_image_url, created_at, updated_at, parameters, template_id,
preferred_providers, fallback_enabled, allow_delegation, is_builtin,
execution_mode, behavior_config, cognitive_profile_id,
health_dismissed_at, skills, tags, workspace_key, deleted_at,
archived_path, kit_id, llm_spec, package_id`.
`workspace_key` is how the folder is found; `deleted_at` +
`archived_path` are the recoverable delete.

**chat_sessions** (9) — `id, title, agent_id FK, is_active, source,
created_at, updated_at`

**chat_messages** (133) — `id, session_id FK, role, content,
token_count, model, created_at, provider, total_time_ms,
tokens_per_second, metadata` (see
[[dev-notes/agents/message-metadata|Message Metadata]])

**chat_attachments** (0) — `id, session_id FK, original_filename,
stored_filename, file_type, file_size, file_path, mime_type,
created_at`

`conversation_states` and `conversation_summaries` are gone.

### Providers & models

**providers** (6) — `id, name, display_name, base_url, is_active,
priority, provider_type, config (JSON), created_at, updated_at,
is_default`. No key column: keys live in `.env` (EnvKeyStore).

**curated_models** (19) — `id, model_id, model_name, provider_id FK,
category, description, context_length, is_free, is_active,
created_at, updated_at, verified, thinking, location` — the
human-curated list (DB = source of truth; frontend seed = fallback).

**provider_model_cache** (475) — the live catalogs discovered per
provider: `provider_id FK, model_id, name, display_name,
description, context_length, pricing_prompt, pricing_completion,
top_provider, architecture, modality, tokenizer,
in_context_training, function_calling, is_cached, cached_at,
expires_at, raw_data`

**provider_sync_schedules** (1) — `provider_id,
sync_interval_hours, last_sync_at, next_sync_at, sync_enabled,
last_sync_status`

**capabilities** (9) + **capability_services** (10) — the service
resolver's tables: a capability (key, label, kind, enabled) and the
ordered services that may answer it (provider, model, thinking,
require_location, service_name).

**setup_picks** (5) — the express-setup offers: provider/model/tier,
what each needs (env var, URL), and the `why` copy.

### Tools

**tools** (50) — `id (TEXT), name, slug, description, version,
category_id, provider, type, config_schema (JSON), endpoint,
timeout_ms, requires_auth, icon, color, tags (JSON), is_active,
is_builtin, usage_count, created_at, updated_at,
arguments_schema (JSON), capability, access_tier`

**tool_categories** (6) — `id, parent_id, name, slug, description,
icon, sort_order, created_at, updated_at`

**agent_tools** (10) — junction: `agent_id, tool_id, is_enabled,
priority, config, created_at, updated_at`

**agent_tool_grants** (21) — the keyed-tool grant: `agent_id,
tool_id, granted_by, scope, expires_at, created_at`

**agent_kits** (4) — `agent_id, kit_id, created_at` (the kit slot)

**agent_packages** (2) — the blueprints: `name, description, kit_id,
skills, llm_spec, is_active`

**team_tools** (0) — team-tool assignments: `team_id, tool_id,
source_type, source_id, priority, is_active, config`

**tool_collection_permissions** (24) — `tool_id, collection_id,
permission_level, created_at, updated_at`

**tool_usage_logs** (0) — `tool_id, agent_id, session_id, success,
execution_time_ms, error_message, log_metadata`

**agent_timers** (3) — `timer_id, context, fires_at,
duration_seconds, status` (the set-timer tool)

### Usage & health

**usage_logs** (21) — `id, session_id, agent_id, provider, model,
prompt_tokens, completion_tokens, total_tokens, cost_usd,
response_time_ms, success, error_message, created_at` — the LLM call
history and **the health-scan source** (naive-UTC timestamps).

**shutdown_records** (21) — `phase, started_at, completed_at,
in_flight_json, completed_json, abandoned_json, reason` — what the
lifespan's shutdown report reads.

### Macros

**macro_sets** (96) — `id, user_key, topic, name, description,
f1_macro..f5_macro, is_active, sort_order, namespace, created_at,
updated_at`

**meta_topics** (33) — `id, user_key, namespace, name, description,
topic_mappings (JSON), is_active, created_at, updated_at`

### Workflows

**workflow_kinds** (10) — `name, description, builder_key,
product_type` — the kinds the resolver can build.

**workflow_templates** (36) — `id (TEXT), name, description,
category, version, author, tags, workflow_type, config, is_public,
is_customizable, inputs, kind_id`

**workflow_compositions** (6) — `name, description, config_json,
version, tags, is_active`

**workflow_versions** (3) + **ab_test_configs** (5) +
**ab_test_results** (23,240) — the DORMANT experimentation family
(kept as test material; see [[atlas/api/routers/ab-tests|A/B Tests]]).
`ab_test_results.execution_id` joins `workflow_execution_history.id`
(the execution-identity join).

**workflow_approvals** (0), **workflow_triggers** (5),
**workflow_lists** (7)

**workflow_execution_history** (177) — execution identity records,
written on every run (start/complete/error) with template, agent
link (metadata JSON), input/output, elapsed; DELETE endpoint +
30-day prune available. The anonymous `wf-<uuid>` checkpoint thread
is backed by a first-class record.

### Cognitive

**cognitive_profiles** (8) — pipeline behaviour profiles: `name,
description, context_builder, executor, response_formatter,
memory_profile_id, config_json, is_builtin`

**memory_profiles** (3) — `name, strategy, window_size,
persistence, compaction_threshold, summarization, config_json`

`cognitive_traces` is gone: the main-DB table was never written; the
live traces are in `pipeline_traces.db`, and the agent-chat trace
reads (session/traces, metrics, trace-stream) point there.

**cognitive_presets** (0)

### Platform

**logs** (46), **collections** (8, with `default_tool_permission`) +
**collection_items** (16), **agent_lists** (2), **agent_templates**
(4), **agent_versions** (0), **frontend_agent_packages** (5),
**prompt_templates** (0), **runtime_configs** (0), **user_settings**
(1), **system_flags** (8 rows — `external_access_enabled` and the
other flags), **system_manager_config** (0) +
**system_manager_config_records** (0), **documents** (0) +
**document_analytics** (0) + **document_relations** (0) (RAG docs —
empty in this DB), **alembic_version** (1),
**_sqlite_manager_audit_log** (0)

`execution_plans` and the legacy macro-set tables are gone.
