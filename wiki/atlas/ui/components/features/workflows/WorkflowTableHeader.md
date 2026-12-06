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

The workflow table's header row. Name, Workflows and Updated sort (clicking the active column flips the direction); Description, Tags and Actions do not. The active column shows an up or down arrow; an inactive sortable column shows a faint up/down glyph while its own header cell is hovered — the `group` class sits on the `<th>`, so hovering the row elsewhere does not reveal it. Description hides below `lg`, Tags below `md` and Updated below `xl`, matching the row's cells.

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
