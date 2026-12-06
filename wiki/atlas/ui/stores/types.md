---
title: types (stores)
type: atlas-store
path: frontend/src/stores/types.ts
confidence: high
verified: 2026-12-05
updated: 2026-12-05
tags: [type/store, domain/atlas-ui]
---
# types (stores)

**Path**: `frontend/src/stores/types.ts`
**Type**: store (shared types, type-only module)

## Purpose

The two types shared across the store layer, kept out of `cognitiveHubStore.ts` so the slices can import them without importing the store.

## Exported API

```typescript
export type PersistenceScope = 'local' | 'session' | 'none'

export interface PendingMessage {
  id: string
  sessionId: string
  message: ConversationMessage   // from ../types/agentInteraction
  retryCount: number
  createdAt: number
  lastAttemptAt: number
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `../types/agentInteraction` (`ConversationMessage`) | type only | The queued message |

No runtime imports; the module emits no JavaScript beyond its types.

## Consumers

- `stores/cognitiveHubStore.ts` — imports `PersistenceScope`; re-exports both types (`export type { PersistenceScope, PendingMessage } from './types'`) for backward compatibility.
- `stores/syncQueueStore.ts` — imports `PendingMessage`.

Outside the `stores/` directory nothing imports this module; the re-export from `cognitiveHubStore.ts` is the public path.

## Data Flow / Notes

- `PersistenceScope` drives the hub's scoped storage routing (`local` = localStorage, `session` = sessionStorage, `none` = in memory only).
- `PendingMessage` is the sync-queue entry; its `id` equals the message's id.

## Related

- [[atlas/ui/stores/cognitiveHubStore]] — re-exports these types
- [[atlas/ui/stores/syncQueueStore]] — the main importer
