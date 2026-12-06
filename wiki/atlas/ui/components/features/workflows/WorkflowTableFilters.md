---
title: WorkflowTableFilters
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTableFilters.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTableFilters

**Path**: `frontend/src/components/features/workflows/WorkflowTableFilters.tsx`
**Last Updated**: 2026-12-06

## Purpose

The workflow table's filter bar: a search input with a magnifier icon (placeholder names the search, `aria-label` is `Search workflow lists`), a Tags dropdown whose checkbox list toggles each tag and whose trigger carries a count badge while filters are active, and a Clear filters button that appears only when a search or a tag is set. The Tags dropdown renders only when the parent passes a non-empty `tags` list. Selecting a tag appends or removes it from the list, and the change returns the table to page 1; the OR matching itself happens in the table.

## Props Interface

```typescript
interface WorkflowTableFiltersProps {
  searchQuery: string
  tags: string[]
  filterTags: string[]
  onSearch: (query: string) => void
  onFilterTagsChange: (tags: string[]) => void
}
```

## Dependencies

None — controlled JSX over daisyUI primitives.

## Usage Example

```tsx
<WorkflowTableFilters
  searchQuery={state.searchQuery}
  tags={tags}
  filterTags={filterTags}
  onSearch={handleSearch}
  onFilterTagsChange={onFilterTagsChange}
/>
```

## State Used

None — fully controlled.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTable.tsx` — owner; holds the state and applies the filters.
- `frontend/src/components/features/workflows/WorkflowTemplateTableFilters.tsx` — template variant with category and type dropdowns.
