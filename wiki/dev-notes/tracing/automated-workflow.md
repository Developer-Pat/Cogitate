---
title: Automated Trace Workflow
type: atlas-devnote
category: tracing
order: 2
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/tracing]
---

# Automated Trace Workflow

How traces are captured without anyone asking for one.

## Capture points

1. **The chat stream** — `api/v1/chat/router.py` wraps the stream in `_traced_stream()`, which records
   the turn's trace; tool calls are tracked by `api/v1/chat/tool_call_tracker.py`
   (`start_chain` / `record_hop` / `complete_hop`), and the events are emitted by
   `api/v1/chat/cognitive_sse.py`.
2. **Pipeline execution** — the cognitive pipeline writes completed traces through
   `services/cognitive_pipeline/trace_store.py` (`save_trace()`), which prunes traces older than
   `TRACE_TTL_DAYS` (30) on each write.
3. **The UI subscribes over SSE** — `cognitive_context_built`, `cognitive_executor_started`,
   `cognitive_executor_progress`, `cognitive_executor_completed`, `cognitive_memory_updated`,
   `cognitive_response_formatted`, `cognitive_trace_complete`. The contract is
   [[dev-notes/tracing/tracing-architecture|Tracing Architecture]]; the viewer is the chat's
   `CognitiveTraceDebugOverlay` and the debugging page's `CognitiveTraceViewer`.
