---
title: Agent Chat
type: atlas-api
path: backend/app/api/v1/agent_chat/router.py
category: api-atlas
order: 7
confidence: medium
verified: 2026-12-03
updated: 2026-12-03
tags: [type/api, domain/agent-chat, status/active]
---

# Agent Chat — API

> Router: `backend/app/api/v1/agent_chat/router.py`.
> Status: **ACTIVE** — agent-to-agent chat (the
> `chat_delegate`-style inter-agent communication).

## Purpose

Agent-to-agent conversation: the primary channel is a **WebSocket**
(`/api/v1/agent-chat/ws`) for live agent chat (SSE-style message
streams) and the UI-state bridge (state pushes and navigation requests)
— one socket, both jobs. HTTP surface: **presets** CRUD +
export/import (named agent-chat configurations).

## Endpoints (HTTP)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/agent-chat/presets` | List presets |
| `GET` | `/agent-chat/presets/{preset_id}` | Get one |
| `POST` | `/agent-chat/presets` | Create |
| `PUT` | `/agent-chat/presets/{preset_id}` | Update |
| `DELETE` | `/agent-chat/presets/{preset_id}` | Delete |
| `GET` | `/agent-chat/presets/export/all` | Export all |
| `POST` | `/agent-chat/presets/import` | Import presets |
| `POST` | `/agent-chat/ui-navigate` | Move the user's view to a route — body `{route, replace}`; broadcasts `navigation_request` to every connected UI-socket client |

### Session, message and traces (`router.py`)

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/agent-chat/session` | Create a chat session with an agent (optional cognitive config) |
| `DELETE` | `/agent-chat/session/{session_id}` | Delete a session and its messages |
| `POST` | `/agent-chat/message` | Send a message; returns a structured JSON response |
| `GET` | `/agent-chat/session/traces` | The most recent cognitive traces across sessions |
| `GET` | `/agent-chat/session/{session_id}/trace` | One completed session's cognitive trace |
| `GET` | `/agent-chat/metrics` | Aggregated performance metrics across pipeline runs |
| `GET` | `/agent-chat/status` | Is external (agent-to-agent) access enabled? |
| `PUT` | `/agent-chat/status` | Enable or disable external access |
| `GET` | `/agent-chat/trace-stream` | SSE stream of cognitive trace events |
| `GET` | `/agent-chat/ui-state` | The current UI-state snapshot |
| `POST` | `/agent-chat/ui-state` | Update the UI-state snapshot |

### `/agent-chat/ui-navigate` — the navigation channel

The one endpoint through which a **backend or an external agent moves the
frontend**. It returns immediately; the navigation happens asynchronously on the
client, so the response confirms the broadcast, not the move.

This is an HTTP surface rather than a registry tool **by necessity**: the
external agent (Exa) runs as its own process with its own tool list — the client
spawns it with `mcpServers: []` — so Cogitate's tool registry is unreachable by
it. Endpoints are how host capability reaches that agent.

See [[dev-notes/frontend/app-navigation-channels|Navigating the app]] for the
three channels a destination can open through.

## WebSockets

| Method | Path | Purpose |
|--------|------|---------|
| `WS` | `/agent-chat/ws` | Live agent chat stream **and** the UI-state bridge (state pushes, `navigation_request` from clients) |

## Auth

HTTP endpoints require a session; the agent-chat WS authenticates
on connect.

## Status

**ACTIVE** — the agent chat surface (chat_delegate path in
`chat/router.py` also drives agent-to-agent messages).

## Related

- [[atlas/api/routers/chat|Chat]] — user chat (/stream, /delegate)
- [[atlas/api/routers/agent-registry|Agent Registry]]
- [[dev-notes/agents/multi-agent-chat|Multi-Agent Chat (dev-notes)]]
