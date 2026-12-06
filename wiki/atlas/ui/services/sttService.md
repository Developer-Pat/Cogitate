---
title: sttService
type: atlas-service
path: frontend/src/services/sttService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# sttService

**Path**: `frontend/src/services/sttService.ts`
**Type**: service — three exported functions and two types; no object, no state

## Purpose

The frontend's only speech-to-text wrapper: the config round-trip and the transcribe call. Which engine
transcribes is **not** a setting here — it is the `stt` capability's answer, changed on the capabilities page, and
`PUT /stt/config` refuses a `provider` field.

## Exported API

```typescript
interface SttConfig { provider: string; enabled: boolean }
interface SttResult { provider: string; text: string; language: string; duration: number }

getSttConfig(): Promise<SttConfig>
updateSttConfig(updates: Partial<Pick<SttConfig, 'enabled'>>): Promise<SttConfig>
transcribeAudio(file: File): Promise<SttResult>
```

## Data Flow / Notes

- **`provider` is read-only here.** It is returned on the config so the view can name the engine, but the update
  type admits only `enabled`.
- **`transcribeAudio` must go through `apiClient.upload()`.** `post()` JSON-stringifies its body, which turns a
  `FormData` into `{}` and delivers the backend an empty request — the upload path is the multipart one.
- **It has a 60 s timeout**, not the client's 10 s default: a whisper pass on a short clip can take 6 s or more
  when the model is cold, and the default aborted the transcribe mid-flight.
- **`transcribeAudio` surfaces failure by throwing.** `apiClient` returns `{ error }` rather than rejecting, so the
  function checks that envelope and throws `STT transcribe failed: <code> — <message>`, and throws again when the
  backend answers with no result. Without that check a failure arrived as `undefined` and the caller crashed with
  "result is undefined", discarding the real error.
- **The config pair does NOT do this**: both return `res.data as SttConfig`, so a failed read resolves `undefined`
  wearing the config type. The transcribe path is the careful one; the config path is not.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | `get` (config), `put` (preferences), `upload` (the multipart transcribe) |

## Consumers

`pages/SpeechPage.tsx` — the only consumer.

## Usage Example

```tsx
await updateSttConfig({ enabled: true })
const result = await transcribeAudio(file)   // throws on failure
```

## Related

- [[atlas/ui/services/ttsService|ttsService]] — the other half of the round trip; `synthesize()` feeds this
- [[atlas/ui/pages/Speech|Speech]] — where both are exercised
- [[dev-notes/assets/tts-stt]] — the current-state dev reference for the speech layer

## Deprecation / Obsolete Notes

Active — one consumer. The `provider` write path is retired by design, not deprecated code.
