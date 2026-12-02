---
title: TeamsTable
type: atlas-component
path: frontend/src/components/Teams/TeamsTable.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# TeamsTable

**Path**: `frontend/src/components/Teams/TeamsTable.tsx`
**Last Updated**: 2026-12-02

## Purpose
Teams listing table — one row per team (a Collection with `entity_type: 'team'`): icon, name, description, member count, updated date, and Open/Edit/Delete actions. Clicking anywhere on the row opens the team; the action cell stops propagation so its buttons do not double-fire the open.

The action buttons carry `data-tip` but no `tooltip` class, so those tips never render.

## Props Interface
```typescript
interface TeamsTableProps {
  teams: Collection[]
  onOpen: (id: string) => void
  onEdit: (team: Collection) => void
  onDelete: (team: Collection) => void
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| Collection | types/collections | Team-as-collection data |

## Usage Example
```tsx
<TeamsTable teams={teams} onOpen={open} onEdit={edit} onDelete={del} />
```

## State Used
None — stateless.

## Related Components
- pages/TeamsManagement.tsx — owner page
- pages/TeamDetail.tsx — detail page opened via onOpen