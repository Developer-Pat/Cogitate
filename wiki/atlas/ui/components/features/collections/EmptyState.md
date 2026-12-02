---
title: EmptyState (collections)
type: atlas-component
path: frontend/src/components/features/collections/EmptyState.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# EmptyState (collections)

**Path**: `frontend/src/components/features/collections/EmptyState.tsx`
**Last Updated**: 2026-12-02

## Purpose
Three empty states for the collections page, told apart by the query and the filter: a **search** state (🔍 "No collections found" — "Try adjusting your search or filters", no button), a **team** state (👥 "No teams yet" + "Create Your First Team"), and the general state (📁 "No collections yet" with copy keyed to the filter, "all" reading "any type", + "Create Your First Collection").

The `EntityType` union is imported from `@/mocks/collectionsData` — a production component typed by the mock data module.

## Props Interface
```typescript
interface EmptyStateProps {
  filterType: EntityType | 'all' | 'team'
  searchQuery: string
  onCreate: () => void
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| EntityType | mocks/collectionsData | Type union |

## Usage Example
```tsx
{filtered.length === 0 && <EmptyState filterType={ft} searchQuery={q} onCreate={openCreate} />}
```

## State Used
None — stateless.

## Related Components
- features/collections/CollectionsFilters.tsx — filters that lead to empty state
- pages/CollectionsManagement.tsx — owner