---
title: offlineSyncQueue
type: atlas-service
path: frontend/src/services/offlineSyncQueue.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# offlineSyncQueue

**Path**: `frontend/src/services/offlineSyncQueue.ts`
**Type**: service — module functions plus one module-level timer; no class and no singleton object

## Purpose

The retry processor for chat messages that failed to reach the backend. The queue itself is not here: it lives
in the `pendingMessages` slice of `cognitiveHubStore` (composed from `stores/syncQueueStore.ts`). This module
is the timer that drains it.

**Nothing reaches the queue today, and the drain sends nothing.** `sessionSyncService.syncMessage()` — the call
both this processor and `StreamingService` use — is a no-op that logs and resolves: it cannot throw, so the
producer's `catch` never fires, and a message that does reach the queue is removed on its first attempt without
being sent. The machinery below is real; the traffic through it is not.

## Exported API

```typescript
export function startRetryProcessor(): void   // idempotent — a second call is a no-op
export function stopRetryProcessor(): void
export async function processPendingQueue(): Promise<void>
```

## Data Flow / Notes

- **One shared interval, 2 s.** `startRetryProcessor()` runs `processPendingQueue()` every 2 s; the module
  keeps a single timer handle, so starting twice does not double the rate.
- **Backoff is per message, not per tick.** Each pending message carries `lastAttemptAt` and `retryCount`;
  a message is skipped until `lastAttemptAt + delay` has passed, where
  `delay = min(1000 · 2^retryCount, 16000)` with **±25 % jitter** — so 1 s, 2 s, 4 s, 8 s, 16 s, spread.
- **Five attempts, then the message is dropped.** At `retryCount >= 5` the entry is removed from the queue and
  an error is logged. A message that never syncs is lost, not parked: there is no dead-letter list.
- **Success** calls `sessionSyncService.syncMessage(sessionId, message)` and removes the entry; **failure**
  increments the count and leaves it. Both paths log through `frontendLoggingService`. Because `syncMessage()`
  never rejects, in practice the first attempt after the backoff always "succeeds" and the entry is dropped —
  the queue empties without a re-send.
- A drain with an empty queue returns without logging.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useCognitiveHubStore` | `@/stores/cognitiveHubStore` | read `pendingMessages`; remove / increment on each attempt |
| `sessionSyncService` | `@/services/sessionSyncService` | the attempt — `syncMessage()` is a logged **no-op** (the backend auto-saves during chat), so the attempt resolves without sending anything |
| `frontendLoggingService` | `@/services/frontendLoggingService` | attempt, success and give-up lines |

## Consumers

`providers/CognitiveHubProvider.tsx` — the only consumer, and the app's lifecycle owner: it starts the
processor on mount and stops it on unmount.

## Usage Example

```tsx
import { startRetryProcessor } from '@/services/offlineSyncQueue'
startRetryProcessor()
```

## Related

- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — the transport each retry calls, whose
  `syncMessage()` is a no-op
- [[atlas/ui/services/domain/StreamingService|StreamingService]] — the producer, which enqueues the user and
  assistant messages when a send fails
- `frontend/src/stores/syncQueueStore.ts` — the slice definitions; `cognitiveHubStore` composes them

## Deprecation / Obsolete Notes

Running and wired at the app root, but inert: nothing populates the queue (`StreamingService`'s producer
catches a call that cannot throw) and the processor drains by removing without sending.
