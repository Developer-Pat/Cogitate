---
title: NotificationContainer
type: atlas-component
path: frontend/src/components/NotificationContainer.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# NotificationContainer

**Path**: `frontend/src/components/NotificationContainer.tsx`

## Purpose

The application's toast stack, bottom-right. It reads `notifications` from the Zustand
`notificationStore` and renders the newest **three** as DaisyUI `alert` cards; it returns `null`
when the stack is empty. Above the toasts it owns the audio layer: the per-class sound, the sticky
toast's repeating alert, and the banner that recovers from a blocked autoplay.

No props. Mounted once in `App.tsx`, after `</Layout>` and before `HelpModal` / `AgentPanel`.

## The toast

| Element | Behaviour |
|---|---|
| Icon | Inline SVG per type: success ✓-circle, error ✗-circle, warning triangle, info i-circle; nothing for an unknown type |
| Alert class | `alert-success` / `alert-error` / `alert-warning` / `alert-info`; unknown types fall back to `alert-info` |
| Title | Bold, truncated; a sticky toast adds a `sticky` badge beside it |
| Message | `whitespace-pre-line` — a toast that carries line breaks renders them; empty renders nothing |
| Sticky mute | Shown only on sticky toasts: toggles `toggleToastSound(id)`, which silences the repeating sound without dismissing |
| Copy | Writes `[event: <id>] <title>\n<message>` to the clipboard (the bus event id, when the toast has one) and shows a check mark for 1.2 s |
| Dismiss | `removeNotification(id)`; when the toast carries an `eventId`, it also tombstones `evt:<eventId>` in the message store so an SSE ring replay does not resurrect a sticky |
| Action | An optional right-aligned link (when `href`) or button (when `onClick`), under a top border |

`notifications.slice(-3)` is the stack cap — the trailing three, so a backlog flood cannot cover
the page.

## Sound

The config comes from `notificationConfigStore` (`load()` once on mount); `sticky_mode` and
`enabled` come from `ttsConfigService.getConfig()` once on mount.

- **Gated on** `audio_enabled` plus a `sound_id`.
- **Class level**: `info < success < warning < error` ranked; a toast sounds only when its rank
  reaches `config.sound_level` (the config's default is `warning`, so info stays silent out of the
  box; a missing value falls back to rank 2, also warning).
- **Which wav**: `sound_success` / `sound_warning` / `sound_error`, each falling back to `sound_id`,
  then `gentle-ping.wav`. An empty string is the class's deliberate silence and plays nothing.
- **One play per toast id**, at `config.volume`. Sticky toasts are skipped here because the sticky
  effect owns them.
- **Blocked autoplay** sets `soundBlocked`, which renders a warning button; pressing it plays the
  configured sound as the gesture and clears the flag.

## The sticky repeat

A sticky toast at or above the sound level repeats until the newest toast changes or the stack
empties:

- `sticky_mode === 'spoken'` — `ttsService.speak("<title>. <message>")` once, when TTS is enabled
  and the toast is not muted.
- otherwise (`siren`) — plays the class's sound immediately and every 2 s.
- The per-toast mute silences either path without dismissing the toast.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useNotificationStore` | store | `notifications`, `removeNotification`, `soundMutedIds`, `toggleToastSound` |
| `useNotificationConfigStore` | store | Sound on/off, per-class wavs, `sound_level`, volume |
| `useMessageStore` | store | `tombstoneKey('evt:<id>')` on dismiss |
| `ttsConfigService` | service | `sticky_mode` and `enabled` |
| `ttsService` | service | The spoken sticky alert |
| `soundFileUrl` | service (`soundsService`) | Resolves a wav name to a playable URL |

## Related

- [[atlas/ui/stores/notificationStore|notificationStore]] — the toast list, auto-removal timers and
  the `addSuccess` / `addError` / `addWarning` / `addInfo` helpers.
- `components/__tests__/NotificationContainer.test.tsx` — the unit tests.
