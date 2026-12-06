---
title: PurgeEntryModal
type: atlas-component
path: frontend/src/components/features/trash/PurgeEntryModal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# PurgeEntryModal

**Path**: `frontend/src/components/features/trash/PurgeEntryModal.tsx`

## Purpose

The confirmation for deleting ONE entry **forever** — the irreversible act, one thing wide.
Everywhere else in the app a delete is a MOVE (a run or an agent's workspace goes to the trash);
this is the control that takes an entry off the trash for good.

**Buttons, not typing.** The dialog's job is to say what is about to be destroyed — the entry by
name, the shelf and directory it comes off, what it holds, and that nothing can restore it — then
offer the two things a person can do. It asks for no typed confirmation: the row behind the dialog
already shows the name, and a shelf-wide phrase would be the wrong sentence for one file. A typed
phrase belongs where the SERVER checks it, which is a gate rather than a gesture.

**The shelf's own sentence is shown, not reworded.** `entry.note` says what this is (a trashed
agent, residue, a retired backup); on a shelf with a way back the dialog points at Restore as the
alternative instead of presenting destruction as the only option.

## What it renders

- Heading: `Delete {entry.name} forever?`, name in `font-mono`, `text-error`.
- Body: the irreversible-delete sentence naming `{directory}/`, ending with either "everything it
  holds with it" (a directory) or "the file itself"; then `entry.note` in `text-base-content/70`.
- The Restore paragraph, rendered only when `shelfRestorable`.
- A `role="alert"` error banner when `error` is set — the server's refusal, verbatim.
- Cancel (`btn-sm btn-ghost`, `aria-label="Keep {name}"`) and **Delete forever**
  (`btn-sm btn-error`), both disabled while `pending`; the primary's label becomes `Deleting…`.
  Cancel carries a house `data-tip` on a `tooltip` wrapper (the button disables while `pending`),
  as does the Delete button.
- Wrapped in [[atlas/ui/components/features/trash/TrashModal|TrashModal]] with the label
  `Delete {name} permanently`.

## Props

```typescript
interface PurgeEntryModalProps {
  entry: TrashEntry
  /** The shelf's name, as its tab reads — the dialog says where the entry lives. */
  shelfLabel: string
  /** The shelf's own directory, e.g. `trash/agents`. */
  directory: string
  /** Whether this shelf has a way back, so the copy can point at Restore or not. */
  shelfRestorable: boolean
  pending: boolean
  /** A refusal from the server, verbatim (it is the guard's own sentence). */
  error: string | null
  onClose: () => void
  onConfirm: () => void
}
```

## Related

- [[atlas/ui/components/features/trash/TrashShelfTable|TrashShelfTable]] — where Delete forever is
  pressed.
- [[atlas/ui/components/features/trash/TrashModal|TrashModal]] — the shell.
- [[atlas/ui/components/features/trash/EmptyShelfModal|EmptyShelfModal]] — the whole-shelf form.
