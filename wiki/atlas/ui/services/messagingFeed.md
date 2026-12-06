---
title: messagingFeed
type: atlas-service
path: frontend/src/services/messagingFeed.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# messagingFeed

**Path**: `frontend/src/services/messagingFeed.ts`
**Type**: service — module-level singleton with a topic registry; no class, no object

## Purpose

One SSE connection, shared by every consumer, feeding [[atlas/ui/services/eventBus|eventBus]]. The backend's
`/api/v1/messaging/stream` takes a comma-separated set of topic patterns; this module holds the **union** of what
the mounted consumers asked for, reconnects with the union when it changes, and closes when it empties — so no
consumer can silently kill another's stream.

**It parses SSE by hand, deliberately.** The backend sends `event: <topic>` with dynamic names
(`workflow:<uuid>:started`), and the browser's `EventSource` only dispatches named events to listeners registered
in advance — impossible for unknown UUIDs. A `fetch` reader parses every line and emits on the bus whatever the
event name is, which is the only shape that supports wildcards.

## Exported API

```typescript
addTopics(topics: string): void        // one consumer's group, e.g. 'workflow:*,batch:*'
removeTopics(topics: string): void     // close when the union empties
connectMessaging(topics: string): void // legacy: REPLACES the registry with this one group
disconnectMessaging(): void            // close, no reconnect; clears the union
```

## Data Flow / Notes

- **The registry is a set of strings.** A group is one comma-joined string; two consumers asking for overlapping
  patterns are two groups, not a merged set. Re-adding a group already present does not reopen the stream.
- **Reconnect is on any change.** `addTopics`/`removeTopics` tear the connection down and reopen with the new
  union; `reconnectAndOpen()` also resets the backoff to 3 s.
- **Backoff doubles per attempt to a 30 s cap**, scheduled only if no timer is already pending and a union exists.
- **The visibility gate.** While `document.visibilityState === 'hidden'` the feed releases its connection and the
  registry survives; becoming visible reopens with the same union. This exists for the browser's ~6-connections-
  per-host budget — a hidden tab's idle feed was starving the active tab's fetches. It governs **only** this idle
  feed: in-flight chat reply streams are never touched.
- **Heartbeats are dropped.** A completed event named `heartbeat` is not emitted; every other name is.
- **Payloads are JSON when they parse**, otherwise the raw string is passed as `unknown`.
- **Intentional closes are silent.** Each `open()` closes over its own `AbortController` — a newer open reassigns
  the module-level one, so checking the module variable misread deliberate aborts as stream errors (an error-log
  storm). An abort of the local controller returns without logging or scheduling.
- **Every reconnect path goes through `scheduleReconnect()`**: a clean stream close, a real abort, and a network
  error all retry. None of them counts as a backend outage.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `eventBus` | `@/services/eventBus` | the only emitter of channels in the app |
| `API_BASE_URL` | `@/services/apiClient` | the stream URL's base |
| `frontendLoggingService` | `@/services/frontendLoggingService` | one error line for a real interruption |
| `GET /api/v1/messaging/stream?topics=` | backend (`messaging` router) | the feed itself, with `heartbeat` seconds |

## Consumers

Twelve: the sync hooks `useAgentSync`, `useSessionSync`, `useTeamSync`, `useCollectionSync`, `useMacroSync`,
`useDomainSync`, plus `useNotifyBridge`, `useTracePanel`, `useRunEstimator`, `useCancellingNotice`,
`components/agentPanel/AgentPanel.tsx` and `pages/ExaChat.tsx`. Each adds its group on mount and removes it on
unmount; the union is what keeps the single connection alive while any of them is mounted.

## Usage Example

```ts
import { addTopics, removeTopics } from '@/services/messagingFeed'

useEffect(() => {
  addTopics('agent:*,workflow:run:*')
  return () => removeTopics('agent:*,workflow:run:*')
}, [])
```

## Related

- [[atlas/ui/services/eventBus|eventBus]] — where every parsed event lands
- [[atlas/ui/services/uiStateBridge|UIStateBridge]] — the other realtime channel: UI state over a WebSocket, not
  backend events
- [[dev-notes/messaging-system]] — the backend side of the same stream

## Deprecation / Obsolete Notes

Active. `connectMessaging()` is the legacy single-topic entry point and still works, but it **replaces** the
registry — new consumers must use `addTopics`/`removeTopics` or they will evict everyone else's topics.
