---
title: Notifications Config
type: atlas-page
path: frontend/src/pages/NotificationsConfigPage.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---

# Notifications Config

**Component**: `frontend/src/pages/NotificationsConfigPage.tsx`
**Route**: `/notifications-config` (`frontend/src/config/routes.ts`, title "Notifications", `requiresAuth: false`, icon `bell`, breadcrumb "Notifications"); sidebar **Configuration**
**Last Updated**: 2026-12-01

## Purpose

The notification-sound configuration and the mute. Two tabs:

- **Config** — the temporary mute, the audio-ping toggle, the sound level, the volume, and Save.
- **Events** — the configurable events' table: one row per notification class (with its sound picker) plus one row per distinct message-center record.

The WAV catalog itself lives on [[atlas/ui/pages/Sounds|Sounds]]; the voice (TTS/STT) lives on [[atlas/ui/pages/Speech|Speech]].

## Key Features

- **Temporary Mute** — the warning pill plus a duration select (`30s` / `1h` / `∞`); while muted the header shows a `muted` badge, a live countdown when an end exists, and Restore. The mute hides the toasts; the message center keeps recording.
- **Audio-ping toggle** — "Play a sound with toasts"; off by default.
- **Sound level** — the minimum class that pings: `error` (emergencies only) / `warning` / `success` / `info` (everything).
- **Volume** — 0–100 %, stored 0–1 and applied at play.
- **Save** — writes the general config; disabled until the sound list has loaded.
- **Events tab** — the class rows are **Run complete** (success), **Alert** (warning), **Emergency** (error) and **Info (the chatter)** (info, silent by design). The first three carry the per-class sound picker — this table is the one home of the per-class pickers; an empty value reads "(none — silent)". Below them, the data-driven system rows mirror the message store's distinct `(source, type)` pairs; a new kind of message appears automatically. An install with no messages shows "No system messages yet — the recorded events appear here."
- The page is wrapped in `ErrorBoundary`; the `PageBanner` carries Help (context `notifications`).
- Every save/mute/restore reports through `notificationStore`.

## The config surface

The UserSettings `notifications` blob: `{suppressed, audio_enabled, sound_id, mute_until, volume, sound_success, sound_warning, sound_error, sound_level}`. An empty per-class value means the class is silent; the toast container skips the play. `sound_id` remains in the blob as the fallback but has no control on this page.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| ErrorBoundary | `frontend/src/components/ErrorBoundary.tsx` | Render containment |
| PageBanner | `frontend/src/components/ui/PageBanner.tsx` | Title, tooltip, Help action |
| HelpButton | `frontend/src/components/help/HelpButton.tsx` | Help drawer, context `notifications` |

## Hooks / Stores

| Store | Path | Role |
|---|---|---|
| useNotificationConfigStore | `frontend/src/stores/notificationConfigStore.ts` | Loads and writes the config (`load`, `update`) |
| useMessageStore | `frontend/src/stores/messageStore.ts` | The records that drive the system rows |
| useNotificationStore | `frontend/src/stores/notificationStore.ts` | Success/error toasts |
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Document title "Notifications" |

## Data Flow

- **Load** — `notificationConfigService.getConfig()` → `GET /api/v1/notifications/config`; the sounds come from `soundsService.listSounds(1, 100, 'all')` → `GET /api/v1/sounds`.
- **Save** — `update({audio_enabled, volume, sound_success, sound_warning, sound_error, sound_level})` → `PUT /api/v1/notifications/config`.
- **Mute** — `update({suppressed: true, mute_until})`, where `mute_until` is `now + 30s`, `now + 1h`, or `null` for indefinitely; **Restore** writes `suppressed: false`.
- **Events** — the class rows read the local sound state; the system rows derive from `messageStore.messages` via a `useMemo` over distinct `(source, type)` pairs.

## State

Local: `sounds`, `audioEnabled`, `volume`, `soundLevel`, `soundSuccess`, `soundWarning`, `soundError`, `muteDuration`, `muting`, `nowTick` (the countdown), `pageTab`. The config itself lives in `notificationConfigStore`.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/notifications/config` | Load the notifications blob |
| PUT | `/api/v1/notifications/config` | Save the config / mute state |
| GET | `/api/v1/sounds` | Sound choices for the pickers |

## Related Pages

- [[atlas/ui/pages/Sounds|Sounds]] — the WAV catalog.
- [[atlas/ui/pages/Speech|Speech]] — TTS/STT providers and voices.
