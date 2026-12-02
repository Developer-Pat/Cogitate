---
title: ToolsTablePagination
type: atlas-component
path: frontend/src/components/Tools/ToolsTablePagination.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# ToolsTablePagination

**Path**: `frontend/src/components/Tools/ToolsTablePagination.tsx`
**Last Updated**: 2026-12-02

## Purpose

The footer strip under the tools table: a page-size `<select>` (**10 / 25 / 50 / 100**), the
"Show … of N items" line, a "Showing X to Y" readout, and the page controls — `‹` prev, the page
numbers, `›` next.

Page numbers are a five-slot window: every page when there are five or fewer; otherwise `1`, an
ellipsis when the current page is past 3, the current page ±1, an ellipsis near the end, and the last
page. Ellipses render as disabled buttons with `…` as their label. The prev/next buttons are the
compliant ones in this family — each is wrapped in a `tooltip tooltip-top` and carries an
`aria-label`. The numbered buttons carry no label beyond their digit, and the current page is marked
only by `btn-active btn-selected`.

Renders **nothing at all** when `totalItems === 0`, so the footer disappears rather than showing
"Showing 0 to 0".

## Props Interface

```typescript
interface ToolsTablePaginationProps {
  currentPage: number
  pageSize: number
  totalItems: number
  onPageChange: (page: number) => void
  onPageSizeChange: (pageSize: number) => void
}
```

`goToPage` guards the range (`1 ≤ page ≤ totalPages`) before calling up. Controlled and stateless —
changing the page size does not reset the page, that is the parent's call.

## Usage

```tsx
<ToolsTablePagination currentPage={page} pageSize={pageSize} totalItems={filtered.length} onPageChange={setPage} onPageSizeChange={setPageSize} />
```

## Related

- `frontend/src/components/Tools/ToolsTable.tsx` — owner; owns the page and size state
- `frontend/src/components/features/workflows/WorkflowTablePagination.tsx` — the sibling variant
- `frontend/src/components/ui/tables/Pagination.tsx` — the generic one
