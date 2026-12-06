---
title: Pagination (logs)
type: atlas-component
path: frontend/src/components/logs/Pagination.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# Pagination (logs)

**Path**: `frontend/src/components/logs/Pagination.tsx`
**Last Updated**: 2026-12-02

## Purpose
Log-table pagination — Prev/Next buttons, page-number buttons with ellipsis collapsing (max 5 visible: first, current±1, last), and an item-range display ('Showing X-Y of N logs'). Returns null when totalPages is 0.

The details that distinguish it from the other two paginations:

- **Prev/Next are text buttons** ("Prev" / "Next"), each wrapped in `tooltip tooltip-top` whose
  `data-tip` states the reason when it is disabled — "Already on the first page" / "Already on the
  last page" — and each carries an `aria-label`.
- Page numbers carry `aria-label="Go to page N"` and mark the current page with `btn-primary`.
- An ellipsis here is a plain `<span>`, not a disabled button (`ToolsTablePagination` does the
  opposite).
- **With `totalPages` at 0 it renders nothing** — the early return is on `totalPages === 0`, so the
  "No logs found" branch in the count line is unreachable; a page with no rows at all shows the table's
  own empty state instead.

## Props Interface
```typescript
interface PaginationProps {
  currentPage: number
  totalPages: number
  totalItems: number
  pageSize: number
  hasPrevPage: boolean
  hasNextPage: boolean
  onPrevPage: () => void
  onNextPage: () => void
  onPageChange: (page: number) => void
}
```

## Dependencies
None (pure JSX).

## Usage Example
```tsx
<Pagination
  currentPage={page}
  totalPages={totalPages}
  totalItems={total}
  pageSize={pageSize}
  hasPrevPage={page > 1}
  hasNextPage={page < totalPages}
  onPrevPage={() => setPage(p => p - 1)}
  onNextPage={() => setPage(p => p + 1)}
  onPageChange={setPage}
/>
```

## State Used
None — fully controlled via props.

## Related Components
- logs/LogsTable.tsx — table this paginates
- ui/tables/Pagination.tsx — generic table pagination variant