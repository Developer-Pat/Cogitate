---
title: TeamToolsTab
type: atlas-component
path: frontend/src/components/Teams/TeamToolsTab.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# TeamToolsTab

**Path**: `frontend/src/components/Teams/TeamToolsTab.tsx`
**Last Updated**: 2026-12-02

## Purpose
The team's tools, split by how they arrived: **Direct Tools** (`source_type === 'direct'`) and **Tools from Toolboxes** (`source_type === 'toolbox'`), each a table of Tool / Priority / Status / Remove. Two entry points — **Add Tools** and **Add Toolboxes** — open the two modals.

## Props Interface
```typescript
interface TeamToolsTabProps {
  team: Team
  onAddTools: () => void
  onAddToolboxes: () => void
  onRemoveTool: (toolId: string, sourceType?: 'direct' | 'toolbox') => Promise<void>
}
```

## Behaviour
- Empty team (no tools at all) → 🧰 "No tools assigned yet" with both Add buttons as the CTA.
- Each group renders only when it has rows, headed with its count.
- A row shows the tool's `name` — falling back to `Tool <first 8 chars of tool_id>` when the joined tool is missing — its description, the `priority` badge, an Active/Inactive badge from `is_active`, and **Remove**, which calls `onRemoveTool(tool.tool_id, source_type)`.
- The description div is `truncate max-w-md`; in this Tailwind v4 setup `max-w-md` resolves to **16px**
  (the spacing namespace, not the container one), so the description renders as a sliver and its full
  text is unreachable.
- The tables are presentational (`ToolsTable` in the same file); every mutation is the parent's.
- Remove's `data-tip` carries the `tooltip` class, so the tip renders.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `Team`, `TeamTool` (`@/types/team_tools`) | Types | `team.tools` with `source_type`, `priority`, `is_active`, and the optional joined `tool` |

## Usage Example
```tsx
<TeamToolsTab team={team} onAddTools={openAddTools} onAddToolboxes={openAddToolboxes} onRemoveTool={remove} />
```

## State Used
None — fully controlled.

## Related Components
- `frontend/src/components/Teams/AddToolsModal.tsx` — the Add Tools flow
- `frontend/src/components/Teams/AddToolboxesModal.tsx` — the Add Toolboxes flow
- `frontend/src/pages/TeamDetail.tsx` — the tab host; owns the modals and the mutations
