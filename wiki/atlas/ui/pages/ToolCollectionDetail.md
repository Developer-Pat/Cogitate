---
title: Toolkit Detail
type: atlas-page
path: frontend/src/pages/ToolCollectionDetail.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Toolkit Detail

**Component**: `frontend/src/pages/ToolCollectionDetail.tsx` (lazy-loaded as `ToolkitDetail` in `routes.ts`)
**Route**: `/toolkits/:collectionId` (`frontend/src/config/routes.ts`, title "Toolkit Detail", `requiresAuth: true`); `/toolboxes/:collectionId` and `/tool-collections/:collectionId` redirect here
**Last Updated**: 2026-12-01

## Purpose

One toolkit and its contents: add tools, remove tools, and edit or delete the collection itself.

## Key Features

- **Header** — back button, icon, name, description, and metadata (item count, created, updated).
- **Actions** — Add to Toolkit, Edit, Delete (confirm modal).
- **Tools grid** — a `ToolItemCard` per item (entity name, added date, "Tool" badge, remove ✕).
- **Empty state** — "No tools in this toolbox" plus an Add to Toolkit CTA.
- **Not-found state** — when the load fails or the collection is absent, a "Collection Not Found" card with a back button (the empty-string case reads "the toolbox you're looking for doesn't exist").
- **Cross-window sync** — `useCollectionSync` reloads this page when another window publishes a collection mutation.
- **Toasts** — remove, update and delete each report success/error through `notificationStore`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| ToolItemCard | defined inline in `ToolCollectionDetail.tsx` | Item card with remove action |
| EditCollectionModal | `components/features/collections/EditCollectionModal.tsx` | Edit collection details |
| DeleteConfirmationModal | `components/features/collections/DeleteConfirmationModal.tsx` | Delete confirmation |
| AddToolsToToolboxModal | `components/features/collections/AddToolsToToolboxModal.tsx` | Pick tools to add (`toolbox` prop) |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| useParams | react-router-dom | Reads `collectionId` from the URL |
| useNavigate | react-router-dom | Back to `/toolkits`; redirect after delete |
| useCollectionSync | `hooks/useCollectionSync.ts` | Reloads on cross-window collection events |
| useNotificationStore | `stores/notificationStore.ts` | Success/error toasts |

## Data Flow

- **Load** — `collectionsService.getCollection(collectionId)` → `GET /api/v1/collections/{id}`.
- **Add tools** — `AddToolsToToolboxModal` posts the selection → reload on `onToolsAdded`.
- **Remove tool** — `removeItemFromCollection(collection.id, itemId)` → `DELETE /api/v1/collections/{id}/items/{itemId}` → reload.
- **Update** — `updateCollection(collection.id, updates)` → `PUT /api/v1/collections/{id}` → reload.
- **Delete** — `deleteCollection(id)` → `DELETE /api/v1/collections/{id}` → navigate to `/toolkits`.

## State

Local: `collection`, `isLoading`, `error`, the modal targets (`editingCollection`, `deletingCollection`, `showAddModal`). `notificationStore` carries the outcomes.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/collections/{id}` | Load the toolkit |
| POST | `/api/v1/collections/{id}/items` | Add tools (via the modal) |
| DELETE | `/api/v1/collections/{id}/items/{itemId}` | Remove a tool |
| PUT | `/api/v1/collections/{id}` | Update the toolkit |
| DELETE | `/api/v1/collections/{id}` | Delete the toolkit |

## Related Pages

- [[atlas/ui/pages/ToolCollectionsManagement|Toolkits]] — the parent listing.
- [[atlas/ui/pages/CollectionDetail|Collection Detail]] — the non-tool variant.
