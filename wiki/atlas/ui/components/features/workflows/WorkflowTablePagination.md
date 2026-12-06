---
title: WorkflowTablePagination
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTablePagination.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTablePagination

**Path**: `frontend/src/components/features/workflows/WorkflowTablePagination.tsx`
**Last Updated**: 2026-12-01

## Purpose

The workflow table's pagination footer: a page-size selector (10 / 25 / 50 / 100), the item range ("Showing 1 to 25", "of N items"), numbered page buttons and previous/next arrows. Page numbers are capped at five visible entries — first, last and the page's neighbours, with ellipses between. Previous and next are disabled at the ends. The component renders nothing when `totalItems` is 0.

Every control carries an accessible name and a tip: the arrows are `Previous page` / `Next page` (the tip sits on a wrapper, so it still fires while the button is disabled), each number is `Page N` with `aria-current="page"` on the active one, and the size select is `Rows per page` — its visible "Show" is a decorative span, hidden from assistive technology so the select's own name is the only one read.

## Props Interface

```typescript
interface WorkflowTablePaginationProps {
  currentPage: number
  pageSize: number
  totalItems: number
  onPageChange: (page: number) => void
  onPageSizeChange: (pageSize: number) => void
}
```

## Dependencies

None — controlled JSX over daisyUI primitives.

## Usage Example

```tsx
<WorkflowTablePagination
  currentPage={state.currentPage}
  pageSize={state.pageSize}
  totalItems={filteredAndSortedLists.length}
  onPageChange={handlePageChange}
  onPageSizeChange={handlePageSizeChange}
/>
```

## State Used

None — fully controlled. `totalPages`, the visible range and the page-number list are derived on each render.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTable.tsx` — owner.
- `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx` — the template table uses the same footer.
- `frontend/src/components/ui/tables/Pagination.tsx` — generic alternative.
