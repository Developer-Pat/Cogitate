import SortableTh from '@/components/ui/tables/SortableTh'
import type { SortColumn, SortDirection } from './WorkflowTemplateTable'

interface Props {
  sortColumn: SortColumn
  sortDirection: SortDirection
  onSort: (column: SortColumn) => void
}

const COLUMNS: { key: SortColumn; label: string }[] = [
  { key: 'name', label: 'Name' },
  { key: 'category', label: 'Category' },
  { key: 'workflow_type', label: 'Type' },
  { key: 'version', label: 'Version' },
  { key: 'tags', label: 'Tags' },
  { key: 'updated_at', label: 'Updated' },
]

export default function WorkflowTemplateTableHeader({ sortColumn, sortDirection, onSort }: Props) {
  return (
    <tr>
      {COLUMNS.map(col => (
        <SortableTh
          key={col.key}
          className="hover:bg-base-300"
          active={sortColumn === col.key}
          direction={sortDirection}
          onSort={() => onSort(col.key)}
        >
          {col.label}
        </SortableTh>
      ))}
      <th className="w-32">Actions</th>
    </tr>
  )
}
