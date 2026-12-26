---
title: Toolkits
type: atlas-page
path: frontend/src/pages/ToolCollectionsManagement.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/page, domain/atlas-ui]
---
# Toolkits

**Component**: `frontend/src/pages/ToolCollectionsManagement.tsx` (exported as `ToolCollectionsManagement`, lazy-loaded as `ToolkitsManagement` in `routes.ts`)
**Route**: `/toolkits` (`frontend/src/config/routes.ts`, title "Toolkits", `requiresAuth: true`); sidebar **Utilities** → "Toolkits"; `/toolboxes` redirects here
**Last Updated**: 2026-12-21

## Purpose

The hub for tool-typed collections — "toolkits". Lists, searches, creates, edits, deletes and opens them, and shows on each card the agents that own the kit.

## Key Features

- **Load** — every collection with `entity_type: 'tool'`, then each kit's owning agents (`GET /api/v1/collections/{id}/agent-owners`, one call per kit). An owners lookup that fails leaves that card without owners; the failure is swallowed because the row is decorative.
- **Recent Collections** — the three kits with the newest `updated_at`, shown only while no search is active.
- **All Toolkits** — the rest; the section excludes the recent rows unless a search is active, so a kit is never shown twice.
- **Search** (name / description) and **sort** (name, item count, created, updated) are client-side `useMemo` work over the loaded list.
- **View toggle** — grid/list from `CollectionsHeader`; the Recent section honours it, the All section always renders grid cards.
- **Create / Edit / Delete** modals; opening a card navigates to `/toolkits/{id}`.
- **States** — a loading spinner; a load error replaces the body with an `alert-error` plus a Retry button. Create, update and delete failures raise a notification instead (`useNotificationStore.getState().addError`, the server's own sentence — a duplicate name is a 409: `A collection named "<name>" already exists.`) and the modal stays open to correct the input.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| CollectionsHeader | `components/features/collections/CollectionsHeader.tsx` | Title, create button, view toggle |
| CollectionsFilters | `components/features/collections/CollectionsFilters.tsx` | Search + sort controls (`filterType="none"`) |
| CollectionsSection | `components/features/collections/CollectionsSection.tsx` | Section wrapper with title/count |
| CollectionCard | `components/features/collections/CollectionCard.tsx` | Kit card (grid/list), with owner badges |
| EmptyState | `components/features/collections/EmptyState.tsx` | Empty-collections state with create CTA |
| CreateCollectionModal | `components/features/collections/CreateCollectionModal.tsx` | Create form |
| EditCollectionModal | `components/features/collections/EditCollectionModal.tsx` | Edit form |
| DeleteConfirmationModal | `components/features/collections/DeleteConfirmationModal.tsx` | Delete confirm |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `hooks/usePageTitle.tsx` | Document title "Toolkits" |
| useNavigate | react-router-dom | Opens `/toolkits/{id}` |
| useMemo / useCallback | react | Recent + filtered lists, stable load handler |

## Data Flow

- **Load** — `collectionsService.listCollections({ entity_type: 'tool' })` → `GET /api/v1/collections?entity_type=tool`; then `agentKitService.getKitOwners(id)` → `GET /api/v1/collections/{id}/agent-owners`.
- **Create** — `createCollection({ name, description, entity_type: 'tool', color, icon })` → reload.
- **Update** — `updateCollection(id, updates)` → reload.
- **Delete** — `deleteCollection(id)` → reload.
- **Filtering** — recent (top 3 by `updated_at`), search and sort in `useMemo`; recent rows are excluded from the All list while not searching.

## State

Local only: `collections`, `ownersMap`, `viewMode`, `searchQuery`, `sortOption`, modal targets, `isLoading`, `error` (load failures); mutation errors go through the notification store.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/collections?entity_type=tool` | List tool collections |
| GET | `/api/v1/collections/{id}/agent-owners` | Agents that own a kit |
| POST | `/api/v1/collections` | Create a toolkit |
| PUT | `/api/v1/collections/{id}` | Update a toolkit |
| DELETE | `/api/v1/collections/{id}` | Delete a toolkit |

## Related Pages

- [[atlas/ui/pages/ToolCollectionDetail|Toolkit Detail]] — one toolkit's contents.
- [[atlas/ui/pages/CollectionsManagement|Collections]] — the other collection types.
- [[atlas/ui/pages/ToolManagement|Tool Management]] — the flat tool registry.
