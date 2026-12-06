---
title: WorkflowTableHeader
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTableHeader.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTableHeader

**Path**: `frontend/src/components/features/workflows/WorkflowTableHeader.tsx`
**Last Updated**: 2026-12-06

## Purpose

The workflow table's header row. Name, Workflows and Updated sort; Description, Tags and Actions do not.
Each sortable column is a [[atlas/ui/components/ui/tables/SortableTh|SortableTh]] — `aria-sort` on the
cell, a real `<button>` inside it, and a faint `↕` on the columns that are not the active one — so the
whole row is reachable from the keyboard. The active column shows `↑` or `↓`. Description hides below
`lg`, Tags below `md` and Updated below `xl`, matching the row's cells.

## Props Interface

```typescript
interface WorkflowTableHeaderProps {
  sortColumn: SortColumn
  sortDirection: SortDirection
  onSort: (column: SortColumn) => void
}
```

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `SortColumn`, `SortDirection` | Types (from `WorkflowTable.tsx`) | Sort state |

## Usage Example

```tsx
<WorkflowTableHeader
  sortColumn={state.sortColumn}
  sortDirection={state.sortDirection}
  onSort={handleSort}
/>
```

## State Used

None — controlled.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTable.tsx` — owner.
- `frontend/src/components/features/workflows/WorkflowTemplateTableHeader.tsx` — template variant.
