---
title: SessionListItem
type: atlas-component
path: frontend/src/components/features/agentInteraction/SessionListItem.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# SessionListItem

**Path**: `frontend/src/components/features/agentInteraction/SessionListItem.tsx`
**Last Updated**: 2026-12-02

## Purpose
One session row: the truncated title with its full-title hover, the eye/rename/⋮ action cluster, the inline rename editor, the bulk-select checkbox, and the delete-confirm dialog.

## Props Interface
```typescript
interface SessionListItemProps {
  session: ConversationSession
  isActive: boolean
  isRenaming: boolean
  renameValue: string
  onSelect: () => void
  onDelete: () => void
  onRenameStart: () => void
  onRenameSave: () => void
  onRenameCancel: () => void
  onRenameChange: (value: string) => void
  onSmartRename?: () => void          // the sparkle button; falls back to onRenameStart
  requireDeleteConfirm?: boolean      // default true
  isLoading?: boolean                 // default false
  isBulkDeleteMode?: boolean          // default false
  isSelected?: boolean                // default false
  onToggleSelect?: () => void
}
```

## Behavior

- **Title** — `getTruncatedSessionTitle(session.title, 28)`; the hover tip is `PortalTooltip`-rendered with the FULL title (a DaisyUI `::before` is clipped by the panel's scroll ancestors — see [[dev-notes/frontend/tooltip-clipping|Tooltip clipping]]).
- **Eye** — an info toast: the full title, `Agent: <agentId | Exa>`, `Messages:` from the API's `message_count` (falling back to the loaded array), `Updated:` localised, plus a "Go to Sessions page" action linking `/sessions?session=<id>`.
- **Rename (sparkle)** — `onSmartRename` when supplied (a title generated from the session's conversation), else the inline editor. The editor focuses and selects its input on open; Enter saves, Escape cancels.
- **⋮ menu** — Edit name (the inline editor), Copy name (clipboard with an `execCommand` fallback, toasting the outcome), Delete. Delete goes through the confirm dialog when `requireDeleteConfirm`, otherwise deletes with a toast immediately.
- **Bulk mode** — click and the checkbox both toggle selection; the row indents to make room for the checkbox.
- **Loading** — a spinner overlay, the row dimmed and non-interactive.

## State Used
| State | Type | Purpose |
|---|---|---|
| `showRowMenu` | `boolean` | The ⋮ dropdown |
| `showDeleteConfirm` | `boolean` | Drives `deleteModalRef.showModal()` |
| `inputRef` / `deleteModalRef` | refs | Rename input focus; the DaisyUI `<dialog className="modal">` |

The rename draft (`renameValue`) and which row is renaming belong to `SessionList`.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `getTruncatedSessionTitle` (`@/utils/agentNameUtils`) | Util | 28-char display |
| `PortalTooltip` (`@/components/ui/PortalTooltip`) | Component | The full-title tip |
| `useNotificationStore` | Store | Eye toast, copy/delete toasts |
| `ConversationSession` (`@/types/agentInteraction`) | Type | Row data |

## Related Components
- `frontend/src/components/features/agentInteraction/SessionList.tsx` — the parent list
- `frontend/src/components/features/agentInteraction/SessionManager.tsx` — the panel; Deselect lives in **its** header, not on this row
- [[atlas/ui/services/domain/SessionsService]] — where `message_count` comes from
