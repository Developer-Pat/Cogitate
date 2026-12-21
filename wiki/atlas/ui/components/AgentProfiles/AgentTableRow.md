---
title: AgentTableRow
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentTableRow.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/component, domain/atlas-ui]
---
# AgentTableRow

**Path**: `frontend/src/components/AgentProfiles/AgentTableRow.tsx`
**Last Updated**: 2026-12-07

## Purpose
One agent row: the bulk-select checkbox, the agent cell (thumbnail or 👤, name, description as a hover tip), the status cell, and the row's actions.

## Props Interface
```typescript
interface AgentTableRowProps {
  profile: Profile
  isSelected: boolean        // the bulk-delete checkbox
  isRowSelected: boolean     // the row's own highlight
  onSelect: () => void       // toggles the checkbox
  onSelectProfile: () => void // opens the profile (the agent cell is a button)
  onDuplicate: () => void
  isLoading: boolean
  onManageTools?: (agentId: string) => void
  onDelete?: (profileId: string) => Promise<Record<string, unknown> | null>  // the page's delete; the row menu's Delete opens the shared confirm
}
```

## Behaviour

- **Agent cell** — a button carrying a 40×40 thumbnail (`profile.image_url`) or a 👤 placeholder (the `InstanceBadge` number on its corner when the name carries a clone marker), the truncated name, and the description as a **DaisyUI tooltip** (`data-tip`, `before:max-w-[20rem]`, `z-50` to clear the sticky header). The description is a tip rather than a line so the row stays narrow enough for Actions.
- **Status cell** — `badge badge-success badge-outline` **Active** when `profile.is_active` is not
  false, `badge badge-neutral badge-outline` **Inactive** when it is. The flag rides through
  `ProfileService.convertToProfile` from the agent row's `is_active`.
- **Actions** — `AgentTableActions` in the last cell, handed `onDelete` so the menu can delete this row.

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `Profile` (`@/services/domain/ProfileService`) | Type | Row data (`name`, `description`, `image_url`, `id`) |
| `AgentTableActions` (`./AgentTableActions`) | Child | The kebab menu |

## Usage Example
```tsx
<AgentTableRow profile={p} isSelected={sel} isRowSelected={rowSel} onSelect={toggle} onSelectProfile={open} onDuplicate={dupe} isLoading={false} onManageTools={manage} />
```

## State Used
None — stateless; hover styling is pure CSS.

## Related Components
- `frontend/src/components/AgentProfiles/AgentTable.tsx` — owner
- `frontend/src/components/AgentProfiles/AgentTableActions.tsx` — action menu
