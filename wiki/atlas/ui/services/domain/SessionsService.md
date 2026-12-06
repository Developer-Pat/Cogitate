---
title: SessionsService
type: atlas-service
path: frontend/src/services/domain/SessionsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# SessionsService

**Path**: `frontend/src/services/domain/SessionsService.ts`
**Type**: service — `class SessionsService` behind the singleton `sessionsService`; it holds **no session state**

## Purpose

The Sessions page's facade over the session list. Every read comes from `cognitiveHubStore` and every write goes
into it; the class keeps only a subscriber set, an `isLoading` flag, a `lastSyncTime` and a sync interval that is
never armed. `loadFromBackend()` is the one method that talks to the API, and its merge rules are the interesting
part of the file.

## Exported API

```typescript
class SessionsService {
  // synchronous reads — straight from cognitiveHubStore
  getSessions(): ConversationSession[]
  getSession(sessionId): ConversationSession | null
  getCurrentSession(): ConversationSession | null     // activeSession, else the one with isActive

  subscribe(callback: (sessions) => void): () => void  // fires immediately, then on store changes
  async loadFromBackend(includeMessages = false): Promise<void>

  addSession(session): void          // upsert
  updateSession(sessionId, updates): void
  removeSession(sessionId): void
  setActiveSession(sessionId): void
  clearAll(): void

  stopBackgroundSync(): void         // the interval is never started
  destroy(): void
  getStatus(): { … }
}
```

## Data Flow / Notes

- **No polling.** The constructor calls `startBackgroundSync()`, whose body is entirely commented out — the 30 s
  interval was disabled because it kept resurrecting old test sessions. Refresh is manual or operation-driven.
- **`subscribe()` listens to the WHOLE store**, not to the sessions slice: any mutation of `cognitiveHubStore`
  invokes the callback with `state.sessions`. A subscriber that assumes "fired ⇒ sessions changed" over-fires.
- **`isLoading` makes a concurrent load a no-op, not a queue.** A second `loadFromBackend()` while one is in flight
  resolves immediately, so a caller cannot await the load it actually wanted.
- **The field map is explicit, and that is load-bearing.** `loadFromBackend` builds each session by naming its
  fields — which is why `message_count` and the limit-metadata extras are carried through by hand, and why
  anything the map omits is dropped.
- **Cached data wins in two places, deliberately**: a cached session's messages are kept over the backend's (the
  backend returns titles only), and a cached title is kept when it is not `'New Session'` (a local rename the
  backend never received). The message rule is also how `messages.length` went stale after a delete — the cached
  array survived the reload and kept reporting the pre-delete count.
- **Temp sessions survive a reload**, unless their title matches a merged session's title — that match is the
  signature of a temp session the backend has already committed, and keeping it produced the phantom twin the user
  reported. The final list is deduped on `String(id)` so a string/integer id pair collapses to one row.
- **A failure logs and rethrows** (the caller sees it); `isLoading` is cleared in `finally`.
- **`updateSession` picks its store mutation**: a title-only update goes through `renameSessionById`, anything else
  through `upsertSession`; a missing session is a logged warning, not an error.
- **`setActiveSession` rewrites `isActive` on every session** and sets both the list and `activeSession`.
- **Tracing is commented out throughout** — the file's remaining `traceService.trace` calls are all commented.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useCognitiveHubStore` | `@/stores/cognitiveHubStore` | every read and write; the store subscription behind `subscribe` |
| `sessionSyncService` | `@/services/sessionSyncService` | `getSessions()` / `reloadSessionsWithMessages()` |
| `frontendLoggingService` | `@/services/frontendLoggingService` | failures and the missing-session warning |
| `carriedLimitExtras` | `@/services/sessionSyncService` | re-attaches the limit note/flags the field map would drop |

## Consumers

Four: `pages/Sessions.tsx` (the list page), `components/sessions/SessionFilters.tsx`,
`hooks/useSessionSync.ts` and `hooks/useAgentInteraction.ts`; plus a test.

## Usage Example

```ts
sessionsService.subscribe((sessions) => setRows(sessions))
await sessionsService.loadFromBackend()      // titles only
await sessionsService.loadFromBackend(true)  // with full message history
```

## Related

- [[atlas/ui/services/domain/SessionService|SessionService]] — the Exa surface's client; different job, same
  backend
- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — the transport beneath
- [[atlas/ui/pages/Sessions|Sessions]] — the page

## Deprecation / Obsolete Notes

Active — four consumers, and the only writer of the session list into the store. Its background sync is dead code
kept as a comment.
