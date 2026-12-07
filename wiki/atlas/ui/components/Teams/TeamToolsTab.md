---
title: TeamToolsTab
type: atlas-component
path: frontend/src/components/Teams/TeamToolsTab.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---
# TeamToolsTab

**Path**: `frontend/src/components/Teams/TeamToolsTab.tsx`
**Last Updated**: 2026-12-07

## Purpose
The team's tools, split by how they arrived: **Direct Tools** (`source_type === 'direct'`) as one table, and the **toolbox** rows grouped by the toolkit that brought them (`source_id`) — one entry per toolkit, headed with its resolved name, its tool count and a **Remove toolkit** action, then a Tool / Priority / Status / Remove table. Two entry points — **Add Tools** and **Add Toolboxes** — open the two modals.

## Props Interface
```typescript
interface TeamToolsTabProps {
  team: Team
  onAddTools: () => void
  onAddToolboxes: () => void
  onRemoveTool: (toolId: string, sourceType?: 'direct' | 'toolbox') => Promise<void>
  onRemoveToolbox: (collectionId: string) => Promise<void>
}
```

## Behaviour
- Empty team (no tools at all) → 🧰 "No tools assigned yet" with both Add buttons as the CTA.
- Each group renders only when it has rows: the direct table under its count, and each toolkit under `Toolkits (N toolkits · M tools)` followed by one bordered block per toolkit.
- A toolkit block resolves its name through `collectionsService.getCollection(sourceId)` (falling back to `Toolkit <first 8 chars>`), shows the tool count, and carries **Remove toolkit**, which calls `onRemoveToolbox(sourceId)` and disables itself while the removal is in flight.
- A row shows the tool's `name` — falling back to `Tool <first 8 chars of tool_id>` when the joined tool is missing — its description, the `priority` badge, an Active/Inactive badge from `is_active`, and **Remove**, which calls `onRemoveTool(tool.tool_id, source_type)`.
- The description div is `truncate max-w-[24rem]` (384px) — an arbitrary value, because a named
  `max-w-*` key resolves against this project's spacing namespace (`max-w-md` is 16px), not a
  content width.
- The tables are presentational (`ToolsTable` in the same file); every mutation is the parent's.
- Remove's `data-tip` carries the `tooltip` class, so the tip renders.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `Team`, `TeamTool` (`@/types/team_tools`) | Types | `team.tools` with `source_type`, `source_id`, `priority`, `is_active`, and the optional joined `tool` |
| `collectionsService` (`@/services/domain/CollectionsService`) | Domain service | resolves a toolkit id to its name in each toolbox group |

## Usage Example
```tsx
<TeamToolsTab
  team={team}
  onAddTools={openAddTools}
  onAddToolboxes={openAddToolboxes}
  onRemoveTool={remove}
  onRemoveToolbox={removeToolkit}
/>
```

## State Used
The tab itself is fully controlled. `ToolboxGroup` holds only its display state: the resolved `name` and a `removing` in-flight guard.

## Related Components
- `frontend/src/components/Teams/AddToolsModal.tsx` — the Add Tools flow
- `frontend/src/components/Teams/AddToolboxesModal.tsx` — the Add Toolboxes flow
- `frontend/src/pages/TeamDetail.tsx` — the tab host; owns the modals and the mutations
