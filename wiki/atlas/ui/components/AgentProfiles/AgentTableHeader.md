---
title: AgentTableHeader
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentTableHeader.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# AgentTableHeader

**Path**: `frontend/src/components/AgentProfiles/AgentTableHeader.tsx`
**Last Updated**: 2026-12-02

## Purpose
Sortable agents-table header — select-all checkbox, Name and Status sort columns, and a fixed Actions column.

Sort state is shown by a glyph that stays invisible until the header is hovered (`opacity-0 group-hover:opacity-30` when the column is not the active sort) and an `↑`/`↓` on the active column.

## Props Interface
```typescript
interface AgentTableHeaderProps {
  sortColumn: SortColumn
  sortDirection: SortDirection
  allSelected: boolean
  onSort: (column: SortColumn) => void
  onSelectAll: () => void
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `SortColumn`, `SortDirection` (`./AgentTable`) | Types | Sort state, exported from the table that owns it |

## Usage Example
```tsx
<AgentTableHeader sortColumn={sort} sortDirection={dir} allSelected={all} onSort={setSort} onSelectAll={toggleAll} />
```

## State Used
None — controlled.

## Related Components
- AgentProfiles/AgentTable.tsx — owner
- Tools/ToolsTableHeader.tsx — parallel pattern