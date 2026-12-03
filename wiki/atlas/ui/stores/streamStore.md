---
title: streamStore
type: atlas-store
path: frontend/src/stores/streamStore.ts
confidence: high
verified: 2026-12-03
updated: 2026-12-03
tags: [type/store, domain/atlas-ui]
---
# streamStore

**Path**: `frontend/src/stores/streamStore.ts`
**Type**: store slice (Zustand `StateCreator`)

## Purpose

The streaming-flags slice of the Cognitive Hub store: whether a response is streaming and which session it belongs to. `createStreamSlice` is spread into `useCognitiveHubStore` beside the agent and sync-queue slices; there is no standalone hook.

**Nothing consumes this slice today.** `useChatStreaming` keeps its own `useState` flag, the debug viewers (`LogViewer`, `CognitiveTraceViewer`) keep their own, and `StreamingService` tracks a private `isStreaming` field. No module outside `streamStore.ts` calls `setIsStreaming` or reads `isStreaming`/`streamingFor` from the hub store — the slice is composed but inert.

## State Shape

```typescript
export interface StreamSlice {
  /** Whether currently streaming a response */
  isStreaming: boolean

  /** Session ID currently being streamed to */
  streamingFor: string | null

  /** Update streaming status */
  setIsStreaming: (streaming: boolean, sessionId?: string) => void
}
```

Initial values: `isStreaming: false`, `streamingFor: null`.

## Actions

| Action | Behavior |
|---|---|
| `setIsStreaming(streaming, sessionId?)` | Sets both fields in one write; an omitted `sessionId` stores `null` in `streamingFor`. |

## Selectors / Exports

- `createStreamSlice` — `StateCreator<CombinedState, [], [], StreamSlice>`, where `CombinedState = AgentSlice & StreamSlice & SyncQueueSlice` (internal type).
- `StreamSlice` — the interface, imported by `agentStore.ts`, `syncQueueStore.ts` and `cognitiveHubStore.ts` for combined-state typing.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`StateCreator`) | lib | Slice factory typing |
| `./agentStore`, `./syncQueueStore` | types only | `AgentSlice` / `SyncQueueSlice` compose `CombinedState` |

No runtime imports: the slice is state plus one setter.

## Usage Example

```tsx
// Read through the combined store, not a stream-specific hook
const isStreaming = useCognitiveHubStore((s) => s.isStreaming)
```

## Data Flow / Notes

- Composed in `cognitiveHubStore.ts` inside `devtools(persist(...))`.
- The flags are **not persisted**: `partialize` writes only `agents`, the active ids, `activeSession`, `persistenceScope` and `sessions`, so both fields reset on every load.
- The stale `providerHealthStore.ts` entry in the `cognitiveHubStore.ts` header comment names a slice that is not composed; the store composes three slices.

## Related

- [[atlas/ui/stores/cognitiveHubStore]] — the composing store
- [[atlas/ui/stores/syncQueueStore]] — the sibling slice that *is* consumed
- `hooks/useChatStreaming.ts` — keeps its own stream flag (not this slice)
