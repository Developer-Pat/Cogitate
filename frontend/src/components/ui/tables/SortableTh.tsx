/**
 * SortableTh — a sortable table header cell.
 *
 * A `<th aria-sort>` with a real `<button>` inside it. The button is what makes sorting reachable:
 * a header that carries `onClick` on the `<th>` itself is not focusable, cannot be operated from the
 * keyboard and announces no sort state. `aria-sort` sits on the CELL (that is where assistive
 * technology looks for it) and `'none'` is stated explicitly, so an inactive sortable column is
 * distinguishable from an unsortable one.
 *
 * The idle glyph (↕) is ALWAYS drawn, faint — never revealed on hover. A sort affordance that exists
 * only while the pointer is over the cell is invisible to the keyboard and to anyone who does not
 * happen to hover it.
 *
 * Callers own the `<th>` classes (`className`) and the label (`children`); this component owns the
 * button, the state and the glyph.
 */
import React from 'react'

export interface SortableThProps {
  /** Whether THIS column is the active sort. */
  active: boolean
  /** The table's current direction; read only when `active`. */
  direction: 'asc' | 'desc'
  /** Called on click or Enter/Space — a `<button>` gets both for free. */
  onSort: () => void
  /** Extra classes for the `<th>` (widths, responsive hiding, hover background). */
  className?: string
  /** The column's label. */
  children: React.ReactNode
}

const SortableTh: React.FC<SortableThProps> = ({
  active,
  direction,
  onSort,
  className = '',
  children,
}) => (
  <th
    className={className}
    aria-sort={active ? (direction === 'asc' ? 'ascending' : 'descending') : 'none'}
  >
    <button
      type="button"
      onClick={onSort}
      className="flex w-full items-center gap-2 text-left transition-colors hover:text-primary"
    >
      {children}
      {active ? (
        <span className="text-xs">{direction === 'asc' ? '↑' : '↓'}</span>
      ) : (
        <span className="text-xs text-readout">↕</span>
      )}
    </button>
  </th>
)

export default SortableTh
