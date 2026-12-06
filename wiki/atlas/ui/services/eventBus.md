---
title: eventBus
type: atlas-service
path: frontend/src/services/eventBus.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# eventBus

**Path**: `frontend/src/services/eventBus.ts`
**Type**: service — `class EventBusImpl` behind the singleton `eventBus`; imports nothing

## Purpose

The frontend's one pub-sub channel: typed-by-convention string channels, subscribe/unsubscribe with cleanup, and
handler isolation. It exists so components can react to backend events without knowing the transport.

**Exactly one module emits.** `services/messagingFeed.ts` — the SSE bridge — is the only caller of `emit()`; the
thirteen subscribers are hooks and panes. The bus is the seam between the two, and it carries no payload typing
(`unknown`) and no channel registry.

## Exported API

```typescript
export type BusHandler = (payload: unknown) => void

class EventBusImpl {
  subscribe(channel: string, handler: BusHandler): () => void  // returns the unsubscribe
  unsubscribe(channel: string, handler: BusHandler): void
  clear(): void            // drop every subscription
  emit(channel: string, payload: unknown): void
  get size(): number       // subscriber count, for diagnostics
}

export const eventBus = new EventBusImpl()
```

## Data Flow / Notes

- **Wildcards are a trailing `*` only.** A channel ending in `*` is stored separately and matches every topic
  with the prefix (`'workflow:*'` → anything starting `workflow:`); there is no interior or leading wildcard and
  no globbing.
- **Exact and wildcard handlers both fire.** A subscriber to `workflow:run:*` and one to `workflow:run:done` both
  receive the event, in registration order within each list — exact first, then wildcards.
- **Handlers are isolated.** `safeDispatch` wraps each call in try/catch and reports to `console.error`, so one
  throwing subscriber cannot stop the fan-out. Nothing else is done — no retry, no reporting through the logging
  funnel.
- **`subscribe()` returns the cleanup**, which is the React-effect contract: every subscribe has its unsubscribe.
  The returned closure removes that exact `(channel, handler)` pair.
- **Channel names are conventions, not an enum.** The bridge forwards the backend's topic names as-is
  (`workflow:<id>:started`, `batch:<id>:done`, `notify:*`, `system:*`), so a typo in a subscriber is a silent
  no-match rather than an error.
- **`clear()` is for teardown and hot reload** — it drops both lists; nothing in the app calls it.

## Consumers

Thirteen modules subscribe: `hooks/useTracePanel`, `useAgentSync`, `useCollectionSync`, `useMacroSync`,
`useCancellingNotice`, `useRunEstimator`, `useNotifyBridge`, `useTeamSync`, `useSessionSync`, `useDomainSync`,
`components/agentPanel/AgentPanel.tsx`, `pages/ExaChat.tsx`, and `services/messagingFeed.ts` (the sole emitter).

## Related

- [[atlas/ui/services/messagingFeed|messagingFeed]] — the only emitter; it translates SSE frames into channels
- [[atlas/ui/services/uiStateBridge|UIStateBridge]] — the other realtime channel, which is state sync, not events

## Deprecation / Obsolete Notes

Active — the only pub-sub in the frontend. Single-emitter by construction today; more emitters would need no
change here.
