---
title: AgentTable
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentTable.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---
# AgentTable

**Path**: `frontend/src/components/AgentProfiles/AgentTable.tsx`
**Last Updated**: 2026-12-07

## Purpose

`AgentTable` is the table view of the agent-profiles sidebar on the AgentProfiles page (the alternative list view is `ProfileList`; a view toggle in the header switches between the two). It renders the `profiles` it receives as a sortable, filterable, paginated data table with per-row checkbox selection, a bulk-actions bar, a team filter dropdown, and hover-revealed per-row actions (duplicate, manage tools, add to collection). The component occupies a fixed-width right sidebar (`w-[600px]`) in the page's master-detail layout.

All data processing is **client-side**: the component receives the full `profiles` array and derives the provider list, the filtered/sorted rows, and the current page via `useMemo`. It makes no direct API calls — every mutation (`onSelectProfile`, `onDuplicate`, `onDelete`, `onManageTools`) is delegated to the parent page, and the team filter is parent-owned (`onTeamChange`). `AgentTable` is exported from the `components/AgentProfiles` barrel (`index.ts`) and rendered by `pages/AgentProfiles.tsx` when `viewMode === 'table'`.

> Note: the `Profile` type carries `cognitive_profile_id`, `provider` and `model` fields, but the table displays **four columns** — checkbox, Name (thumbnail + name, description as a tip), Status, Actions. Provider and model are filter/sort keys only; the row renders neither.

## Props Interface

```typescript
interface AgentTableProps {
  profiles: Profile[]
  selectedProfileId?: string
  onSelectProfile: (profile: Profile) => void
  onDuplicate: (profile: Profile) => void
  onDelete: (profileId: string) => Promise<Record<string, unknown> | null>
  isLoading?: boolean
  onViewModeChange?: (mode: 'list' | 'table') => void
  onManageTools?: (agentId: string) => void
  // Team filtering props
  teams?: Collection[]
  selectedTeamId?: string | 'all'
  onTeamChange?: (teamId: string | 'all') => void
  loadingTeams?: boolean
  totalProfiles?: number
}

export type SortColumn = 'name' | 'provider' | 'model' | 'status'
export type SortDirection = 'asc' | 'desc'
```

Defaults applied on destructure: `isLoading = false`, `teams = []`, `selectedTeamId = 'all'`, `loadingTeams = false`, `totalProfiles = 0`. `SortColumn` / `SortDirection` are exported from this module and re-imported by the sibling `AgentTableHeader` (`import type { SortColumn, SortDirection } from './AgentTable'`).

Prop-driven behavior:

- `onViewModeChange` — the list/table toggle renders **unconditionally** in the header's top-right; the table (active) button is `disabled`, and the list button calls `onViewModeChange?.('list')` (a no-op when the parent passes no handler).
- `onTeamChange` — when provided, the "Filter by Team" select is rendered; the select is disabled while `loadingTeams`.
- `onManageTools` — passed down to the row actions; the "Manage Tools" menu item renders only when it is defined.
- `selectedProfileId` — drives row highlighting (`bg-primary/10` via `isRowSelected`); distinct from checkbox selection.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `Profile` (from `services/domain/ProfileService.ts`) | type | Row data model — `name`, `description`, `provider`, `model`, `image_url` |
| `Collection` (from `types/collections.ts`) | type | Team-filter option model — `id`, `name`, `items[]` |
| `AgentTableHeader` (`./AgentTableHeader`) | child | Sortable column headers + select-all checkbox |
| `AgentTableRow` (`./AgentTableRow`) | child | One row: checkbox, the agent cell (thumbnail + name + description tip), status badge, actions |
| `AgentTableFilters` (`./AgentTableFilters`) | child | Search input, provider multi-select, status toggle group, clear filters |
| `AgentTablePagination` (`./AgentTablePagination`) | child | Page-size select, windowed page numbers, prev/next |
| `AgentTableBulkActions` (`./AgentTableBulkActions`) | child | "N agents selected" bar with bulk delete (native `confirm()`) |
| `AgentTableActions` (`./AgentTableActions`, rendered by `AgentTableRow`) | grandchild | Per-row dropdown: Add to Collection, Manage Tools, Duplicate, Delete |
| `pages/AgentProfiles.tsx` | parent | Supplies all props; owns stores and services (see API Endpoints) |
| `stores/agentProfilesStore.ts` (Zustand) | store, via parent | Backs `viewMode`, `selectedTeamId`, `selectedProfileId` props |
| React `useState` / `useMemo` | framework | Local table state + derived rows |

The component imports no service and no store directly — it is fully controlled via props. The page feeds it `profiles` from `profileService.loadFromBackend()` + `subscribe(setProfiles)` (60-second background sync) and teams from `teamToolService.listTeams()`.

## Usage Example

Verbatim from `pages/AgentProfiles.tsx` (rendered when `viewMode === 'table'`):

```tsx
<AgentTable
  profiles={filteredProfiles}
  selectedProfileId={selectedProfile?.id}
  onSelectProfile={handleSelectProfile}
  onDuplicate={handleDuplicateProfile}
  onDelete={handleDeleteProfile}
  isLoading={loading || isSaving}
  onViewModeChange={setViewMode}
  onManageTools={handleManageTools}
  teams={teams}
  selectedTeamId={selectedTeamId}
  onTeamChange={setSelectedTeamId}
  loadingTeams={loadingTeams}
  totalProfiles={profiles.length}
/>
```

## State Used

Single local state object (`useState<AgentTableState>`, initialized from `DEFAULT_STATE`):

```typescript
interface AgentTableState {
  sortColumn: SortColumn        // default 'name'
  sortDirection: SortDirection  // default 'asc'
  searchQuery: string           // default ''
  providerFilter: string[]      // default []
  statusFilter: 'all' | 'active' | 'inactive'  // default 'all'
  currentPage: number           // default 1
  pageSize: number              // default 25
  selectedAgentIds: Set<string> // default empty Set
}
```

Memoized derivations (`useMemo`):

- `providers` — unique, sorted provider names for the filter dropdown.
- `filteredAndSortedProfiles` — pipeline: search (case-insensitive substring on name/description) → provider filter → status filter → sort. Search, provider, and status changes all reset `currentPage` to 1.
- `paginatedProfiles` — slice of the filtered/sorted array for the current page.

External state: none read directly — `viewMode`, `selectedTeamId`, `selectedProfileId` arrive as props but live in the Zustand `agentProfilesStore` at the parent.

## Data Flow — Filtering, Sorting, Pagination, Selection

1. **Filtering** — `AgentTableFilters` reports changes via `onSearch` / `onProviderFilter` / `onStatusFilter`; each handler updates state and resets `currentPage` to 1. The status filter reads `Profile.is_active`: `'active'` keeps every profile whose flag is not `false`, `'inactive'` keeps those where it is `false`.
2. **Sorting** — `AgentTableHeader` calls `onSort(column)`; `handleSort` toggles asc → desc when the same column is re-clicked. Sorting compares lowercased `name` / `provider` / `model`; the `status` column compares `'active'` against `'inactive'` from the same flag.
3. **Pagination** — `AgentTablePagination` renders nothing when `totalItems === 0`; otherwise a page-size select (10/25/50/100), a max-5 window of page numbers with `...` ellipses, prev/next buttons, and a "Showing X to Y" readout. Page-size changes reset to page 1.
4. **Selection** — row checkboxes toggle ids in `selectedAgentIds`. Select-all (`handleSelectAll`) selects only the **current page**'s rows, or deselects everything when all are already selected. When the set is non-empty, `AgentTableBulkActions` appears; bulk delete maps `onDelete` over every selected id with `Promise.allSettled` after a native `confirm()`, then clears the selection — `allSettled`, so one refused delete does not abandon the rest (a failed row stays in the table, its cache entry never dropped). Two selection concepts coexist: checkbox `isSelected` (bulk ops) vs `isRowSelected` (`selectedProfileId` — highlights the row and opens the detail pane via `onSelectProfile`).
5. **Team filter** — parent-owned: `onTeamChange` writes `selectedTeamId` to the store; the parent pre-filters `filteredProfiles` by `team.items[].entity_id` before passing them in. The dropdown label shows per-team agent counts (`team.items?.length`) and an "All Agents (totalProfiles)" option.

Empty states: "No agents yet" (+ "Create one to get started") when `profiles` is empty, otherwise "No agents match your filters" — both in a `colSpan={4}` row matching the four columns.

**Three delete paths, two gates.** The bulk bar confirms with the browser's `confirm()`; the detail pane's Delete Profile and the row menu's Delete both open `DeleteProfileDialog` (the BOM disclosure, the house `Modal`) and the row menu's path receives the same `onDelete` handler this table hands the bulk bar. The row menu is the third surface: `onDelete` is threaded `AgentTable` → `AgentTableRow` → `AgentTableActions`.

## API Endpoints

`AgentTable` makes **no direct network calls**; it is presentational with delegated mutations. Its callbacks resolve through the parent page into `ProfileService` (`basePath '/api/v1/agents'`, 60-second background sync):

- `onDelete(id)` → `handleDeleteProfile` → `profileService.deleteProfile(profileId)`
- `onDuplicate(profile)` → `handleDuplicateProfile` → `profileService.duplicateAgent(profile.id)`
- `onSelectProfile(profile)` → `handleSelectProfile` → `selectProfile(profile.id, 'edit')` (store only, no network)
- `onManageTools(agentId)` → opens the `AgentToolManager` modal (parent local state)
- Team options → parent's `teamToolService.listTeams()`; profiles → parent's `profileService.loadFromBackend()` + `subscribe(setProfiles)`

## Related Components

- Parent: `frontend/src/pages/AgentProfiles.tsx` (renders `AgentTable` when `viewMode === 'table'`)
- List-view sibling: `frontend/src/components/AgentProfiles/ProfileList.tsx`
- Children: `frontend/src/components/AgentProfiles/AgentTableHeader.tsx`, `AgentTableRow.tsx`, `AgentTableFilters.tsx`, `AgentTablePagination.tsx`, `AgentTableBulkActions.tsx`
- Grandchild: `frontend/src/components/AgentProfiles/AgentTableActions.tsx` (rendered by `AgentTableRow`)
- Store: `frontend/src/stores/agentProfilesStore.ts` (via parent props)
- Service: `frontend/src/services/domain/ProfileService.ts` (via parent)
