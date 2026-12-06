---
title: ToolsTableActions
type: atlas-component
path: frontend/src/components/Tools/ToolsTableActions.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# ToolsTableActions

**Path**: `frontend/src/components/Tools/ToolsTableActions.tsx`
**Last Updated**: 2026-12-02

## Purpose

The per-tool menu — a DaisyUI `dropdown dropdown-end` behind a ⋮ trigger (`btn btn-ghost btn-xs
btn-square`, `data-tip="Actions"`), listing four entries in this order: **Manage Permissions**,
**Add to Collection**, **Duplicate**, **Delete**.

- **Manage Permissions** opens `ToolPermissionsManager` for this tool.
- **Add to Collection** opens `AddToCollectionModal` and, on success, raises a toaster
  notification ("Added to Collection").
- **Duplicate** and **Delete** call the page's own handlers (`onDuplicate`, `onDelete`); both are
  disabled while `isLoading`.
- **Delete asks first** with a native `confirm()` — "Delete "<name>"? It is removed from the registry
  and from every agent's tool list." — and swallows a rejection because the page has already shown
  the failure as a toast.
- A **built-in** gets a disabled Delete wrapped in a `tooltip tooltip-left` reading "Built-in tools
  cannot be deleted" — the refusal is stated rather than left to fail after the press.

`setShowActions` is written by the trigger's mouse handlers and **never read** — no markup depends on
it (dead state, left over from a version where the menu was hover-revealed).

## Props Interface

```typescript
interface ToolsTableActionsProps {
  tool: Tool
  onDuplicate: () => void
  onDelete: (toolId: string) => Promise<void>
  isLoading: boolean
}
```

## Related

- `frontend/src/components/Tools/ToolsTableRow.tsx` — hosts the menu
- `frontend/src/components/Tools/ToolPermissionsManager.tsx` — the permissions dialog
- `frontend/src/components/features/collections/AddToCollectionModal.tsx` — the collection dialog
- `frontend/src/stores/notificationStore.ts` — the success toast
