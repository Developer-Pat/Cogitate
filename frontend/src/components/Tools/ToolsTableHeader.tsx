// import React from 'react'
import type { SortColumn, SortDirection } from './ToolsTable'

interface ToolsTableHeaderProps {
  sortColumn: SortColumn
  sortDirection: SortDirection
  allSelected: boolean
  onSort: (column: SortColumn) => void
  onSelectAll: () => void
}

export default function ToolsTableHeader({
  sortColumn,
  sortDirection,
  allSelected,
  onSort,
  onSelectAll
}: ToolsTableHeaderProps) {
  const renderSortIcon = (column: SortColumn) => {
    if (sortColumn !== column) {
      return <span className="text-xs text-readout">↕</span>
    }
    return <span className="text-xs">{sortDirection === 'asc' ? '↑' : '↓'}</span>
  }

  const sortHeader = (column: SortColumn, label: string, className = '') => (
    <th
      className={className}
      aria-sort={
        sortColumn === column
          ? sortDirection === 'asc'
            ? 'ascending'
            : 'descending'
          : 'none'
      }
    >
      <button
        type="button"
        onClick={() => onSort(column)}
        className="flex w-full items-center gap-2 text-left hover:text-primary transition-colors"
      >
        {label}
        {renderSortIcon(column)}
      </button>
    </th>
  )

  return (
    <tr>
      {/* Select All Checkbox */}
      <th className="w-12">
        <label className="flex items-center justify-center cursor-pointer">
          <input
            type="checkbox"
            checked={allSelected}
            onChange={onSelectAll}
            className="checkbox checkbox-sm checkbox-primary"
          />
        </label>
      </th>

      {/* Name Column */}
      {sortHeader('name', 'Name')}

      {/* Type Column */}
      {sortHeader('type', 'Type')}

      {/* Capability Column (Phase A) */}
      {sortHeader('capability', 'Capability')}

      {/* Status Column */}
      {sortHeader('status', 'Status')}

      {/* Access Column — the tool's registry tier (keyed vs GRAS) */}
      <th>
        <div className="flex items-center gap-2">
          Access
        </div>
      </th>

      {/* Actions Column */}
      <th className="w-20">Actions</th>
    </tr>
  )
}
