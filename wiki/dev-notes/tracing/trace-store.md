---
title: Trace Store
type: atlas-devnote
category: tracing
order: 5
confidence: medium
updated: 2026-12-15
tags: [type/dev-notes, domain/tracing]
---

# Trace Store

## Cognitive pipeline store

- **File**: pipeline_traces.db (data/pipeline_traces.db) — separate
  SQLite from cogitate.db. **The single cognitive-trace store** —
  the main DB carries no `cognitive_traces` table (migration
  0056 dropped it); reads point here.
- **Purpose**: persist per-request pipeline traces without
  contention on the main DB.
- **TTL**: 30-day pruning on each write (same transaction as insert).
- **Store**: backend/app/services/cognitive_pipeline/trace_store.py.

## Backup

- pipeline_traces.db is included in DB backups (backup_db.py +
  supplemental copies — see backups/<ts>/).

## Trace record schema (cognitive pipeline)

`pipeline_traces.db` → table `cognitive_traces` (verified from
trace_store.py):

| Column | Type | Notes |
|--------|------|-------|
| `id` | INTEGER PK AUTOINCREMENT | |
| `session_id` | INTEGER NOT NULL | chat session |
| `message_id` | INTEGER | nullable |
| `trace_json` | TEXT NOT NULL | the full trace tree (serialized) |
| `metrics_json` | TEXT | metrics payload (latency, tokens) |
| `memory_delta_json` | TEXT | memory changes applied |
| `error` | TEXT | error message when the pipeline failed |
| `created_at` | DATETIME default CURRENT_TIMESTAMP | |

**tool_calls wired from real sources**: `metrics.tool_calls`
is filled at the `chat/stream` save site from REAL sources —
the ToolCallTracker counts every executed tool call
(`get_summary()["total_calls"]`); `executor_trace.metadata
["tool_iterations"]` is the fallback when no tracker exists
(delegate/stub paths). Filled BEFORE the SSE trace event + save,
so the live Debugging view and the DB both show the truth. 5
regression tests (test_tool_calls_metric.py). The stream path needs
the provider route: `ollama` forces format=json, so
`litellm_route.litellm_model_string()` routes it to `ollama_chat`
(see the Known Issues entry). The cognitive pipeline's own
executors do not set it (they call acompletion without
tools=) — that path stays 0 by design.

**Metrics are finalized on every exit path**: `metrics_json` carries
real values — a `_finalize_metrics()` helper runs on ALL 8 exit paths
(duration/tokens summed from whatever components ran; `llm_calls=1`
when the executor made a call — including failed attempts, whose
strategy + error land on the component trace). `pipeline.py` populates
`total_duration_ms`/`total_tokens` on every path, not just the full
success one. `tool_calls`/`cache_hits` have NO source in the cognitive
pipeline (executors call `acompletion` without `tools=`; nothing reads
cache info) — they stay 0 by design, reserved for when the pipeline
gains tool execution. `GET /api/v1/agent-chat/metrics` aggregates the
real values.

**Query APIs**: the agent-chat endpoints read from this store:
- `GET /api/v1/agent-chat/session/traces?limit=N` — recent traces
- `GET /api/v1/agent-chat/metrics` — aggregated pipeline metrics
- `GET /api/v1/agent-chat/trace-stream` — SSE live trace stream
The CognitiveTraceViewer + TraceAnalysis components (Debugging
page) consume these; this file is the single source of trace records.
