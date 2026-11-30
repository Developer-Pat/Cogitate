---
title: Error Handling & Recovery
type: atlas-devnote
category: tracing
order: 3
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/tracing]
---

# Error Handling & Recovery

## Current shape

- Streaming failures surface as SSE error events — never a silent truncation.
- Tool failures are wrapped into user-visible messages (`ToolExecutionResult.to_user_message()` →
  `tool_output`).
- `ErrorAnalysis` (the debugging page) aggregates stream and trace errors for diagnosis;
  `TraceAnalysis` shows the failed trace itself.

## Error taxonomy

| Error class | Where it surfaces | UI presentation |
|---|---|---|
| **Provider failure** (timeout, 5xx, bad key) | chat stream → SSE error event; `usage_logs.success=false` | error toast; the stream is marked failed; the outage tracker toasts on the 3rd consecutive client failure |
| **Tool execution failure** | `ToolExecutionResult.error` → `to_user_message()` → `tool_output` SSE event | a visible tool message |
| **Stream abort** (client disconnect, cancel) | generator cancellation | the stream ends; partial content stays |
| **Pipeline error** | the trace's own error record | `TraceAnalysis` shows the failed trace |

## Retry semantics

- **Provider calls** retry only when the agent has `fallback_enabled` — opt-in, `default=False`, so a
  failure is not silently masked by another provider.
- **Tool execution** does not retry: fail-visible, and the user decides.
- **Title generation** resolves through the capability ladder and has **no silent fallback**: a failed
  resolution is loud, with a structured reason the caller surfaces.

## Key principle

Failures are surfaced, never silent — SSE error events, error toasts, error badges, health warnings.
