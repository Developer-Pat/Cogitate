---
title: WorkflowTemplateTableHeader
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTemplateTableHeader.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTemplateTableHeader

**Path**: `frontend/src/components/features/workflows/WorkflowTemplateTableHeader.tsx`
**Last Updated**: 2026-12-01

## Purpose

The template table's header row. Six sortable columns — Name, Category, Type, Version, Tags, Updated —
each a [[atlas/ui/components/ui/tables/SortableTh|SortableTh]]: `aria-sort` on the cell, a real button
inside it, `↑`/`↓` on the active column and a faint `↕` on the rest, always drawn. A seventh, unsortable
Actions column closes the row.

## Props Interface

```typescript
interface Props {
  sortColumn: SortColumn
  sortDirection: SortDirection
  onSort: (column: SortColumn) => void
}
```

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `SortColumn`, `SortDirection` | Types (from `WorkflowTemplateTable.tsx`) | Sort state |

## Usage Example

```tsx
<WorkflowTemplateTableHeader
  sortColumn={state.sortColumn}
  sortDirection={state.sortDirection}
  onSort={handleSort}
/>
```

## State Used

None — controlled.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx` — owner.
- `frontend/src/components/features/workflows/WorkflowTableHeader.tsx` — the list-table variant.
