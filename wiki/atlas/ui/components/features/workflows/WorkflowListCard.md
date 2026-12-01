---
title: WorkflowListCard
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowListCard.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# WorkflowListCard

**Path**: `frontend/src/components/features/workflows/WorkflowListCard.tsx`
**Last Updated**: 2026-12-01

## Purpose

The card view of one workflow list. The header shows the name, a Default badge when `is_default` is set, a workflow-count badge, and the description clamped to two lines ("No description" when empty). The body shows up to five tag badges with a `+N more` overflow and a two-cell stats grid (workflow count, updated date). Edit and Delete buttons stop propagation so they do not select the card; both are visible, not hover-revealed. The footer repeats updated and created dates.

Clicking anywhere else on the card selects the list through `onSelect`.

## Props Interface

```typescript
interface WorkflowListCardProps {
  list: WorkflowList
  onSelect: (list: WorkflowList) => void
  onEdit: (list: WorkflowList) => void
  onDelete: (list: WorkflowList) => void
  isSelected?: boolean
  className?: string
}
```

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `WorkflowList` | Type | Data shape |

## Usage Example

```tsx
<WorkflowListCard
  list={list}
  onSelect={setSelected}
  onEdit={openEditor}
  onDelete={removeList}
  isSelected={list.id === selected?.id}
/>
```

## State Used

None — stateless.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTable.tsx` — table view of the same data.
- `frontend/src/components/features/workflows/WorkflowListEditor.tsx` — the edit action's target.
- `frontend/src/components/features/workflows/WorkflowListPreview.tsx` — read-only modal for a list.
