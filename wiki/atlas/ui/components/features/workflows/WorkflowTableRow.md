---
title: WorkflowTableRow
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTableRow.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# WorkflowTableRow

**Path**: `frontend/src/components/features/workflows/WorkflowTableRow.tsx`
**Last Updated**: 2026-12-01

## Purpose

One workflow-list row, six cells: the name (a button that selects the list, with the description beneath it), a description column shown from the `lg` breakpoint, a workflow-count badge (`1 workflow` / `N workflows`), up to three tag badges plus a `+N` overflow (from `md`), the formatted updated time (from `xl`), and the edit/delete actions. A selected row gets the primary tint.

Delete asks for confirmation with the browser's `confirm()` inside `WorkflowTableActions`; both action buttons carry a tooltip and an `aria-label`, and are disabled while `isLoading`.

## Props Interface

```typescript
interface WorkflowTableRowProps {
  list: WorkflowList
  isSelected: boolean
  onSelect: () => void
  onEdit: () => void
  onDelete: () => Promise<void>
  isLoading: boolean
}
```

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `WorkflowTableActions` | Component (local) | Edit and delete buttons |
| `WorkflowList` | Type | Row data |

## Usage Example

```tsx
<WorkflowTableRow
  list={row}
  isSelected={selectedListId === row.id}
  onSelect={() => onSelectList(row)}
  onEdit={() => onEdit(row)}
  onDelete={() => onDelete(row)}
  isLoading={loading}
/>
```

## State Used

None — the row is fully controlled.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTable.tsx` — owner.
- `frontend/src/components/features/workflows/WorkflowTableActions.tsx` — edit and delete buttons.
