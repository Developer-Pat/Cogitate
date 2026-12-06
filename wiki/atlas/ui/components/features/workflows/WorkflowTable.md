---
title: WorkflowTable
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTable.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTable

**Path**: `frontend/src/components/features/workflows/WorkflowTable.tsx`
**Last Updated**: 2026-12-06

## Purpose

The workflow-lists table. Filtering, sorting and pagination all run client-side over the passed-in lists:

- **Search** — case-insensitive substring over the list `name` and `description`.
- **Tag filter** — a list survives when it carries **any** of the selected tags (OR, not AND).
- **Sort** — `name`, `workflow_count` or `updated_at` (as timestamps); clicking the active column flips the direction. The `SortColumn` union also carries `tags` and the comparator has a tag-count branch, but the header has no control that sets it.
- **Pagination** — 25 rows a page by default; changing the page size, searching or changing the tag filter returns to page 1.

It renders the filter bar, a zebra table with a sticky header and the pagination footer. Empty states are separate: "No workflow lists yet" when the source list is empty, "No workflow lists match your filters" when the filters emptied it. `onViewModeChange` is accepted but unused.

## Props Interface

```typescript
interface WorkflowTableProps {
  workflowLists: WorkflowList[]
  selectedListId?: string
  onSelectList: (list: WorkflowList) => void
  onEdit: (list: WorkflowList) => void
  onDelete: (list: WorkflowList) => Promise<void>
  isLoading?: boolean
  onViewModeChange?: (mode: string) => void   // accepted, unused
  tags?: string[]
  filterTags?: string[]
  onFilterTagsChange?: (tags: string[]) => void
}

export type SortColumn = 'name' | 'workflow_count' | 'updated_at' | 'tags'
export type SortDirection = 'asc' | 'desc'
```

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `WorkflowTableFilters` | Component (local) | Search input and tag dropdown |
| `WorkflowTableHeader` | Component (local) | Sortable header row |
| `WorkflowTableRow` | Component (local) | One list row |
| `WorkflowTablePagination` | Component (local) | Page controls |
| `WorkflowList` | Type | Data shape |

## Usage Example

```tsx
<WorkflowTable
  workflowLists={lists}
  selectedListId={selected?.id}
  onSelectList={setSelected}
  onEdit={openEditor}
  onDelete={del}
  tags={tagNames}
  filterTags={ft}
  onFilterTagsChange={setFt}
/>
```

## State Used

One state object: `sortColumn` (`name`), `sortDirection` (`asc`), `searchQuery` (`''`), `currentPage` (1), `pageSize` (25). `filteredAndSortedLists` and `paginatedLists` are memoized derivations; filter tags arrive as props.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTableHeader.tsx`
- `frontend/src/components/features/workflows/WorkflowTableRow.tsx`
- `frontend/src/components/features/workflows/WorkflowTableActions.tsx`
- `frontend/src/components/features/workflows/WorkflowTablePagination.tsx`
- `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx` — template variant with its own sort columns
