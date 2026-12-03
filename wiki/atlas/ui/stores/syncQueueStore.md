---
title: syncQueueStore
type: atlas-store
path: frontend/src/stores/syncQueueStore.ts
confidence: high
verified: 2026-12-03
updated: 2026-12-03
tags: [type/store, domain/atlas-ui]
---
# syncQueueStore

**Path**: `frontend/src/stores/syncQueueStore.ts`
**Type**: store slice (Zustand `StateCreator`)

## Purpose

The offline sync queue slice of the Cognitive Hub store: messages that failed to reach the backend, kept in memory until the retry processor syncs them. `createSyncQueueSlice` is spread into `useCognitiveHubStore` beside the agent and stream slices.

Unlike the stream slice, this one is live: `StreamingService` enqueues, and `services/offlineSyncQueue.ts` drains and retries.

## State Shape

```typescript
export interface SyncQueueSlice {
  /** Messages pending sync to backend */
  pendingMessages: PendingMessage[]

  /** Number of messages pending sync */
  pendingSyncCount: number

  /** Add message to pending sync queue */
  addToPendingQueue: (sessionId: string, message: ConversationMessage) => void

  /** Remove message from pending queue (on successful sync) */
  removeFromPendingQueue: (messageId: string) => void

  /** Increment retry count for a message */
  incrementRetryCount: (messageId: string) => void

  /** Clear all pending messages */
  clearPendingQueue: () => void
}
```

`PendingMessage` (from `./types`): `{ id, sessionId, message, retryCount, createdAt, lastAttemptAt }`. The `id` is the **message's** id, so lookups are by message id.

## Actions

| Action | Behavior |
|---|---|
| `addToPendingQueue(sessionId, message)` | Appends `{ id: message.id, sessionId, message, retryCount: 0, createdAt/lastAttemptAt: Date.now() }` and sets `pendingSyncCount` to the new length. No dedupe. |
| `removeFromPendingQueue(messageId)` | Filters every entry whose `message.id` matches; recomputes `pendingSyncCount`. |
| `incrementRetryCount(messageId)` | Bumps `retryCount` and `lastAttemptAt` on the matching entry. |
| `clearPendingQueue()` | Empties the list and resets the count to 0. |

## Selectors / Exports

- `createSyncQueueSlice` — `StateCreator<CombinedState, [], [], SyncQueueSlice>`.
- `SyncQueueSlice` — the interface, imported by the sibling slices and `cognitiveHubStore.ts` for combined-state typing.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`StateCreator`) | lib | Slice factory typing |
| `./types` (`PendingMessage`) | types | Queue-entry shape |
| `../types/agentInteraction` (`ConversationMessage`) | types | The queued message |
| `./agentStore`, `./streamStore` | types only | `CombinedState` composition |

## Usage Example

```tsx
// Enqueued by StreamingService when a send fails offline
useCognitiveHubStore.getState().addToPendingQueue(sessionId, userMessage)
```

## Data Flow / Notes

- Written by `services/domain/StreamingService.ts` (`addToPendingQueue` for the user message and the assistant reply when the request fails).
- Drained by `services/offlineSyncQueue.ts`: `startRetryProcessor` attempts delivery, calls `removeFromPendingQueue` on success and `incrementRetryCount` on failure.
- Not persisted: `pendingMessages` and `pendingSyncCount` are absent from the hub's `partialize`, so the queue is per-tab and per-load.
- `pendingSyncCount` is maintained on every mutation but no UI reads it today.

## Related

- [[atlas/ui/stores/cognitiveHubStore]] — the composing store
- [[atlas/ui/stores/types]] — `PendingMessage`
- `services/offlineSyncQueue.ts` — the retry processor
- `services/domain/StreamingService.ts` — the producer
