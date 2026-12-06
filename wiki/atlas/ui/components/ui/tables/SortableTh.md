---
title: SortableTh
type: atlas-component
path: frontend/src/components/ui/tables/SortableTh.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# SortableTh

**Path**: `frontend/src/components/ui/tables/SortableTh.tsx`

## Purpose

One sortable table header cell: a `<th>` carrying `aria-sort`, with a real `<button>` inside holding the
column's label and the sort glyph. The button is what makes sorting reachable — a header that puts
`onClick` on the `<th>` itself takes no focus, cannot be operated from the keyboard and announces no sort
state.

`aria-sort` sits on the **cell**, where assistive technology looks for it, and `'none'` is stated
explicitly, so an inactive sortable column is distinguishable from a column that cannot sort at all. An
unsortable column is a plain `<th>` — this component is not used for it.

The idle glyph (`↕`) is always drawn, faint (`text-readout`), and the active column shows `↑` or `↓`.
A glyph that appears only on hover is invisible to the keyboard and to anyone who does not happen to
point at the cell.

## Props Interface

```typescript
export interface SortableThProps {
  active: boolean                       // whether THIS column is the active sort
  direction: 'asc' | 'desc'             // read only when active
  onSort: () => void                    // click, or Enter/Space — a button gets both
  className?: string                    // the caller's <th> classes (width, responsive hiding, hover)
  children: React.ReactNode             // the column label
}
```

## Markup

```tsx
<th aria-sort={active ? (direction === 'asc' ? 'ascending' : 'descending') : 'none'} className={className}>
  <button type="button" onClick={onSort} className="flex w-full items-center gap-2 text-left transition-colors hover:text-primary">
    {children}
    {active ? <span className="text-xs">{direction === 'asc' ? '↑' : '↓'}</span>
            : <span className="text-xs text-readout">↕</span>}
  </button>
</th>
```

The caller owns the `<th>` classes because the three tables hide and size their columns differently
(`hidden xl:table-cell` on the workflow list table's Updated column, `w-24` on Actions); the component
owns the button, the state and the glyph.

## Dependencies

None — `react` for the `FC` typing only.

## Usage Example

```tsx
<tr>
  <SortableTh
    className="hover:bg-base-300 transition-colors"
    active={sortColumn === 'name'}
    direction={sortDirection}
    onSort={() => onSort('name')}
  >
    Name
  </SortableTh>
  <th className="hidden lg:table-cell">Description</th>
</tr>
```

## State Used

None — controlled. `active` and `direction` come from the table's own sort state.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTableHeader.tsx` — Name, Workflows, Updated.
- `frontend/src/components/features/workflows/WorkflowTemplateTableHeader.tsx` — six sortable columns.
- `frontend/src/components/Tools/ToolsTableHeader.tsx` — Name, Type, Capability, Status.
- `frontend/src/components/ui/tables/Pagination.tsx` — the other primitive in this directory.
