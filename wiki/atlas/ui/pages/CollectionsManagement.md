---
title: Collections Management
type: atlas-page
path: frontend/src/pages/CollectionsManagement.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/page, domain/atlas-ui]
---
# Collections Management

**Component**: `frontend/src/pages/CollectionsManagement.tsx`
**Route**: `/collections` (`frontend/src/config/routes.ts`, title "Collections", `requiresAuth: true`)
**Last Updated**: 2026-12-21

## Purpose

The hub for entity collections — tools, providers, macro sets, templates. Pick an entity-type filter to reveal collections, then search, sort, create, edit and delete them through cards and modals. The tool-only variant is Toolkits at `/toolkits`.

## Key Features

- **Full CRUD** — Create / Edit / Delete modals wired to `collectionsService`, each followed by a list reload.
- **Entity-type filter** — `none` / `all` / `tool` / `provider` / `macro_set` / `template`. A specific type must be selected before any collections display; `none` shows the "No filter selected" badge.
- **Client-side search** — case-insensitive match on name and description.
- **Client-side sorting** — name, item count, created date, updated date.
- **Recent Collections rail** — the top 3 by `updated_at`, only when the filter is `all` and no search is active.
- **Grid/list toggle** — `CollectionsHeader` sets the view, `CollectionsSection` applies the layout classes.
- **Active-filter badges** — type and search with one-click clearing, plus a "No results" indicator.
- **Empty state** — `EmptyState` with a contextual create CTA.
- **Loading spinner and error alert with Retry** — Retry re-invokes `loadCollections`; the alert covers a load failure only.
- **Mutation failures are toasts** — create / update / delete failures raise a notification with the server's own sentence (a duplicate name is a 409: `A collection named "<name>" already exists.`) and the modal stays open to correct the input.
- **Navigation** — opening a collection goes to `/collections/{id}`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| CollectionsHeader | `frontend/src/components/features/collections/CollectionsHeader.tsx` | Title/subtitle, view toggle, "New Collection" |
| CollectionsFilters | `frontend/src/components/features/collections/CollectionsFilters.tsx` | Entity-type filter, search with clear, sort dropdown |
| CollectionsSection | `frontend/src/components/features/collections/CollectionsSection.tsx` | Section wrapper: title, count badge, layout classes |
| CollectionCard | `frontend/src/components/features/collections/CollectionCard.tsx` | One collection (grid card or list row) with Open/Edit/Delete |
| EmptyState | `frontend/src/components/features/collections/EmptyState.tsx` | Search-specific and "create first" empty states |
| CreateCollectionModal | `frontend/src/components/features/collections/CreateCollectionModal.tsx` | New collection form (name, description, type, color, icon) |
| EditCollectionModal | `frontend/src/components/features/collections/EditCollectionModal.tsx` | Pre-filled edit form with read-only item count and created date |
| DeleteConfirmationModal | `frontend/src/components/features/collections/DeleteConfirmationModal.tsx` | Confirm before delete |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Document title "Collections" |
| useNavigate | `react-router-dom` | Opens `/collections/{id}` |
| useCollectionSync | `frontend/src/hooks/useCollectionSync.ts` | Reloads when a collection mutates in another window |
| useDomainSync | `frontend/src/hooks/useDomainSync.ts` | Reloads on the `agent-list` and `workflow-list` domain events |
| useState / useEffect / useMemo / useCallback | react | Local state and the derived recent/filtered lists |

## Data Flow

1. **Load (mount)** — `collectionsService.listCollections()` → `GET /api/v1/collections`; the response's `collections` go to local state, a failure sets `error` and clears the list.
2. **Derived views** — `recentCollections` = top 3 by `updated_at`; `filteredCollections` = type filter → search → sort, all in `useMemo`.
3. **Create** — `CollectionCreate` payload → `POST /api/v1/collections` → reload → close.
4. **Edit** — `updateCollection(id, updates)` → `PUT /api/v1/collections/{id}` → reload → close.
5. **Delete** — `deleteCollection(id)` → `DELETE /api/v1/collections/{id}` → reload → close.
6. **Open** — navigate to `/collections/{collectionId}`.
7. Mutation failures (create / update / delete) raise a toaster notification carrying the server's sentence and keep the modal open; the page's `error` alert covers a load failure only.

## State

Local `useState` only: collections, loading, error (load failures), view mode, filters, sort, modal targets. Mutation failures go through the notification store (`useNotificationStore.getState().addError`) — a call, not a subscription. `CollectionsService` keeps an in-memory list cache with a two-minute TTL for unfiltered listings; create, update and delete invalidate it. All HTTP goes through `apiClient`; the service logs through `frontendLoggingService`.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/collections` | List collections (`entity_type`, `search`, `is_active`, `limit`, `offset`) |
| POST | `/api/v1/collections` | Create (name, description, entity_type, color, icon) |
| PUT | `/api/v1/collections/{id}` | Update (name, description, color, icon) |
| DELETE | `/api/v1/collections/{id}` | Delete |

`CollectionsService` also exposes `getCollection`, `getCollectionItems`, `addItemToCollection`, `removeItemFromCollection`, `findCollectionsContainingEntity`, `isEntityInAnyCollection`; other pages exercise those.

## Related Pages

- [[atlas/ui/pages/CollectionDetail|Collection Detail]] — `/collections/:collectionId`.
- [[atlas/ui/pages/ToolCollectionsManagement|Toolkits]] — the tool-only variant at `/toolkits`, sharing the same components.
- [[atlas/ui/pages/TeamsManagement|Collectives]] — the `agent`-typed variant.
- [[atlas/ui/pages/ToolManagement|Tool Management]] — the flat tool registry.
