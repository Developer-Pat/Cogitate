---
title: Capability Error Handling
type: atlas-devnote
category: tools
order: 2
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/tools]
---

# Capability Error Handling

How a tool/capability failure is represented and surfaced. The rule is fail-visible: a tool that cannot
run says so to the user; it never fails silently and never takes the chat stream down.

## Current shape

- `ToolExecutionResult` wraps every outcome (success, result, error). Its `to_user_message()` /
  `to_summary_message()` turn a failure into a `tool_output` SSE event — a visible tool message — rather
  than an exception into the stream.
- Permission and availability failures are produced BEFORE the handler runs, so a refused tool makes no
  call at all.

## Error taxonomy (`backend/app/domain/tools/execution_service.py`)

| Case | Detection | Result |
|---|---|---|
| **Not enabled** | the `agent_tools` junction row is missing or `is_enabled=false` | `ToolExecutionResult(error="Tool 'X' is not enabled for this agent")`, warning logged |
| **Not found** | no `tools` row for the slug | `ToolExecutionResult(error="Tool 'X' not found in database")` |
| **Execution failure** | the handler raises or returns an error | `ToolExecutionResult(error=<the error text>)` |

The three strings are the contract — grep them in `execution_service.py` rather than trusting a line
number (they sit at three sites in that file, two of them the `not found` case).

## Permission flow

- **Agent path** — `AgentToolService` resolves the agent's enabled tools; a missing/disabled row returns
  the "not enabled" error before any handler call.
- **System-manager path** (`agent_id=None`) — there is no junction row to check; access runs through
  `ToolPermissionService.check_permission` (collection-scoped grants, `default_tool_permission`).

## UI rendering

`to_user_message()` → `tool_output` SSE event → a visible tool message in the chat. The capability name
and the error text reach the user; `ErrorAnalysis` in the debugging view collects them for diagnosis.
