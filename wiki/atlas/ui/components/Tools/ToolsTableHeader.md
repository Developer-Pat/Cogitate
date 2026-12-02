---
title: ToolsTableHeader
type: atlas-component
path: frontend/src/components/Tools/ToolsTableHeader.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# ToolsTableHeader

**Path**: `frontend/src/components/Tools/ToolsTableHeader.tsx`
**Last Updated**: 2026-12-02

## Purpose

The tools table's `<tr>` of `<th>`s: a select-all checkbox, then **Name**, **Type**, **Capability**,
**Status** (all four sortable), **Access** (not sortable — it is the tool's registry tier, keyed vs
GRAS) and **Actions**.

Two presentational facts that matter to anyone reading the table:

- **The sort affordance is hover-only.** An unsorted column renders `↕` at `opacity-0` and shows it
  at `opacity-30` on `group-hover`; only the active column's `↑`/`↓` is visible unattended. A reader
  cannot see from a static view that the columns are sortable at all.
- **Sorting is mouse-only.** The sortable `<th>`s carry `onClick` with no `tabIndex`, no `role` and no
  key handler, so the sort columns are unreachable from the keyboard.

Sorting itself is the parent's: this component only raises `onSort(column)`.

## Props Interface

```typescript
interface ToolsTableHeaderProps {
  sortColumn: SortColumn          // 'name' | 'type' | 'capability' | 'status' (from ./ToolsTable)
  sortDirection: SortDirection
  allSelected: boolean
  onSort: (column: SortColumn) => void
  onSelectAll: () => void
}
```

## Usage

```tsx
<ToolsTableHeader sortColumn={sortColumn} sortDirection={sortDirection} allSelected={allSelected} onSort={handleSort} onSelectAll={toggleAll} />
```

Controlled, stateless.

## Related

- `frontend/src/components/Tools/ToolsTable.tsx` — owner; owns sort + selection, exports the types
- `frontend/src/components/Tools/ToolsTableRow.tsx` — the rows this header describes
