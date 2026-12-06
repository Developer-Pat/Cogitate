---
title: modeService (system)
type: atlas-service
path: frontend/src/services/domains/system/modeService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# modeService (system)

**Path**: `frontend/src/services/domains/system/modeService.ts`
**Type**: service — `class ModeService implements IModeService`, exported as the singleton `modeService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

The mode switch's client half: which build the frontend is serving (`development` or `production`), and the
request to change it. Same contract as [[atlas/ui/services/domains/system/lifecycleService|lifecycleService]] —
the app **requests**, the launcher **acts** — with one deliberate difference:

**The connection does not drop.** A mode switch cycles only the frontend; the backend answers normally. A client
that carried the shutdown's "dropped means success" rule over here would report success for a switch that never
happened, so this service does NOT catch: a failed switch is a rejection the caller sees.

The mode itself is persisted by the launcher (`.pids/frontend.mode`). This service reads it and never writes it —
one writer, so the record cannot disagree with what is actually serving.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `get()` | `GET /api/v1/system/mode` | `ModeState` — `{ mode, available }` |
| `switchTo(mode)` | `POST /api/v1/system/mode` `{ mode, confirm: true }` | `ModeSwitchResult` |

```typescript
type FrontendMode = 'development' | 'production'

interface ModeState {
  mode: FrontendMode | null   // null when the launcher never recorded one — claims nothing
  available: FrontendMode[]
}

interface ModeSwitchResult {
  accepted: boolean
  mode: FrontendMode
  expect_connection_drop: boolean   // always false here
  note: string
}
```

## Data Flow / Notes

- **`switchTo()` returns when the launcher has been ASKED, not when the switch is done.** Switching to production
  rebuilds first, which takes over a minute, so the server detaches the work. A caller that awaits this and then
  claims the new build is serving is wrong about the timing; the state read is `get()` later.
- `mode: null` in `ModeState` is a real state — the launcher never recorded one — and must not be rendered as a
  mode.
- The switch is frontend-only: the backend is never cycled, and a failed switch aborts before anything stops.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | both requests |
| `ApiResponse` | `@/types` | return envelope |

## Usage Example

```tsx
import modeService, { type FrontendMode } from '@/services/domains/system/modeService'
await modeService.switchTo('production')
```

## Related

- `frontend/src/components/BuildModeSwitch.tsx` — the only consumer, and a default import rather than a named one
- [[atlas/ui/services/domains/system/lifecycleService|lifecycleService]] — the same contract, where a dropped connection IS success
- [[atlas/ui/services/domains/system/healthService|healthService (system)]] — the rest of `/api/v1/system`

## Deprecation / Obsolete Notes

Active — one consumer, no deprecation markers.
