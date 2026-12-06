import SortableTh from '@/components/ui/tables/SortableTh'
import type { SortColumn, SortDirection } from './WorkflowTable'

interface WorkflowTableHeaderProps {
  sortColumn: SortColumn
  sortDirection: SortDirection
  onSort: (column: SortColumn) => void
}

export default function WorkflowTableHeader({
  sortColumn,
  sortDirection,
  onSort
}: WorkflowTableHeaderProps) {
  return (
    <tr>
      {/* Name Column */}
      <SortableTh
        className="hover:bg-base-300 transition-colors"
        active={sortColumn === 'name'}
        direction={sortDirection}
        onSort={() => onSort('name')}
      >
        Name
      </SortableTh>

      {/* Description Column */}
      <th className="hidden lg:table-cell">
        Description
      </th>

      {/* Workflow Count Column */}
      <SortableTh
        className="hover:bg-base-300 transition-colors"
        active={sortColumn === 'workflow_count'}
        direction={sortDirection}
        onSort={() => onSort('workflow_count')}
      >
        Workflows
      </SortableTh>

      {/* Tags Column */}
      <th className="hidden md:table-cell">
        Tags
      </th>

      {/* Updated At Column */}
      <SortableTh
        className="hover:bg-base-300 transition-colors hidden xl:table-cell"
        active={sortColumn === 'updated_at'}
        direction={sortDirection}
        onSort={() => onSort('updated_at')}
      >
        Updated
      </SortableTh>

      {/* Actions Column */}
      <th className="w-24">Actions</th>
    </tr>
  )
}
