---
title: TrashService
type: atlas-service
path: frontend/src/services/domain/TrashService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# TrashService

**Path**: `frontend/src/services/domain/TrashService.ts`
**Type**: service — `class TrashService` typed by the exported `ITrashService` interface, behind the singleton
`trashService` (named and default)

## Purpose

The trash page's client: one surface over every shelf. **The page never names a shelf** — the tab list comes from
`getShelves()`, which reads the backend's registry, so a new shelf appears on the page the day it is registered
rather than the day someone edits the frontend.

The response shapes are the server's own fields, rendered as given: `entries[].note` is the shelf's sentence about
what an entry is, and `restorable` is the row-versus-residue answer that only the shelf can make.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getShelves()` | `GET /api/v1/trash` | `{ shelves: TrashShelf[] }` |
| `getShelf(key)` | `GET /api/v1/trash/{key}` | `TrashListing` |
| `restore(key, name)` | `POST /api/v1/trash/{key}/restore/{name}` | `RestoredEntry` |
| `purge(key, name)` | `POST /api/v1/trash/{key}/purge/{name}` body `{ confirm: true }` | `PurgedEntry` |
| `empty(key)` | `POST /api/v1/trash/{key}/empty` body `{ confirm: true }` | `EmptiedShelf` |

```typescript
interface TrashEntry {
  name: string; is_dir: boolean; size_bytes: number
  retired_at: number        // the entry's own mtime — an observation, not a property
  files: string[]           // what is inside a directory; empty for a loose file
  restorable: boolean       // true only when a RECORD exists to put it back to
  note: string              // why it is not restorable, or what the entry is
}

type RestoredEntry = { restored: boolean } & Record<string, unknown>
```

## Data Flow / Notes

- **Every method returns the raw `ApiResponse`.** This service does not unwrap `data`, so the caller reads
  `res.error` — the opposite of the `data!` clients (comp 128) and the reason the trash page can report a refusal.
- **Mutations do not retry** (`retries: 0`). A restore and a purge both name the entry they act on; a retry would
  re-send a name that has already moved, turning a success into a 404 the person cannot explain.
- **`confirm: true` is an intent flag, not a gate.** Any caller can send it; what it buys is the difference
  between a request that decided and one that merely arrived — a lost body or a defaulted script fails instead of
  deleting. `restore` does not carry it; the two destructive calls do.
- **The base path is the full `/api/v1/trash`.** The client does not auto-prefix, and a bare `/trash` 404s silently
  through the vite proxy, which reads as an empty page.
- **`empty()` takes no phrase.** The confirmation is the dialog the person answered; a sentence the server holds
  while the client retypes it is a speed bump, not a gate.
- **A restore's report is shelf-shaped** (`restored` plus whatever that shelf returns — an agent's id and workspace
  key, a run's landing path and `renamed` when its name was taken), so the page shows the shelf's sentence and
  keeps the rest unexamined.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all five requests |
| `ApiResponse` | `@/types` | the return envelope |

## Consumers

**One render site**: `pages/Trash.tsx`. Three more modules import types only — `components/features/trash/TrashShelfTable.tsx`,
`PurgeEntryModal.tsx` and `shelfShape.ts`.

## Usage Example

```tsx
const res = await trashService.purge(shelfKey, entry.name)
if (res.error) return setError(res.error.message)   // a 404 here means "already gone", shown as it arrived
```

## Related

- [[atlas/ui/pages/Trash|Trash]] — the page, and the only consumer that calls it
- [[atlas/ui/services/apiClient|apiClient]] — `retries: 0` and the envelope contract

## Deprecation / Obsolete Notes

Active — one page, five routes, and the app's only restore path. The backend's trash registry is what decides which
shelves exist.
