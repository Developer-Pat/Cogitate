---
title: Cognitive Hub
type: atlas-devnote
category: agents
order: 3
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/agents]
---

# Cognitive Hub

The frontend↔backend coordination layer: boot hydration of the hub state, and the UI-state bridge.

## Current shape

- **Frontend** — `CognitiveHubProvider` (`frontend/src/providers/CognitiveHubProvider.tsx`) is a plain
  component, NOT a context provider: the Zustand store is the source of truth. It mounts once at the app
  root, hydrates the hub store from persisted state (`cogitate-hub-storage`), restores the active
  agent/session, starts the offline retry processor on mount and stops it on unmount. It polls nothing.
- **Backend** — there is no "hub" package. The coordination surfaces are the `/agent-chat` API
  (session, message, UI state) and the UI-state WebSocket.

## Hub state store

`cognitiveHubStore` (`frontend/src/stores/`) composes three slices — `agentStore`, `streamStore`,
`syncQueueStore` — over `devtools` and a scoped `persist` (localStorage / sessionStorage / none,
driven by `persistenceScope`).

## The bridge

`useUIStateBridge` (`frontend/src/hooks/useUIStateBridge.ts`) over the WebSocket client
`frontend/src/services/uiStateBridge.ts`:

- connects and disconnects the UI-state socket;
- pushes state outward — route, sidebar collapsed, theater mode, active agent and session, theme —
  deduplicated against the last snapshot, with a 30 s ping;
- handles incoming `navigation_request` messages, the backend-driven in-place navigation channel;
- returns `{ isConnected, latestState, pushState, reconnect }`.

`isConnected` renders as the sidebar header's status dot.
