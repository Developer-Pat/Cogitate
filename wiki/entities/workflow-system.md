---
title: Workflow System
type: atlas-entity
path: backend/app/workflows/ + backend/app/domain/workflows/kinds/registry.py
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Workflow System

## Overview

**LangGraph workflows** (`backend/app/workflows/`): graphs under
`graphs/`, nodes under `nodes/`, state in `state/workflow_state.py`.
A kind resolves to its graph through `KIND_GRAPH_FACTORIES` in
`domain/workflows/kinds/registry.py` — a lazy-import table mapping
kind → (module, factory).

## Kinds and graphs

Eight kinds: `agent-task` (the generic agent job — the node reads
`agent_id` + the task, so any agent runs any task), `file-processing`,
`batch-orchestration`, `context-indexing`, `tag-survey`, `chain`,
`simple`, `system-audit`. Graphs outside the kind table:
`multi_agent_graph`, `monitor_graph`, `composition_graph`, and the
default-provider test graphs.

## Dispatch

A workflow resolves by name — kind, or a template's kind — to its
compiled graph; results return as structured data. Dispatch is what
the run API, the trigger scheduler and the monitor family all go
through.

## Supporting systems

- **Triggers**: `triggers/event_router.py` (DB events),
  `triggers/scheduler.py` (schedules), `triggers/webhook_handler.py`.
- **Checkpointing**: `checkpointing/`.
- **Retention**: `retention.py` — the run windows and the prune that
  honours them (identity rows + debug snapshots).
- **Execution history**: `execution_history.py`; error semantics in
  `error_handling/`.
- **Products**: `distribution/` — the distributor ABC plus the
  builtin file and display distributors (a run's product lands in
  `data/monitor/` and the display index).
- **Agent versioning + A/B testing**: `agent_versioning/`
  (registry, ab_testing, `api/router.py`).
- **Observability**: `observability/langfuse_config.py` plus the
  cognitive pipeline's `trace_store` ring buffer.
- **API**: `workflow_router`, `composition_router`,
  `triggers_router`, `webhooks_router`, `approval_router`,
  `multi_agent_router`, `template_router` (`workflows/api/`).
- **Monitor family**: rss-monitor + market-watch + readiness-check
  templates — the first real user-facing workflows
  (`graphs/monitor_graph.py`, `nodes/monitor_nodes.py`, seeded by
  `scripts/core/seed_monitor_templates.py`). Cross-run dedup state
  lives in `data/monitor/state.json`, not checkpoint state (fresh
  thread per fire). Readiness reuses RunPostTool across the
  asyncio.run bridge — the graph router invokes synchronously.

See [[dev-notes/workflows/workflow-architecture]] for the full
picture.
