---
title: WorkflowTemplateTable
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTemplateTable.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTemplateTable

**Path**: `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx`
**Last Updated**: 2026-12-06

## Purpose

The workflow-templates table. All filtering, sorting and paging are client-side:

- **Search** — name, description or any tag (case-insensitive substring).
- **Category** — exact match; the dropdown's options are the distinct categories in the current list.
- **Type** — exact match on `workflowType` with a `simple` default; options are the distinct values.
- **Tag filter** — a template survives when it carries **any** of the selected tags (OR).
- **Sort** — name, category, type, version, updated (falling back to created) or tag count.
- **Pagination** — 25 a page; a new search, category, type or tag filter returns to page 1.

Empty states are separate: "No templates yet" for an empty source list, "No templates match your filters" otherwise. A monitor template (id `rss-monitor` or `market-watch`, or carrying the `monitor` tag) gets the Reset action; other rows do not.

## Props Interface

```typescript
interface WorkflowTemplateTableProps {
  templates: WorkflowTemplate[]
  selectedTemplateId?: string
  onSelect: (template: WorkflowTemplate) => void
  onEdit: (template: WorkflowTemplate) => void
  onExecute: (templateId: string) => void
  onReset?: (templateId: string) => void
  onDelete?: (template: WorkflowTemplate) => Promise<void>
  isLoading?: boolean
  tags?: string[]
  filterTags?: string[]
  onFilterTagsChange?: (tags: string[]) => void
}

export type SortColumn = 'name' | 'category' | 'workflow_type' | 'version' | 'updated_at' | 'tags'
export type SortDirection = 'asc' | 'desc'
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `WorkflowTemplateTableFilters` | Component (sibling) | Search, category, type and tag controls |
| `WorkflowTemplateTableHeader` | Component (sibling) | Sortable header |
| `WorkflowTemplateTableRow` | Component (sibling) | One template row |
| `WorkflowTablePagination` | Component (sibling) | Page controls |
| `WorkflowTemplate` | Type | Data shape |

## Usage Example

```tsx
<WorkflowTemplateTable
  templates={templates}
  selectedTemplateId={selected?.id}
  onSelect={setSelected}
  onEdit={openEditor}
  onExecute={run}
  onReset={resetMonitor}
  onDelete={removeTemplate}
  tags={tagNames}
  filterTags={ft}
  onFilterTagsChange={setFt}
/>
```

## State Used

One state object: `sortColumn` (`name`), `sortDirection` (`asc`), `searchQuery` (`''`), `filterCategory` (`''`), `filterType` (`''`), `currentPage` (1), `pageSize` (25). Categories, types and the filtered/sorted and paged lists are memoized derivations.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTemplateTableFilters.tsx`
- `frontend/src/components/features/workflows/WorkflowTemplateTableHeader.tsx`
- `frontend/src/components/features/workflows/WorkflowTemplateTableRow.tsx`
- `frontend/src/components/features/workflows/WorkflowTablePagination.tsx` — shared footer
- `frontend/src/pages/WorkflowTemplates.tsx` — page wiring; its tag list is normalized from the backend's objects
