---
title: Image Management
type: atlas-page
path: frontend/src/pages/ImageManagement.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---

# Image Management

**Component**: `frontend/src/pages/ImageManagement.tsx`
**Route**: `/images` (`frontend/src/config/routes.ts`, title "Image Management", `requiresAuth: true`, icon `photo`); sidebar **Assets** → "Images"
**Last Updated**: 2026-12-01

## Purpose

The asset-management surface for image assets: list, upload, delete, import and export the image store behind `/api/v1/images`.

The store is the filesystem: `data/profile_images/` (gitignored, mounted at `/static/`). Two kinds of assets appear:

- **Curated** — the 15 images whose canonical git-tracked home is `assets/agent-images/`, seeded into the store with stable lowercase-kebab names (e.g. `bob.png`). Flagged **curated** in the table.
- **Uploads** — user-uploaded images (uuid filenames), including agent profile images not drawn from the curated set.

## Key Features

- **Collection-pattern table** — checkbox column, Preview thumbnail, Filename (mono), Size, Type, Used By (`agent N` / `unused`), Actions.
- **Curated badge** — `badge-primary` "curated" beside the type for the 15 canonical assets.
- **Search** (filename) — filters the current page; **pagination** (`PAGE_SIZE = 50`), pager appears only when `total > 50`.
- **Curated filter** — All / Curated / Uploads; server-side (`?curated=`), applied before pagination so totals stay honest.
- **Sortable columns** — Filename / Size / Type headers toggle asc/desc (▲/▼); default filename ascending; server-side (`?sort_by=&sort_dir=`); changing sort resets page and selection.
- **Bulk upload** — the Upload button takes multiple files; per-file validation and pixel dedup; an "Uploading…" state; per-file error reasons reported in one toast.
- **Bulk delete** — checkbox selection with select-all over the shown rows, a "N selected" bar, and a confirm modal; in-use images are reported as failures (skipped, never destroyed); deleted-count and in-use-skips arrive as separate toasts.
- **Strip metadata** — default ON; strips EXIF/ComfyUI workflow metadata from PNGs on upload (bulk and zip import); toasts say "metadata stripped" vs "metadata kept".
- **Restore curated** — a confirm modal then re-copies the 15 canonical files from `assets/agent-images/` into the store (additive-only: uploads untouched, existing files not overwritten, no agent rewiring, no orphan removal).
- **Import / Export** — Export downloads `cogitate-images.zip` (`POST /api/v1/images/export`); Import takes a zip that preserves original filenames (pixel-deduped, idempotent, optional strip; non-images skipped).
- **Delete** — per-row ✕ with a browser confirm; the backend refuses (409) when an image is referenced by an agent.
- The page is wrapped in `ErrorBoundary`; Help (context `image-management`) sits in the `PageBanner` action slot.

## Tooltips

All interactive tooltips are DaisyUI `tooltip` + `data-tip`. Top-row action buttons (Import / Export / Upload / Restore curated / Strip metadata) use `tooltip-bottom` so the bubble opens down and stays on screen; mid-page elements (sort headers, checkboxes, filter select) use `tooltip-top`.

## Data Flow

1. **Load** — `imageService.listImages(page, pageSize, curated, sortBy, sortDir)` → `GET /api/v1/images?page=&page_size=&curated=&sort_by=&sort_dir=`
2. **Selection** — local `Set<string>` of filenames; select-all covers the shown (search-filtered, current-page) rows.
3. **Bulk delete** — `imageService.batchDelete(filenames)` → `POST /api/v1/images/batch-delete` → `deleted[]` / `failed[]`; in-use failures surface as an error toast.
4. **Upload** — hidden `<input type="file" multiple>` → `imageService.uploadImagesBulk(files, stripMeta)` → `POST /api/v1/images/upload-bulk?strip=`
5. **Import** — `imageService.importZip(file, stripMeta)` → `POST /api/v1/images/import?strip=`
6. **Export** — `POST /api/v1/images/export`, saved as `cogitate-images.zip`
7. **Restore** — `imageService.restoreCurated()` → `POST /api/v1/images/restore-curated`
8. **Delete** — `imageService.deleteImage(filename)` → `DELETE /api/v1/images/{filename}`

## State

Local: `images`, `total`, `loading`, `search`, `curatedFilter`, `sortBy`, `sortDir`, `page`, `deleting`, `exporting`, `selectedIds`, `bulkModalOpen`, `bulkDeleting`, `bulkUploading`, `restoring`, `restoreModalOpen`, `stripMeta`. `notificationStore` carries outcomes.

## Related

- [[atlas/api/routers/images|Images API]]
- [[atlas/ui/services/domains/llm/imageService|imageService]]
- [[dev-notes/assets/agent-images|Agent Images (dev note)]]
