---
title: ttsConfigService
type: atlas-service
path: frontend/src/services/domain/ttsConfigService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# ttsConfigService

**Path**: `frontend/src/services/domain/ttsConfigService.ts`
**Type**: service (class + singleton)

## Purpose

The speech preferences and the speaking engine's voice list: voice, rate, the on/off switch and the
sticky-alert mode, plus `getVoices()` — the dynamic options a voice picker renders and the voice a
fresh choice on the current engine should be.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getConfig()` | `GET /api/v1/tts/config` | `TtsConfig` |
| `updateConfig(partial)` | `PUT /api/v1/tts/config` | `TtsConfig` |
| `getVoices()` | `GET /api/v1/tts/voices` | `TtsVoiceOptions` |

```typescript
interface TtsConfig {
  provider: string          // read-only: the tts capability decides the engine
  voice: string; rate: number; enabled: boolean
  sticky_mode: 'siren' | 'spoken'   // the sticky alert: a wav loop, or the content read once
  source?: string           // legacy: returned by the backend, neither sent nor read
}
interface TtsVoiceOptions {
  provider: string
  voices: { name: string; lang: string; default: boolean }[]
  default: string | null    // the voice a fresh choice should be — repairs a left-over voice
}
```

`updateConfig` accepts only the preference fields (`voice`, `rate`, `enabled`, `sticky_mode`); the
backend refuses `provider` — which engine speaks is the `tts` capability's answer, changed on
`/providers/capabilities`.

## Data Flow / Notes

- **`getVoices()` is where a stale voice is repaired.** The response carries `default`: the configured
  voice when the current engine offers it, else the engine's first. The engine is changed on a surface
  that knows nothing about voices, so the repair happens wherever this list is read.
- **No method checks the envelope.** `getConfig`/`updateConfig` return `resp.data as TtsConfig`, so a
  failed read resolves `undefined` under a non-optional type; `getVoices` defaults each field instead
  (`?? ''`, `?? []`, `?? null`), which turns a failure into an empty voice list rather than a throw.
- `source` is a legacy axis kept in the type only: the browser voice path is gone and the frontend
  neither sends nor reads the field.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | the three requests |

## Consumers

- `pages/SpeechPage.tsx` — `getConfig`, `getVoices` (on mount and after an engine change), and
  `updateConfig` three times (the voice repair, the settings form, the voice picker).
- `components/NotificationContainer.tsx` — `getConfig` for `sticky_mode` and `enabled`.
- `pages/ExaChat.tsx` — `getConfig` on mount and on every show, to decide whether a reply is spoken.

Both non-page consumers treat a failed read as "leave the defaults" (`setStickyMode(cfg.sticky_mode ?? 'siren')`
inside a `.catch(() => {})`), so an `undefined` config surfaces as an exception swallowed by the catch.

## Usage Example

```tsx
const cfg = await ttsConfigService.getConfig()
const { default: repaired } = await ttsConfigService.getVoices()
if (repaired && repaired !== cfg.voice) await ttsConfigService.updateConfig({ voice: repaired })
```

## Related

- [[atlas/ui/services/ttsService|ttsService]] — the speaking itself
- [[atlas/ui/services/domain/notificationConfigService|notificationConfigService]] — the sticky
  alert's sound alternative

## Deprecation / Obsolete Notes

Active — three consumers, no deprecation markers. `provider` is read-only by contract and `source` is
a legacy field the frontend ignores.
