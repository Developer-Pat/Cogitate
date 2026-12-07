---
title: DeleteProfileDialog
type: atlas-component
path: frontend/src/components/AgentProfiles/DeleteProfileDialog.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---
# DeleteProfileDialog

**Path**: `frontend/src/components/AgentProfiles/DeleteProfileDialog.tsx`

## Purpose

The profile delete, disclosed before it happens — and the one surface both delete paths use. The
detail pane's **Delete Profile** button and the agent table's row menu (**⋯ → Delete**) both mount
this component, so the two places a profile can be deleted from state the same bill of materials.

The delete is **recoverable**: the workspace moves onto `agents/.archived/` and the profile record is
soft-deleted, so the gate is a plain confirm with buttons — never a typed name.

## Two states, one surface

1. **The question.** Named `Delete <profile name>` (`aria-label` on the dialog), it lists what the
   delete takes — `{tools.length}` tool link(s), the memory store or "(none)", and the workspace
   folder when the profile has a `workspace_key` — then states that the workspace is archived and
   restorable. Controls: **Cancel** and **Delete Profile** (`btn-error`).
2. **The report.** After a successful delete the question is replaced: "Profile deleted", the
   removed counts from the server's `bom` (`tool_links`, `collections`, `chat_sessions`), and the
   archive folder's name via `archiveFolderName(report.archived_path)` — or "No workspace to
   archive (the profile had none)". The single control is **Done**.

The component never closes itself on success: the report IS the acknowledgement, and unmounting at
that moment would hide it.

## Props Interface

```typescript
interface DeleteProfileDialogProps {
  profile: Profile
  onDelete: (profileId: string) => Promise<Record<string, unknown> | null>
  onClose: (didDelete?: boolean) => void
}
```

`onDelete` is the page's handler (`handleDeleteProfile`) — its resolved value is the delete REPORT.
`onClose(didDelete)` fires on Cancel, Done, Escape and a backdrop click; `didDelete` is true once the
report has been shown, which is the signal `ProfileDetail` uses to clear the editor's selection.

## Behaviour

- **Mounted is open** — the caller gates the JSX (`{open && <DeleteProfileDialog …/>}`); the house
  `Modal` opens with `showModal()` and owns Escape routing, focus containment and the top layer.
- **In flight** — the confirm button reads "Deleting…" and is disabled; the modal is
  `dismissible={false}` for the duration, so Escape is consumed rather than closing a request that is
  still running.
- **Failure** — the dialog stays open (the question is still answerable) and an `addError` toast names
  the failure; the delete is not pretended to have happened.
- **Success** — an `addSuccess` toast ("Profile deleted — the workspace was archived.") plus the
  report state above.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `Profile`, `archiveFolderName` (`@/services/domain/ProfileService`) | Type + helper | Row shape, and the archive folder's display name from its path |
| `useNotificationStore` (`@/stores/notificationStore`) | Store hook | `addSuccess` / `addError` — the app's confirmation channel |
| `Modal` (`../ui/Modal`) | Component | The house dialog shell (`--dialog-width-md`) |

## Usage Example

```tsx
{showDelete && (
  <DeleteProfileDialog
    profile={profile}
    onDelete={onDelete}
    onClose={() => setShowDelete(false)}
  />
)}
```

## Related Components

- `frontend/src/components/AgentProfiles/ProfileDetail.tsx` — the detail pane's Delete Profile.
- `frontend/src/components/AgentProfiles/AgentTableActions.tsx` — the row menu's Delete.
- `frontend/src/components/ui/Modal.tsx` — the shell (Escape, focus, backdrop, `dismissible`).
