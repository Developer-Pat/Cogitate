---
title: Pagination
type: atlas-component
path: frontend/src/components/ui/tables/Pagination.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# Pagination

**Path**: `frontend/src/components/ui/tables/Pagination.tsx`

## Purpose

`Pagination` is a controlled pagination control bar for data tables. It renders a page-size selector, an item-count summary ("Showing X to Y of Z items"), Previous/Next buttons, numbered page buttons with ellipsis collapsing for large page counts, and an optional "Go to" quick-jumper input. It is fully controlled — the parent supplies `currentPage`, `totalPages`, and change callbacks — and is styled with DaisyUI/Tailwind tokens (light/dark aware).

The file also exports the `usePagination` hook, a small stateful helper for **server-side pagination**. It tracks `currentPage` and `pageSize` in local state, derives `totalPages` from an optional `totalItems` prop, and returns change handlers plus a `getOffset()` helper for computing server query offsets (`(page - 1) * pageSize`). Changing the page size resets the page to 1.

## Props Interface

```typescript
export interface PaginationProps {
  currentPage: number;
  totalPages: number;
  totalItems?: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  onPageSizeChange?: (size: number) => void;
  className?: string;
  showPageSizeOptions?: boolean;
  pageSizeOptions?: number[];
  showTotalItems?: boolean;
  showQuickJumper?: boolean;
}

// Server-side pagination hook
export interface UsePaginationProps {
  initialPage?: number;
  initialPageSize?: number;
  totalItems?: number;
}
```

Default prop values: `className = ''`, `showPageSizeOptions = true`, `pageSizeOptions = [10, 25, 50, 100]`, `showTotalItems = true`, `showQuickJumper = false`; hook defaults: `initialPage = 1`, `initialPageSize = 10`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `React` | import | JSX rendering; `useState` in `usePagination`; `React.ChangeEvent<HTMLSelectElement>` typing |

No external libraries, stores, or services are used — the component is self-contained.

**Markup notes that matter when reading the rendered bar:** every button carries a short tip
(`data-tip` with the DaisyUI `tooltip tooltip-top` class), the numbered buttons carry `aria-label`
and `aria-current="page"` on the active one, and the page-size `<select>` is labelled through
`React.useId()` — two instances on one page keep distinct ids. The page-size control renders only when
`onPageSizeChange` is supplied as well as `showPageSizeOptions`; the quick-jumper's number input is
the one control in the bar with neither a tip nor an `aria-label`.

## Usage Example

```tsx
import { Pagination, usePagination } from '../../../components/ui/tables/Pagination';

function ServerPaginatedTable() {
  const { currentPage, pageSize, totalPages, onPageChange, onPageSizeChange, getOffset } =
    usePagination({ initialPage: 1, initialPageSize: 25, totalItems: 247 });

  // Pass getOffset() to the server query, e.g. fetchItems({ offset: getOffset(), limit: pageSize })

  return (
    <Pagination
      currentPage={currentPage}
      totalPages={totalPages}
      totalItems={247}
      pageSize={pageSize}
      onPageChange={onPageChange}
      onPageSizeChange={onPageSizeChange}
      showQuickJumper
    />
  );
}
```

## State Used

All table state is **controlled** from the parent via props (`currentPage`, `pageSize`, `totalPages`, callbacks) — the `Pagination` component itself holds no state.

The `usePagination` hook owns two pieces of local state:

- `currentPage` — initialized from `initialPage` (default `1`)
- `pageSize` — initialized from `initialPageSize` (default `10`)

Derived values: `totalPages = totalItems ? Math.ceil(totalItems / pageSize) : 0`, and `getOffset() = (currentPage - 1) * pageSize`. `handlePageSizeChange` resets `currentPage` to 1 when the page size changes.

## Related Components

- `frontend/src/components/features/providers/ModelBrowser/ModelTable.tsx` — the only consumer of
  `Pagination`.

> Note: `usePagination` has no consumer in the codebase — it is available for server-side pagination
> use cases. Of the four sibling table primitives once planned for this directory (`DataTable`,
> `TableActions`, `TableFilters`, `SortableHeader`), only the sortable header exists, as
> [[atlas/ui/components/ui/tables/SortableTh|SortableTh]]; the other three are not in the tree.
