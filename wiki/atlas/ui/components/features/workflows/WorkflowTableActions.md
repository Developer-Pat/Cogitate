---
title: WorkflowTableActions
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTableActions.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# WorkflowTableActions

**Path**: `frontend/src/components/features/workflows/WorkflowTableActions.tsx`
**Last Updated**: 2026-12-01

## Purpose

The edit and delete buttons for a workflow-list row: a pencil (opens the editor through `onEdit`) and a trash button that first asks for confirmation with the browser's `confirm("Are you sure you want to delete \"<name>\"?")`, then awaits `onDelete`. Both are disabled while `isLoading` and carry a tooltip and an `aria-label`.

## Props Interface

```typescript
interface WorkflowTableActionsProps {
  list: WorkflowList
  onEdit: () => void
  onDelete: () => Promise<void>
  isLoading: boolean
}
```

`list` supplies the name shown in the confirmation.

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `WorkflowList` | Type | Row data (the name in the confirm prompt) |

## Usage Example

```tsx
<WorkflowTableActions
  list={row}
  onEdit={() => onEdit(row)}
  onDelete={() => onDelete(row)}
  isLoading={deleting}
/>
```

## State Used

None — the confirmation is `window.confirm`.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTable.tsx` — owner table.
- `frontend/src/components/features/workflows/WorkflowTableRow.tsx` — the row that hosts these actions.
