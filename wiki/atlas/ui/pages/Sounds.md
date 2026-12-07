---
title: Sounds
type: atlas-page
path: frontend/src/pages/SoundsManagement.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/page, domain/atlas-ui]
---

# Sounds

**Component**: `frontend/src/pages/SoundsManagement.tsx`
**Route**: `/sounds` (`frontend/src/config/routes.ts`, title "Sounds", `requiresAuth: true`, icon `music`, breadcrumb "Sounds"); sidebar **Assets** → "Sounds"
**Last Updated**: 2026-12-07

## Purpose

The notification-sound catalog: upload, restore, preview, browse and delete the WAV assets the toasts play. The notification config (which sound, the mute, the volume) lives on [[atlas/ui/pages/NotificationsConfig|Notifications]]; the voice (TTS/STT) lives on [[atlas/ui/pages/Speech|Speech]]. This page is the raw catalog only.

The store is the filesystem: `data/notification-sounds/` (gitignored). Bytes are served through `GET /api/v1/sounds/{filename}/file` — a static mount would collide with the SPA route. Two kinds appear:

- **Curated** — the sounds shipped in `assets/notification-sounds/` (five self-synthesized WAVs), seeded additively at startup and restorable from the page.
- **Uploads** — user WAVs, flagged by the absence of the curated badge.

## Key Features

- **The catalog table** — Play (▶ off the Audio API, no libraries), Filename (mono), Size, Source, Actions. Source shows a **curated** badge for shipped assets and an **in use** badge for the sound the notifications config points at.
- **The filter** — All / Curated / Uploads, server-side (`?curated=`): the page asks for page 1 with `page_size=50`.
- **Upload** — the header's "Upload WAV" opens a hidden multi-file picker (`.wav`); each file is checked for the `.wav` suffix app-side and uploaded individually through the multipart helper. Each file carries its own outcome: a success toast names it, and a refusal names the file with the server's message while the rest of the batch still uploads.
- **Preview** — ▶ plays the file at full volume; a second preview stops the first. The configured volume is a Notifications-page setting and does not apply to this audition.
- **Restore curated** — a confirm modal re-copies the curated files from `assets/notification-sounds/` into the store. Additive: uploads are untouched and existing files are not overwritten. The toast reports how many were restored, or "All curated sounds present".
- **Delete** — per-row ✕. The sound referenced by the notifications config is protected: the backend refuses the delete and its detail is surfaced in an error toast.
- The page is wrapped in `ErrorBoundary`; the `PageBanner` carries Restore curated, Upload WAV and Help (context `sounds`).

## Data Flow

- **Load** — `soundsService.listSounds(1, 50, curatedFilter)` → `GET /api/v1/sounds?page=1&page_size=50&curated=&sort_by=filename&sort_dir=asc`
- **Upload** — `soundsService.uploadSound(file)` → `POST /api/v1/sounds/upload` (multipart, sent by `apiClient.upload`)
- **Delete** — `soundsService.deleteSound(filename)` → `DELETE /api/v1/sounds/{filename}`
- **Restore** — `soundsService.restoreCurated()` → `POST /api/v1/sounds/restore-curated` → `{restored[], skipped, total}`

## State

Local: `sounds`, `total`, `loading`, `curatedFilter`, `deleting`, `restoring`, `restoreModalOpen`, `uploading`; a `playingRef` holds the current preview. `notificationStore` carries outcomes.

## Related

- [[help/sounds|Sounds help]] — the page help
- [[atlas/ui/pages/NotificationsConfig|Notifications]] — sound choice, per-class mapping, mute and volume
- [[atlas/ui/pages/Speech|Speech]] — the TTS/STT providers and voices
