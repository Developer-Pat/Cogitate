---
title: soundsService
type: atlas-service
path: frontend/src/services/domain/soundsService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# soundsService

**Path**: `frontend/src/services/domain/soundsService.ts`
**Type**: service (class + singleton) plus one module-level function, `soundFileUrl`

## Purpose

The notification-sound assets: list, upload, delete and restore the curated set, and the one place a
playable sound URL is built.

## Exported API

| Export | Request | Returns |
|---|---|---|
| `soundFileUrl(filename)` | — (builds `${API_BASE_URL}/api/v1/sounds/{filename}/file`) | `string` |
| `soundsService.listSounds(page, pageSize, curated, sortBy, sortDir)` | `GET /api/v1/sounds?…` | `SoundListResponse` |
| `soundsService.uploadSound(file)` | `POST /api/v1/sounds/upload` (multipart via `apiClient.upload`) | `SoundUploadResult`; rejects on a refused upload |
| `soundsService.deleteSound(filename)` | `DELETE /api/v1/sounds/{filename}` (204) | `void` |
| `soundsService.restoreCurated()` | `POST /api/v1/sounds/restore-curated` | `{ restored, skipped, total }` |

```typescript
interface SoundAsset {
  filename: string; url: string; size: number; mime: string; created_at: number
  is_curated?: boolean; is_configured?: boolean
}
interface SoundListResponse { sounds: SoundAsset[]; total: number; page: number; page_size: number }
```

`listSounds` defaults: page 1, page size 50, `curated: 'all'`, sort by `filename` ascending.

## Data Flow / Notes

- **`soundFileUrl` is the only sound URL builder.** The served bytes ride the API
  (`/api/v1/sounds/{filename}/file`); there is no static mount, so a play site that concatenates its
  own path would hit a dead one. Three play sites in `NotificationContainer` call this function.
- **`uploadSound` sends the file through the multipart helper.** It builds a `FormData` and passes it
  to `apiClient.upload()`, the helper that sends `FormData` intact — `apiClient.post` JSON-stringifies
  every body, so the same call through it would reach the backend as the string `{}` under a multipart
  content type with no boundary, and `upload_sound(file: UploadFile)` would receive no part. The
  method rejects with the server's message on an error envelope and resolves only with a 2xx body; a
  2xx with no body rejects too, so the caller never receives `undefined` under the non-optional type.
- **The other three calls do not check the envelope.** `listSounds`, `restoreCurated` and
  `deleteSound` return `resp.data as …` (or discard the response), so a failed read or write resolves
  `undefined` and the caller either throws on a property access or reports success over a failure.
- `restoreCurated` returns the server's restored/skipped/total counts so the page can say how many
  were put back.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient`, `API_BASE_URL` | `../apiClient` | requests, and the origin `soundFileUrl` prefixes |

## Consumers

- `pages/SoundsManagement.tsx` — `listSounds`, `uploadSound`, `deleteSound`, `restoreCurated`.
- `pages/NotificationsConfigPage.tsx` — `listSounds` (the sound picker's catalogue).
- `components/NotificationContainer.tsx` — `soundFileUrl` in three `new Audio(...)` sites (the
  per-class ping, the sticky siren, and the fallback sound).

## Usage Example

```tsx
const { sounds } = await soundsService.listSounds(1, 50, 'curated')
const audio = new Audio(soundFileUrl(sounds[0].filename))
```

## Related

- [[atlas/ui/services/domain/notificationConfigService|notificationConfigService]] — `sound_id`, the
  per-class fields and the level the assets are chosen by
- [[atlas/ui/services/domain/ttsConfigService|ttsConfigService]] — the spoken alternative to a sound

## Deprecation / Obsolete Notes

Active — three consumers, no deprecation markers. The upload is the one call that refuses on failure;
the list, delete and restore paths still resolve `undefined` over a refused request.
