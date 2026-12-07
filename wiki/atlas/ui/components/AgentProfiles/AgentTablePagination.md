---
title: AgentTablePagination
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentTablePagination.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---
# AgentTablePagination

**Path**: `frontend/src/components/AgentProfiles/AgentTablePagination.tsx`
**Last Updated**: 2026-12-02

## Purpose
Agents-table pagination — page-size selector (10/25/50/100), the item-range readout, prev/next and a five-wide page window with `…` gaps.

Renders `null` when `totalItems` is 0. The window is: page 1, then the current page ±1, then the last page, with `…` where the sequence skips.

Every control carries its accessible name and a tip: the arrows sit inside a `tooltip tooltip-top`
wrapper (so the tip still fires while the button is disabled) and are labelled **Previous page** /
**Next page**; each numbered button is labelled **Page N** and marks the active page with
`aria-current="page"`; the page-size `<select>` is labelled **Rows per page**, with the visible "Show"
caption hidden from the accessible tree.

## Props Interface
```typescript
interface AgentTablePaginationProps {
  currentPage: number
  pageSize: number
  totalItems: number
  onPageChange: (page: number) => void
  onPageSizeChange: (pageSize: number) => void
}
```

## Dependencies
None (pure JSX).

## Usage Example
```tsx
<AgentTablePagination currentPage={page} pageSize={size} totalItems={total} onPageChange={setPage} onPageSizeChange={setSize} />
```

## State Used
None — controlled.

## Related Components
- AgentProfiles/AgentTable.tsx — owner
- Tools/ToolsTablePagination.tsx — parallel pattern