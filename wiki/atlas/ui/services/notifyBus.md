---
title: notifyBus
type: atlas-service
path: frontend/src/services/notifyBus.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# notifyBus

**Path**: `frontend/src/services/notifyBus.ts`
**Type**: service — a leaf module exporting one object with a handler set behind it; imports nothing

## Purpose

The edge that lets the bottom-most module of the app raise a toast and write a log line without importing either
stack. `apiClient` sits under both the logging stack (frontendLoggingService → logsService → apiClient) and the
notification stack (notificationStore → notificationConfigStore → notificationConfigService → apiClient); a
static import of either would close a cycle, and a dynamic import raced the test module registry. So the client
imports **this** leaf statically, and the real handlers register once at boot.

**Until the handlers register — and in tests that never register — every call is a silent no-op.** A failure is
never amplified by an unregistered bus.

## Exported API

```typescript
export interface NotifyHandlers {
  error:   (title: string, message: string, duration: number) => void
  success: (title: string, message: string, duration: number) => void
  log:     (source: string, message: string, error: Error) => void
}

export const notifyBus = {
  register(next: NotifyHandlers): void
  error(title: string, message: string, duration: number): void
  success(title: string, message: string, duration: number): void
  log(source: string, message: string, error: Error): void
}
```

## Data Flow / Notes

- **One registration, at boot.** `main.tsx` calls `notifyBus.register({...})` after the module graph is loaded:
  `error` / `success` go to `useNotificationStore`, `log` goes to `frontendLoggingService.error`.
- **The handler set is replaced, never merged.** A second `register()` call drops the first set entirely.
- **No imports at all** — that is the property the whole arrangement depends on; adding one would restore the
  cycle this module exists to break.
- `duration` is milliseconds on screen; the apiClient passes 10000 for a down toast and 5000 for a recovery.

## Consumers

Three runtime importers: `main.tsx` (the registration), `services/apiClient.ts` (the outage toasts and the
failure log) and `components/features/agentInteraction/useCommandBox.ts`.

## Related

- [[atlas/ui/services/apiClient|apiClient]] — the main caller: `notifyBus.error` / `.success` / `.log`
- `frontend/src/main.tsx` — the single registration site
- `frontend/src/stores/notificationStore.ts` — the handler behind `error` and `success`

## Deprecation / Obsolete Notes

Active — a structural piece of the module graph, not a convenience.
