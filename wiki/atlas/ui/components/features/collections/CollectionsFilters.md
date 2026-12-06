---
title: CollectionsFilters
type: atlas-component
path: frontend/src/components/features/collections/CollectionsFilters.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# CollectionsFilters

**Path**: `frontend/src/components/features/collections/CollectionsFilters.tsx`
**Last Updated**: 2026-12-06

## Purpose
Collections filter bar — the entity-type dropdown (None (Select a type) / All Types / Tools / Providers / Macro Sets / Templates), a search input with a clear ✕, and the sort select (Name / Item Count / Newest First / Recently Updated). Fully controlled.

Every control carries `data-tip` with the `tooltip` class, so the tips render; the clear ✕ appears only when there is a query. The type select's handler casts its value `as EntityType | 'all'`, so `'none'` is not in the type it hands back.

## Props Interface
```typescript
type SortOption = 'name' | 'itemCount' | 'createdAt' | 'updatedAt'

interface CollectionsFiltersProps {
  filterType: EntityType | 'all' | 'none'
  onFilterTypeChange: (type: EntityType | 'all' | 'none') => void
  searchQuery: string
  onSearchQueryChange: (query: string) => void
  sortOption: SortOption
  onSortOptionChange: (option: SortOption) => void
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| EntityType | mocks/collectionsData | Type union for dropdown options |

## Usage Example
```tsx
<CollectionsFilters filterType={ft} onFilterTypeChange={setFt} searchQuery={q} onSearchQueryChange={setQ} sortOption={s} onSortOptionChange={setS} />
```

## State Used
None — fully controlled.

## Related Components
- features/collections/EmptyState.tsx — empty results state
- features/collections/CollectionsHeader.tsx — page header