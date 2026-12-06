---
title: IdService
type: atlas-service
path: frontend/src/services/domain/IdService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# IdService

**Path**: `frontend/src/services/domain/IdService.ts`
**Type**: utility — `class IdService`, every member static; never instantiated

## Purpose

The one place the frontend converts between the backend's **integer** ids and its own **string** ids, and the one
place that knows what a temporary id looks like. A session that exists only in the browser carries
`session-<timestamp>-<random>` until the backend answers with a real id; everything that writes to the API must
refuse that shape rather than send it.

## Exported API

```typescript
class IdService {
  static toFrontend(backendId: number | string | null | undefined): string   // '' for null / undefined
  static toBackend(frontendId: string): number                               // THROWS on a temp id or a non-number
  static tryToBackend(frontendId: string): number | null                     // the non-throwing form
  static generateTempId(): string                                            // 'session-<ts>-<6 chars>'
  static isTempId(id: string | number | null | undefined): boolean
  static equals(a, b): boolean                                               // String(a) === String(b)
}
```

## Data Flow / Notes

- **`toBackend` throws, deliberately**: `Cannot convert temporary ID to backend format` for `session-…`, and
  `Invalid ID format, cannot convert to number` for anything `parseInt` cannot read. Callers that expect a temp id
  use `tryToBackend` (null) or check `isTempId` first.
- **`isTempId` keys on the literal prefix `session-`**, so it is true for a *string* that merely starts that way —
  and false for `null` / `undefined`, which are not temp ids, they are nothing.
- **`equals` is a string comparison after both sides are stringified**, so `123` equals `'123'`; two `null`s are
  equal, and a `null` never equals a value.
- **`toFrontend` returns `''` for `null`/`undefined`** — an empty id, never the string `'null'`. A consumer that
  treats `''` as a real id gets a request to `/api/v1/sessions/`.
- **Temp ids are unique by construction**: `Date.now()` plus six random base-36 characters.

## Dependencies

None — a pure utility with no imports.

## Consumers

Nine modules: `services/sessionSyncService.ts`, `services/domain/SessionService.ts`,
`components/features/agentInteraction/SessionManager.tsx`, `providers/CognitiveHubProvider.tsx`, and the hooks
`useAgentSync`, `useAgentInteraction`, `useSessionManagement`, `useAgentSelection` (plus a test file).

## Usage Example

```ts
const tempId = IdService.generateTempId()      // 'session-1710614400000-k3f9a2'
IdService.isTempId(tempId)                     // true
IdService.toBackend('123')                     // 123
IdService.tryToBackend(tempId)                 // null
IdService.equals(123, '123')                   // true
```

## Related

- [[atlas/ui/services/sessionSyncService|Session Sync Service]] — converts on both sides of every session call
- [[atlas/ui/services/domain/SessionsService|SessionsService]] — skips backend sync for temp ids via `isTempId`

## Deprecation / Obsolete Notes

Active — nine consumers, and the only definition of the id contract.
