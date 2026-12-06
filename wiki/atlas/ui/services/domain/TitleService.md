---
title: TitleService
type: atlas-service
path: frontend/src/services/domain/TitleService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# TitleService

**Path**: `frontend/src/services/domain/TitleService.ts`
**Type**: service — `class TitleService` (a job queue per session) behind the singleton `titleService`

## Purpose

Names a session once it has an answer. The work is queued and deferred so the title never blocks the stream that
produced the text, and one job per session is kept — a second request for a session already queued or running is
dropped.

## Exported API

| Method | What it does |
|---|---|
| `generateTitleInBackground(sessionId, assistantMessage, model = null, userEnabled = true)` | queues, then runs after a 100 ms defer. Fire-and-forget (`void`) |
| `cancelJob(sessionId)` | drops the session from either set |
| `getPendingCount()` / `getProcessingCount()` | queue diagnostics |
| `clearAllJobs()` | empties both sets |

`POST /api/v1/chat/generate-title` with `{ assistant_message, model?, user_enabled }` → `{ title }`.

## Data Flow / Notes

- **One job per session.** `generateTitleInBackground` returns early if the session is already pending or
  processing; the sets are keyed by session id, so a burst of calls yields one request.
- **The 100 ms defer is deliberate** — it lets React settle after the stream completes, so the job reads a store
  that has already been updated.
- **THE BACKEND-TITLE GUARD.** Before calling the LLM, `processJob` looks up the session and skips the job when its
  title is not a placeholder. The backend's own finalization may already have titled it, and a real title means
  this job is a redundant second LLM call and a second rename. The placeholder class has one definition
  (`utils/sessionTitles`) covering "New Session…", "Untitled" and "Exa Chat".
- **There is no retry.** The class header claims "Automatic retry on failure"; the code does the opposite and says
  so in a comment — one failure is enough. A failed job logs, toasts a warning, and is dropped.
- **Three toasts**: "Generating Title" when a job starts, `Session titled "…"` on success, "Title Generation
  Failed" on failure. The first is not reached when the guard skips a job — the guard returns before it.
- **Store first, backend second.** On success the title is written to `cognitiveHubStore` with
  `renameSessionById` for immediate UI feedback, then persisted with `sessionSyncService.updateSessionTitle`. A
  persistence failure is logged and swallowed: the store keeps the new title, and "backend sync can retry later"
  — nothing actually retries.
- **The response envelope is checked** (`response.error` throws), and an empty title is an error too.
- **The queue drains by recursion**: the `finally` block starts the next pending job directly.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the generate-title POST |
| `sessionSyncService` | `@/services/sessionSyncService` | the title write to the backend |
| `useCognitiveHubStore` | `@/stores/cognitiveHubStore` | read the session for the guard; `renameSessionById` for the update |
| `useNotificationStore` | `@/stores/notificationStore` | the three toasts |
| `currentSessionService` | `@/services/domain/CurrentSessionService` | read-back for the debug verification line |
| `isPlaceholderTitle` | `@/utils/sessionTitles` | the guard's placeholder class |

## Consumers

Two: `hooks/useAgentInteraction.ts` (after a completed agent-chat turn) and `pages/ExaChat.tsx` (after an Exa turn).

## Usage Example

```ts
titleService.generateTitleInBackground(sessionId, assistantText, model)   // returns immediately
```

## Related

- [[atlas/ui/services/domain/TitleGenerationService|TitleGenerationService]] — the obsolete client-side generator
  this service replaced
- [[atlas/ui/services/domain/CurrentSessionService|CurrentSessionService]] — read for the verification line
- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — where the rename is persisted

## Deprecation / Obsolete Notes

Active — two consumers. Its class header still advertises retries the code removed; trust the body, not the header.
