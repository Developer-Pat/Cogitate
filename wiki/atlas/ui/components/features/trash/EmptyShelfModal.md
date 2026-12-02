---
title: EmptyShelfModal
type: atlas-component
path: frontend/src/components/features/trash/EmptyShelfModal.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---

# EmptyShelfModal

**Path**: `frontend/src/components/features/trash/EmptyShelfModal.tsx`

## Purpose

Emptying ONE shelf — the bulk form of the irreversible act. The per-entry Purge is the primary way
to remove something; this is how a person says "I am done with all of these". The dialog names the
shelf, its directory and how many entries go, and offers Cancel / **Delete permanently**.

**Buttons, not typing.** The confirm is a deliberate press in a dialog that names what it takes —
no typed phrase, and the server's `empty` call takes no phrase either. The guard is the act
itself: an irreversible removal asked for explicitly, with the count on screen before it happens.

**A shelf that cannot restore says so**, because "you can put them back individually" is only true
where a record exists — and on the reports, dbs and misc shelves it does not. The `restorable` prop
picks which of the two sentences renders.

## What it renders

- Heading: `Permanently delete N entries?` (singular at 1), in `text-error`.
- Body: the irreversible-delete sentence naming `{directory}/`, then the restorable or
  not-restorable paragraph.
- A `role="alert"` error banner when `error` is set — the server's refusal, verbatim.
- Cancel (`btn-sm btn-ghost`) and **Delete permanently** (`btn-sm btn-error`), both disabled while
  `pending`; the primary's label becomes `Deleting…`.
- Wrapped in [[atlas/ui/components/features/trash/TrashModal|TrashModal]] with the label
  `Empty the {shelf} shelf`.

## Props

```typescript
interface EmptyShelfModalProps {
  /** The shelf's name, as its tab reads. */
  shelfLabel: string
  /** Where the shelf lives, e.g. `trash/agents`. */
  directory: string
  /** How many entries go, so the number is on screen before the act. */
  count: number
  /** Whether the shelf's entries can be put back one at a time instead. */
  restorable: boolean
  pending: boolean
  /** A refusal from the server, verbatim (it is the shelf's own sentence). */
  error: string | null
  onClose: () => void
  onConfirm: () => void
}
```

## Related

- [[atlas/ui/pages/Trash|Trash page]] — where `Empty this shelf…` lives.
- [[atlas/ui/components/features/trash/TrashModal|TrashModal]] — the shell.
- [[atlas/ui/components/features/trash/PurgeEntryModal|PurgeEntryModal]] — the one-entry form.
