---
title: CollectionCard
type: atlas-component
path: frontend/src/components/features/collections/CollectionCard.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# CollectionCard

**Path**: `frontend/src/components/features/collections/CollectionCard.tsx`
**Last Updated**: 2026-12-02

## Purpose
One collection, in grid or list form: icon, name, entity-type label (`agent` → Agents, `tool` → Tools, `provider` → Providers, `macro_set` → Macro Sets, `template` → Templates; anything else prints raw), `item_count`, the description, the owning agents (`owners`, toolkit view only — "Owned by …"), the grid's updated date, and Open/Edit/Delete.

The grid card's whole surface opens the collection; its three buttons stop propagation. Every action button carries `data-tip` and no `tooltip` class, so none of those tips render.

## Props Interface
```typescript
interface CollectionCardProps {
  collection: Collection   // from types/collections
  viewMode: 'grid' | 'list'
  onOpen: () => void
  onEdit: () => void
  onDelete: () => void
  owners?: AgentOwnerSummary[]   // the agent_kits join — who owns this toolkit
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `Collection` (`@/types/collections`) | Type | Data shape |
| `AgentOwnerSummary` (`@/services/domain/AgentKitService`) | Type | The owning agents rendered as "Owned by …" |

## Usage Example
```tsx
<CollectionCard collection={c} viewMode={viewMode} onOpen={() => nav(c.id)} onEdit={...} onDelete={...} />
```

## State Used
None — stateless.

## Related Components
- features/collections/CollectionsSection.tsx — grid wrapper
- features/collections/CreateCollectionModal.tsx / EditCollectionModal.tsx — edit/create actions