---
title: sessionService (llm)
type: atlas-service
path: frontend/src/services/domains/llm/sessionService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# sessionService (llm)

**Path**: `frontend/src/services/domains/llm/sessionService.ts`
**Type**: service — `class SessionService implements ISessionService`, exported as the singleton `sessionService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

A thin, fully typed CRUD client over `/api/v1/sessions`. It is the barrel-wired session facade; the app's live
session handling goes through the richer modules listed below instead.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getSessions()` | `GET /api/v1/sessions` | `unknown[]` |
| `getSessionById(id)` | `GET /api/v1/sessions/{id}` | `unknown` |
| `createSession(config)` | `POST /api/v1/sessions` | `unknown` |
| `updateSession(id, config)` | `PUT /api/v1/sessions/{id}` | `unknown` |
| `deleteSession(id)` | `DELETE /api/v1/sessions/{id}` | `{ message }` |
| `getSessionStatus(id)` | `GET /api/v1/sessions/{id}/status` | `unknown` |
| `getActiveSessions()` | `GET /api/v1/sessions/active` | `unknown[]` |
| `endSession(id)` | `POST /api/v1/sessions/{id}/end` | `{ message }` |

The payloads are typed `unknown`: the service types the envelope and names the endpoints, nothing more. No
transformation happens here.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `ApiResponse` | `@/types` | return envelope |

## Usage Example

```tsx
import { ServiceFactory } from '../services'
const svc = ServiceFactory.getSessionService()
```

## Data Flow / Notes — the session-service family

Five modules carry "session" in the name. Only **this one** and **`sessionSyncService`** talk to
`/api/v1/sessions` directly; the other three are state and context layers.

| Module | Role |
|---|---|
| `domains/llm/sessionService.ts` | this page — typed CRUD facade, barrel-wired, no direct consumer |
| `services/sessionSyncService.ts` | the pure API client for sessions **and messages**, with backend↔frontend format conversion |
| `domain/SessionService.ts` | conversation sessions: CRUD plus backend sync, writing into `cognitiveHubStore`; built on `sessionSyncService` |
| `domain/SessionsService.ts` | writes directly to the Zustand store (no cache of its own), titles-only background sync, kept for existing consumers |
| `domain/CurrentSessionService.ts` | session/agent context provider — no HTTP at all; decouples services from React/Zustand |

So this module is the smallest of the API-touching pair, not "of four": a consumer census that counts the three
state layers as peers of this one is comparing different kinds of module.

## Related

- `frontend/src/services/index.ts` — barrel export + `ServiceFactory.getSessionService()`
- [[atlas/ui/services/domain/SessionService|SessionService (domain)]] and
  [[atlas/ui/services/domain/SessionsService|SessionsService]] — the live session paths
- [[atlas/ui/services/sessionSyncService|sessionSyncService]] — the API client underneath them
- [[atlas/ui/services/domains/llm/agentService|agentService (llm)]] — the sibling facade pattern

## Deprecation / Obsolete Notes

Active but unreferenced: exported from the barrel and reachable through `ServiceFactory`, with **no direct
importer anywhere in `frontend/src`**. A consolidation candidate, not deprecated — nothing marks it as retired.
