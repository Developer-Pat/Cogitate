---
title: notificationConfigService
type: atlas-service
path: frontend/src/services/domain/notificationConfigService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# notificationConfigService

**Path**: `frontend/src/services/domain/notificationConfigService.ts`
**Type**: service (class + singleton)

## Purpose

The notification preferences behind the notifier: whether notifications are suppressed, the audio
ping's switch, which sound each class plays, the volume and level, the scheduled mute's end, and the
test-notification edge that publishes through the real bus.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getConfig()` | `GET /api/v1/notifications/config` | `NotificationConfig` |
| `updateConfig(partial)` | `PUT /api/v1/notifications/config` | `NotificationConfig` |
| `sendTest(payload)` | `POST /api/v1/notifications/test` | `void` |

```typescript
interface NotificationConfig {
  suppressed: boolean
  audio_enabled: boolean
  sound_id: string                 // the fallback sound
  mute_until: number | null        // epoch seconds; null = no end
  volume: number                   // 0..1, the HTMLAudio volume
  sound_success: string            // the per-class sounds
  sound_warning: string
  sound_error: string
  sound_level: 'info' | 'success' | 'warning' | 'error'   // minimum class that pings
}
```

`updateConfig` accepts any subset of those fields (`Partial<Pick<…>>`).

## Data Flow / Notes

- **`sendTest` is the only method that checks the envelope**: it throws `resp.error.message`. The two
  config methods return `resp.data as NotificationConfig`, so a failed read or write resolves
  `undefined` under a non-optional type — the caller's property access throws inside its own `catch`.
- `sendTest` publishes through the real bus server-side: the SSE fan-out delivers it to every open
  tab, the bridge toasts it and the notification centre records it. It does not touch the config.
- The backend stores this on user settings; `mute_until` and `volume` ride the same record.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | the three requests |

## Consumers

- `stores/notificationConfigStore.ts` — `getConfig` and `updateConfig`; the store is what components
  read.
- `pages/Messages.tsx` — `sendTest` (the test button, and a per-row test send).

## Usage Example

```tsx
const cfg = await notificationConfigService.getConfig()
await notificationConfigService.updateConfig({ audio_enabled: false })
await notificationConfigService.sendTest({ title: 'Test', message: 'Hello', type: 'info' })
```

## Related

- [[atlas/ui/services/domain/soundsService|soundsService]] — the wav assets `sound_id` and the
  per-class fields name
- [[atlas/ui/services/domain/ttsConfigService|ttsConfigService]] — the spoken mode for sticky alerts

## Deprecation / Obsolete Notes

Active — one store and one page, no deprecation markers.
