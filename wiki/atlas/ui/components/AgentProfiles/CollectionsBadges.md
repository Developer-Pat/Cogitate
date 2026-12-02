---
title: CollectionsBadges
type: atlas-component
path: frontend/src/components/AgentProfiles/CollectionsBadges.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# CollectionsBadges

**Path**: `frontend/src/components/AgentProfiles/CollectionsBadges.tsx`
**Last Updated**: 2026-12-02

## Purpose
A compact row of **icon-only** badges for the collections that contain this agent, plus a `+N` overflow chip past three. Renders `null` while loading and when the agent is in no collection.

Each badge carries the collection's `icon` and a `data-tip` with its name — but no `tooltip` class, so the tip has no DaisyUI element to render into.

## Props Interface
```typescript
interface Collection {
  id: string
  name: string
  icon: string
  item_count: number
}

// Component prop
{ profileId: string }
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `collectionsService.findCollectionsContainingEntity('agent', profileId)` | Service (`@/services/domain/CollectionsService`) | Membership fetch; a failure logs to `console.error` and renders no badges |

## Usage Example
```tsx
<CollectionsBadges profileId={agent.id} />
```

## State Used
`collections` and `loading`, refetched whenever `profileId` changes.

## Related Components
- `frontend/src/components/AgentProfiles/ProfileList.tsx` — the consumer (the card view's badge row)
- `frontend/src/components/AgentProfiles/CollectionsTab.tsx` — the full tab variant
