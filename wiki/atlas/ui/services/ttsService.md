---
title: ttsService
type: atlas-service
path: frontend/src/services/ttsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# ttsService

**Path**: `frontend/src/services/ttsService.ts`
**Type**: service — module-level singleton object with private playback state and a subscriber set

## Purpose

Reads text aloud through whichever TTS provider the backend has configured (piper offline, edge online). One
transport (fetch the wav, play it through a single `HTMLAudioElement`), one voice at a time, and the service — not
the components — owns whether it is idle, playing or paused.

## Exported API

```typescript
type TtsPlaybackState = 'idle' | 'playing' | 'paused'

interface SpeakOptions {
  rate?: number
  onEnd?: () => void
  key?: string        // the bubble this speech belongs to
}

ttsService.speak(text: string, opts?: SpeakOptions): void   // fire-and-forget
ttsService.pause(): void
ttsService.resume(): void
ttsService.cancel(): void          // the full stop
ttsService.synthesize(text: string): Promise<Blob>   // fetch the wav, do not play
ttsService.isSpeaking(): boolean
ttsService.state: TtsPlaybackState            // getter
ttsService.activeKey: string | null           // getter — the bubble currently speaking
ttsService.subscribe(fn): () => void          // playback-state changes; returns the unsubscribe
```

## Data Flow / Notes

- **One voice at a time.** `speak()` cancels whatever is playing or fetching before it starts, so a second
  utterance replaces the first — there is no queue.
- **The GET carries the text in the query string** (`/api/v1/tts/speak?text=…`), normalized first by
  `normalizeForSpeech`. A long passage therefore travels as URL, and is bounded by URL length rather than a body
  limit.
- **Pause keeps the audio element alive**, so `resume()` continues from the same spot with no re-fetch. `cancel()`
  is the full stop: it aborts a still-synthesizing request (a stop during the provider's fetch used to be a no-op
  and the voice played anyway when the fetch resolved), silences the element, clears the key and goes `idle`.
- **`activeKey` is the speaking-bubble id**; components render the transport controls on that message. `null`
  means unattached speech (the sticky alerts) or nothing.
- **Failure policy — no silent failures, with one exception.** An API failure raises a visible notice through
  `useNotificationStore.addError` ("Voice unavailable"), throttled to one per 10 s, and prefers the server's own
  `detail` when it sent one (a 409 means speech is switched off, so "check the backend" would send the user
  hunting in the wrong place). An **autoplay-policy** rejection by `audio.play()` stays silent — that is the
  browser's policy, not a failure. A stop-cancel is not a failure: an `AbortError` returns without a notice.
- **`state` only changes through `setState()`**, which notifies subscribers and returns early on no change, so a
  subscriber never sees a duplicate.
- **`synthesize()` is the test facility's ear-feed** — the same endpoint as `speak()` without playback, `no-store`,
  for the TTS→STT round trip.
- This module imports `useNotificationStore` **directly** — the one service here that does. The apiClient's cycle
  doctrine routes its toasts through `notifyBus` instead; this file sits outside those stacks, so the direct store
  import closes nothing.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `API_BASE_URL` | `@/services/apiClient` | the speak/synthesize URL |
| `normalizeForSpeech` | `@/utils/text/speechNormalization` | text clean-up before synthesis |
| `useNotificationStore` | `@/stores/notificationStore` | the throttled "Voice unavailable" notice |
| `HTMLAudioElement` | browser API | playback |

## Consumers

Five: `components/features/agentInteraction/ResponseStream.tsx` and `MessageBubble.tsx` (the per-bubble controls
and auto-read), `components/NotificationContainer.tsx`, `pages/SpeechPage.tsx`, and `pages/ExaChat.tsx`.

## Usage Example

```tsx
useEffect(() => ttsService.subscribe(setPlayback), [])
ttsService.speak(message.content, { key: message.id })
```

## Related

- [[atlas/ui/services/sttService|sttService]] — the reverse direction; `transcribeAudio()` consumes what
  `synthesize()` produces
- [[dev-notes/assets/tts-stt]] — the current-state dev reference for the speech layer
- [[atlas/ui/pages/Speech|Speech]] — the round-trip test facility

## Deprecation / Obsolete Notes

Active — five consumers. The old browser-`speechSynthesis` path is gone; this service is the only transport.
