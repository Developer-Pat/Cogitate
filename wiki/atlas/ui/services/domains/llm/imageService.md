---
title: imageService
type: atlas-service
path: frontend/src/services/domains/llm/imageService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---

# imageService

**Path**: `frontend/src/services/domains/llm/imageService.ts`
**Type**: service — `class ImageService`, exported as the singleton `imageService` (no default export)
**Last Updated**: 2026-12-06

## Purpose

The API client for the image-asset store. Two surfaces use it: the
[[atlas/ui/pages/ImageManagement|Image Management]] page (the full store) and the agent profile's image picker
(which only lists). Uploads, deletes and imports are all endpoint-per-action; no hook layer sits between either
surface and this service.

## API

| Method | Endpoint | Returns |
|---|---|---|
| `listImages(page = 1, pageSize = 50, curated = 'all', sortBy = 'filename', sortDir = 'asc')` | `GET /api/v1/images?page=&page_size=&curated=&sort_by=&sort_dir=` | `ImageListResponse` (`images[]`, `total`, `page`, `page_size`) — curated filter + sort applied server-side |
| `uploadImagesBulk(files[], strip?)` | `POST /api/v1/images/upload-bulk?strip=` | `BulkUploadResult` (`added[]`, `errors[]`, `total_*`) |
| `uploadImage(file, strip?)` | `POST /api/v1/images/upload?strip=` | `ImageUploadResult` (`filename`, `url`, `size`) — deduped by pixel fingerprint; **no caller** (both surfaces upload in bulk) |
| `batchDelete(filenames[])` | `POST /api/v1/images/batch-delete` | `BatchDeleteResult` (`deleted[]`, `failed[]` with per-file `reason`, `total_*`) |
| `restoreCurated()` | `POST /api/v1/images/restore-curated` | `{ restored[], skipped, total }` |
| `deleteImage(filename)` | `DELETE /api/v1/images/{filename}` | void (409 when the file is in use) |
| `importZip(file, strip?)` | `POST /api/v1/images/import?strip=` | `ImageImportResult` (`added[]`, `added_count`, `errors[]`) |
| — export | `POST /api/v1/images/export` | zip blob — fetched directly in the page, not through this service |

## Types

- `ImageAsset` — `filename`, `url` (`/static/<name>`), `size`, `mime`, `created_at` (unix seconds),
  `used_by: number[]` (agent ids referencing it), `is_curated?: boolean`
- `ImageListResponse` / `ImageUploadResult` / `ImageImportResult`
- `BulkUploadResult` — `added[]` (`filename`, `url`, `size`), `errors[]` (`filename`, `reason`),
  `total_requested`, `total_added`, `total_errors`
- `BatchDeleteResult` — `deleted[]`, `failed[]` (with per-file `reason`), `total_requested`, `total_deleted`,
  `total_failed`

## Notes

- Export is fetched directly (`fetch('/api/v1/images/export', { method: 'POST' })`) so the page can download the
  blob — the `apiClient` abstraction does not handle blob responses.
- `is_curated` is set by the backend (it matches the curated filenames on disk) — the UI never decides curation.
  `ProfileImagePicker` sorts curated first on that flag.
- The picker passes `listImages(1, 200)`: a single page, no paging UI, so a store larger than 200 images is
  truncated there silently.

## Related

- [[atlas/api/routers/images|Images API]]
- [[atlas/ui/pages/ImageManagement|Image Management]] — the store page: list, bulk upload, batch delete, restore, import
- `frontend/src/components/AgentProfiles/ProfileImagePicker.tsx` — the listing-only consumer

## Deprecation / Obsolete Notes

Active — two consumers, no deprecation markers. `uploadImage` (single file) is unreferenced; the bulk call
replaced it on both surfaces.
