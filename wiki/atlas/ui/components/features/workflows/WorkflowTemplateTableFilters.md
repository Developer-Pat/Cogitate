---
title: WorkflowTemplateTableFilters
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTemplateTableFilters.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTemplateTableFilters

**Path**: `frontend/src/components/features/workflows/WorkflowTemplateTableFilters.tsx`
**Last Updated**: 2026-12-01

## Purpose

The template table's filter bar. A search input (placeholder "Search by name, description, or tag...", named `Search templates`) and a Clear button that appears only while a filter is active; below it, a Category dropdown ("All Categories" plus the distinct categories, named `Filter by category`), a Type dropdown ("All Types" plus the distinct types, `Filter by type`), a "+ Tag" dropdown (`Add a tag filter`) that appends an unused tag to the active set, and the active tags as removable ✕ badges, each button named and tipped `Remove <tag> filter`. Every select carries the same sentence as its `data-tip`, since its current value ("All Categories") reads as a label but is not one. Tag matching is the table's OR test.

## Props Interface

```typescript
interface Props {
  searchQuery: string
  categories: string[]
  types: string[]
  tags: string[]
  filterTags: string[]
  filterCategory: string
  filterType: string
  onSearch: (query: string) => void
  onCategoryFilter: (category: string) => void
  onTypeFilter: (type: string) => void
  onFilterTagsChange: (tags: string[]) => void
  onClear: () => void
  hasActiveFilters: boolean
}
```

## Dependencies

None — controlled JSX.

## Usage Example

```tsx
<WorkflowTemplateTableFilters
  searchQuery={state.searchQuery}
  categories={categories}
  types={types}
  tags={tags}
  filterTags={filterTags}
  filterCategory={state.filterCategory}
  filterType={state.filterType}
  onSearch={handleSearch}
  onCategoryFilter={handleCategoryFilter}
  onTypeFilter={handleTypeFilter}
  onFilterTagsChange={onFilterTagsChange}
  onClear={clearFilters}
  hasActiveFilters={hasActiveFilters}
/>
```

## State Used

None — fully controlled.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx` — owner; holds the state and applies the filters.
- `frontend/src/components/features/workflows/WorkflowTableFilters.tsx` — the list-table variant (search plus a tag dropdown).
