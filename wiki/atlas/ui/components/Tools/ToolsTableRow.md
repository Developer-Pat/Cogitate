---
title: ToolsTableRow
type: atlas-component
path: frontend/src/components/Tools/ToolsTableRow.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# ToolsTableRow

**Path**: `frontend/src/components/Tools/ToolsTableRow.tsx`
**Last Updated**: 2026-12-02

## Purpose

One tool as a `<tr>`: checkbox, tool (name + description + tags), Type, Capability, Status,
**Access**, and the row's action menu.

Column by column:

- **Checkbox** — disabled for a built-in, with the reason in a `tooltip tooltip-right`
  ("Built-in tools cannot be deleted"); otherwise "Select for bulk actions". A built-in is refused
  here as well as at the service, so the bulk delete can never include one.
- **Tool** — the name, the description truncated at `max-w-[24rem]` (384px, measured), and the first **three** tags as
  `TagBadge`s with "+N more" when there are more.
- **Type** — `badge badge-ghost`, or an em dash.
- **Capability** — `badge badge-outline font-mono`, or an em dash.
- **Status** — `Active` (`badge-success badge-outline`) or `Inactive` (`badge-ghost`), from `is_active`.
- **Access** — the registry tier, derived HERE from a local `KEYED_CAPABILITIES` set that mirrors
  `capabilities.py`: `Keyed` (`badge-warning`, tip "requires a grant to execute") for the admin/write
  family (`file-write`, `db-write`, `clipboard-io`, `agent-admin`, `workflow-admin`,
  `provider-admin`, `macro-admin`, `doc-admin`, `todo-mgmt`), otherwise `GRAS` (`badge-success`, tip
  "safe to execute without grants"). A tool with no capability shows an em dash.
- **Actions** — `ToolsTableActions`.

There is **no permission badge** in this row; permissions are reached through the action menu.

## Props Interface

```typescript
interface ToolsTableRowProps {
  tool: Tool
  isSelected: boolean
  onSelect: () => void
  onDuplicate: () => void
  onDelete: (toolId: string) => Promise<void>
  isLoading: boolean
}
```

Stateless: selection, the delete and the duplication all belong to the page.

## Related

- `frontend/src/components/Tools/ToolsTable.tsx` — owner
- `frontend/src/components/Tools/ToolsTableActions.tsx` — the row's menu
- `frontend/src/components/Tools/TagBadge.tsx` — the tag chips
- `backend/app/domain/tools/capabilities.py` — the keyed/GRAS list this file mirrors
