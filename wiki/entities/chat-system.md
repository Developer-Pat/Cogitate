---
title: Chat System
type: atlas-entity
path: backend/app/api/v1/chat/
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Chat System

## Overview

Chat is SSE-streamed: the frontend posts to `/chat/stream` and renders
events as they arrive. Two distinct paths (important):

- **generate_stream** (`POST /chat/stream`) — user chat: SSE
  streaming, session + message persistence, tool execution, trace
  capture.
- **chat_delegate** (`POST /chat/delegate`) — agent-to-agent,
  READ-ONLY: no session/message creation; reads agent config, calls
  the LLM, returns the result (see
  [[dev-notes/agents/multi-agent-chat]]).

The event contract is typed (`chat_events.py`): every event is a
`(topic, payload)` pair, `chat:<session_id>:<kind>`, and the SSE
formatter renders those same dicts. The messaging bus publishes the
same contract, so a stream consumer and a bus subscriber read one
vocabulary.

## Backend surface (api/v1/chat/)

`router.py` carries the four endpoints:

- `POST /stream` — the main streaming chat endpoint
- `POST /delegate` — agent-to-agent delegation
- `GET /sessions/{session_id}` — session messages
- `POST /completions` — non-streaming completion

Attachments and titles have their own routers (`attachments_router.py`,
`title_router.py`). The package's support modules: `context.py`
(prompt assembly), `tool_execution.py` + `tool_call_tracker.py`,
`finalization.py`, `error_handling.py`, `cognitive_sse.py`,
`chat_events.py`, `logging_service.py`, `llm_utils.py`.

## Frontend flow

1. AgentInteraction page receives the message.
2. `useChatStreaming` drives the stream lifecycle; `StreamingService`
   (`services/domain/StreamingService.ts`) creates messages and runs
   the callback chain into the store.
3. SSE events render incrementally; cognitive traces surface through
   `cognitive_sse.py` into `CognitiveTraceViewer` (the debugging
   feature) and the agent-interaction overlay.

## Streaming details

- SSE format: `text/event-stream`, `Cache-Control: no-cache`.
- Errors surface as SSE error events — never silent truncation.

## SSE event schema

Eight kinds (`chat_events.py`): `session_id`, `context_built`,
`executor_started`, `executor_progress`, `executor_completed`,
`memory_updated`, `response_formatted`, `trace_complete`. The chunk
and progress kinds are high-frequency and publish with
`record=False` — no ring-buffer churn. Payload shapes are documented
in [[dev-notes/tracing/tracing-architecture|Tracing Architecture]].

## Frontend store shape

`useChatStreaming` (stream lifecycle) + `streamStore` (zustand —
chunks, status, error) + `useSystemMacrosStore`
(`macroSetsStore.ts`) for macro/topic state (surface-scoped F/A
selections; the legacy `chatMacrosStore` / `topicStore` are gone).
Server state via TanStack Query. See
[[atlas/ui/stores/Stores Index|Stores]].
