---
title: TeamsTable
type: atlas-component
path: frontend/src/components/Teams/TeamsTable.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# TeamsTable

**Path**: `frontend/src/components/Teams/TeamsTable.tsx`

## Purpose

Teams listing table — one row per team. A team is a `Collection` with **`entity_type: 'agent'`**
(`'team'` is not in `CollectionEntityType`; the backend's teams router forces `'agent'` on create), and
this table renders whatever list the page hands it.
Clicking anywhere on the row opens the team; the action cell stops propagation so its buttons do not
double-fire the open.

## The columns, as rendered

| Column | Cell |
| --- | --- |
| (icon, `w-10`) | `team.icon`, `text-2xl` |
| Name | `team.name`, `font-medium` |
| Description | `team.description`, or a `—` when empty (`text-readout`) |
| Members (`w-24`) | `team.item_count` as a `badge badge-ghost badge-sm` |
| Updated (`w-24`) | `team.updated_at` as a local date (`toLocaleDateString`) |
| Actions (`w-40`, right-aligned) | **Open** (text), then **Edit** and **Delete** (icon-only) |

The three actions carry `data-tip` ("Open" / "Edit" / "Delete") with the `tooltip` class, so those tips
render — Edit and Delete are glyphs, so the tip is the only name they have. The table is
`table table-zebra w-full` inside a bordered `overflow-x-auto` wrapper.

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
| --- | --- | --- |
| `Collection` (`@/types/collections`) | Type | Team-as-collection data |

## Usage Example

```tsx
<TeamsTable teams={teams} onOpen={open} onEdit={edit} onDelete={del} />
```

## State Used

None — stateless.

## Related Components

- `frontend/src/pages/TeamsManagement.tsx` — owner page
- `frontend/src/pages/TeamDetail.tsx` — detail page opened via `onOpen`
