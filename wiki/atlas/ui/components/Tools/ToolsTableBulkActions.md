---
title: ToolsTableBulkActions
type: atlas-component
path: frontend/src/components/Tools/ToolsTableBulkActions.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# ToolsTableBulkActions

**Path**: `frontend/src/components/Tools/ToolsTableBulkActions.tsx`
**Last Updated**: 2026-12-02

## Purpose

The bar that appears when tools are ticked in the table: a count ("N tools selected" — pluralised),
a **Clear selection** button (`btn btn-outline btn-xs`) and **Delete N** (`btn btn-error btn-sm`).

Delete asks first with a native `confirm()` — "Are you sure you want to delete N tool(s)? This action
cannot be undone." — and only then awaits `onBulkDelete()`. The bar is presentational otherwise: no
state, no service call of its own, and it never decides what the selection is.

## Props Interface

```typescript
interface ToolsTableBulkActionsProps {
  selectedCount: number
  onBulkDelete: () => Promise<void>    // awaited after the confirm
  onClearSelection: () => void
}
```

## Usage

```tsx
<ToolsTableBulkActions selectedCount={selected.size} onBulkDelete={bulkDelete} onClearSelection={clearSelection} />
```

## Related

- `frontend/src/components/Tools/ToolsTable.tsx` — owner; owns the selection and the delete
- `frontend/src/components/Tools/ToolsTableRow.tsx` — where the ticks come from
