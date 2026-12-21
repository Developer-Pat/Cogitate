---
title: Teams Management
type: atlas-page
path: frontend/src/pages/TeamsManagement.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/page, domain/atlas-ui]
---
# Teams Management

**Component**: `frontend/src/pages/TeamsManagement.tsx`
**Route**: `/teams` (`frontend/src/config/routes.ts`, title/breadcrumb "Collectives", `requiresAuth: true`, icon `users`)
**Last Updated**: 2026-12-21

## Purpose

Lists agent collectives — "teams" in the data model — with full CRUD and search/sort. A team is a collection whose `entity_type` is `agent`; this page is the collections UI specialised for that type. Opening a team goes to `/teams/:teamId`.

## Key Features

- Loads all agent teams on mount: `collectionsService.listCollections({ entity_type: 'agent' })`.
- **Search** — case-insensitive substring match over name and description.
- **Sort** — Name (alphabetical), Member Count (`item_count` desc), Newest First (`created_at` desc), Recently Updated (`updated_at` desc).
- **TeamsTable** — icon, name, description, member-count badge, last-updated date; row click or Open navigates to the detail page; Edit and Delete open their modals.
- **Create modal** — locked to `entity_type='agent'`; the shared modal switches its labels to "Create New Collective" / "Create Collective".
- **Edit modal** — name/description/color/icon, read-only item count and created date, submit disabled until something changes.
- **Delete confirmation** — warns that the collective and all its items are permanently removed.
- **Empty states** — "No teams yet" with a "Create Your First Team" CTA, or a search no-results message.
- **Loading / error** — a spinner while fetching; an `alert-error` with Retry on a load failure.
- **Mutation failures are toasts** — create / update / delete failures raise a notification with the server's own sentence (a duplicate name is a 409: `A collection named "<name>" already exists.`) and the modal stays open to correct the input.
- Title/meta: `usePageTitle('Collectives', 'Organize agents into collectives')`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| CollectionsHeader | `frontend/src/components/features/collections/CollectionsHeader.tsx` | "Collectives" title/subtitle and "New Collective" button (the view toggle is wired to a no-op here) |
| TeamsTable | `frontend/src/components/Teams/TeamsTable.tsx` | Team rows: icon, name, description, members badge, updated date; Open/Edit/Delete |
| EmptyState | `frontend/src/components/features/collections/EmptyState.tsx` | "No teams yet" CTA or search no-results |
| CreateCollectionModal | `frontend/src/components/features/collections/CreateCollectionModal.tsx` | Create form; `entityType="agent"` locks the type and switches the labels |
| EditCollectionModal | `frontend/src/components/features/collections/EditCollectionModal.tsx` | Pre-filled edit form |
| DeleteConfirmationModal | `frontend/src/components/features/collections/DeleteConfirmationModal.tsx` | Confirm-before-delete with name and item count |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Document title "Collectives" |
| useTeamSync | `frontend/src/hooks/useTeamSync.ts` | Cross-window/tab sync — re-runs `loadCollections()` when a team mutates elsewhere |
| useState / useEffect / useMemo / useCallback | react | Local state, initial load, derived list, stable load callback |
| useNavigate | react-router-dom | Opens `/teams/{collectionId}` |

## Data Flow

1. **Load** — `loadCollections()` calls `collectionsService.listCollections({ entity_type: 'agent' })` → `GET /api/v1/collections?entity_type=agent&limit=100&offset=0`. Because the type is always set, the service's two-minute unfiltered cache is bypassed.
2. **Derive** — `useMemo` filters by `searchQuery` and sorts by `sortOption`, producing the rows for `TeamsTable` (or `EmptyState`).
3. **Create** — `CollectionCreate` with `entity_type: 'agent'` → `POST /api/v1/collections` → reload → close.
4. **Update** — `PUT /api/v1/collections/{id}` → reload → close.
5. **Delete** — `DELETE /api/v1/collections/{id}` → reload → close.
6. **Errors** — a LOAD failure sets `error` (the alert with Retry) and clears the list; a create / update / delete failure raises a toaster notification carrying the server's sentence and leaves the form open.

## State

Local only: `collections`, `isLoading`, `error` (load failures), `searchQuery`, `sortOption`, modal targets. The shared module-level cache lives in `collectionsService`; mutation errors go through the notification store (`useNotificationStore.getState().addError`), not a subscription.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/collections?entity_type=agent&limit=100&offset=0` | List agent collectives |
| POST | `/api/v1/collections` | Create (`entity_type: 'agent'`) |
| PUT | `/api/v1/collections/{id}` | Update name/description/color/icon |
| DELETE | `/api/v1/collections/{id}` | Delete the collective and its items |

The separate `/api/v1/teams` endpoints are used by `teamToolService` on Agent Profiles, not by this page.

## Related Pages

- [[atlas/ui/pages/TeamDetail|Collective Detail]] — `/teams/:teamId`.
- [[atlas/ui/pages/CollectionsManagement|Collections]] — the same UI unfiltered by type.
- [[atlas/ui/pages/CollectionDetail|Collection Detail]] — the generic detail view.
- [[atlas/ui/pages/ToolCollectionsManagement|Toolkits]] — the tool-typed variant, same service.
