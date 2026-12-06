---
title: SessionService
type: atlas-service
path: frontend/src/services/domain/SessionService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# SessionService (domain)

**Path**: `frontend/src/services/domain/SessionService.ts`
**Type**: service — `class SessionService`, instantiated per use; no singleton exported

## Purpose

The Exa surfaces' session client: load (all, or one source's), load one with messages, create, delete, rename —
each delegating to `[[atlas/ui/services/sessionSyncService|sessionSyncService]]` and converting the backend shape
into the app's `ConversationSession` — plus a set of pure, non-mutating helpers for merging and editing sessions in
memory.

Its class docstring says it "works with cognitiveHubStore"; it does not. There is no store import: every method
either returns a value or returns a **new** object for the caller to merge.

## Exported API

```typescript
class SessionService {
  // async — all delegate to sessionSyncService and rethrow a wrapped Error
  loadSessions(source?: string): Promise<ConversationSession[]>   // omit = every source
  loadSession(sessionId: string): Promise<ConversationSession>    // with messages
  createSession(title: string, agentId: string, model: string): Promise<ConversationSession>
  deleteSession(sessionId: string): Promise<boolean>              // a temp id returns true, no request
  updateSessionTitle(sessionId: string, newTitle: string): Promise<ConversationSession>
  reloadSessionsWithMessages(): Promise<ConversationSession[]>

  // synchronous and pure — never mutate the argument
  createTempSession(title: string, agentId: string, _model: string): ConversationSession
  isTempSession(sessionId: string): boolean
  mergeSessionMessages(target, source): ConversationSession
  clearMessages(session): ConversationSession
  addMessage(session, message): ConversationSession
  updateMessage(session, messageId, content, metadata?): ConversationSession | null
  removeMessage(session, messageId): ConversationSession | null
  findById(sessions, sessionId): ConversationSession | undefined
  getActiveSession(sessions): ConversationSession | undefined
}
```

## Data Flow / Notes

- **`loadSessions(source?)` passes the source straight through** to `sessionSyncService.getSessions(source)`; the Exa
  page passes `SessionSource.EXA` so the backend filters, and an omitted source returns every session.
- **`createSession` mints a temp id first and then ignores it** — it calls
  `sessionSyncService.createSession(tempSessionId, title, agentId, model)`, whose first parameter (`_sessionId`) is
  unused; the real id comes back from the backend and is converted.
- **Temp sessions never reach the API on delete**: `IdService.isTempId(sessionId)` returns `true` without a request.
- **`updateSessionTitle` returns a partial object** — `{ id, title, updatedAt }` cast as a `ConversationSession`. A
  caller that stores it wholesale loses every other field; it is meant to be merged.
- **`convertBackendSession` (private) accepts both backend shapes**: `BackendSession` (with `is_active`, message
  metadata flat on the message) and `SessionSyncResponse` (with `memory`, metadata nested). Both normalize to
  `ConversationSession` with `metadata: { tokenCount, totalTimeMs, tokensPerSecond, model, provider }`.
- **`mergeSessionMessages` keeps the target's messages when it has any**, otherwise the source's — the temp-session
  replacement case.
- **Every failure is re-thrown as a `new Error` with the original message appended**, so the stack of the cause is
  lost: `Failed to load session: <message>`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `sessionSyncService` | `@/services/sessionSyncService` | every HTTP call, and the backend→frontend conversion it feeds |
| `IdService` | `@/services/domain/IdService` | temp-id generation and detection |
| `frontendLoggingService` | `@/services/frontendLoggingService` | a debug/info/error line per operation |
| `ConversationSession`, `ConversationMessage` | `@/types/agentInteraction` | the frontend shapes |

## Consumers

Two, both production: `pages/ExaChat.tsx` (the primary — it memoizes one instance and drives the whole Exa session
list, opens, creates, deletes and renames through it) and `components/agentPanel/AgentPanel.tsx` (two
`new SessionService()` sites). Plus the unit test.

It is **not** the general session client — `pages/Sessions.tsx` uses
`[[atlas/ui/services/domain/SessionsService|SessionsService]]` (state) and the chat path uses
`sessionSyncService` directly.

## Usage Example

```ts
const service = new SessionService()
const exaSessions = await service.loadSessions(SessionSource.EXA)
const full = await service.loadSession(exaSessions[0].id)
await service.deleteSession(full.id)
```

## Related

- [[atlas/ui/services/domain/SessionsService|SessionsService]] — the state-writing sibling behind the Sessions page
- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — the API layer this class delegates to
- [[atlas/ui/services/domain/CurrentSessionService|CurrentSessionService]] — the context holder, not used here
- [[atlas/ui/services/domain/IdService|IdService]] — temp ids

## Deprecation / Obsolete Notes

Active — two production consumers, and the Exa surfaces' only session path. Earlier revisions of this page called
it dormant on the strength of the test being its only importer; the grep that says so stops at the file's own
neighbours and misses the two `new SessionService()` sites.
