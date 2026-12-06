// import React from 'react'
import SortableTh from '@/components/ui/tables/SortableTh'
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
  const sortHeader = (column: SortColumn, label: string, className = '') => (
    <SortableTh
      className={className}
      active={sortColumn === column}
      direction={sortDirection}
      onSort={() => onSort(column)}
    >
      {label}
    </SortableTh>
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
