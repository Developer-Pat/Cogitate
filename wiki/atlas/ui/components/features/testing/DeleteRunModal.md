---
title: DeleteRunModal
type: atlas-component
path: frontend/src/components/features/testing/DeleteRunModal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# DeleteRunModal

**Path**: `frontend/src/components/features/testing/DeleteRunModal.tsx`

## Purpose

The confirmation for retiring ONE run. Dumb by design: the page owns the request, the
pending state and the error — this renders what the action needs to say and nothing
more.

It names three things:

- **which run** (`name`), because a table row is not a name;
- **what happens** — the folder moves to `trash/test-runs/<name>` with its three
  artifacts, so the action is recoverable rather than final, and the page never deletes
  a run on its own;
- **the refusal, when there is one** — a run in progress is refused by the backend with
  the LOCK's own sentence, shown here rather than as a generic error.

Markup is the house shell ([[atlas/ui/components/ui/Modal|ui/Modal]]): a native `<dialog>` +
`showModal()`, the width token (`--dialog-width-md` = 600, measured) and `p-6`. DaisyUI's
`modal-box` renders 48px wide in this Tailwind v4 setup and is never used. The confirm is
non-dismissible while the request is in flight (`dismissible={!pending}`), so Escape and the
backdrop cannot drop the dialog mid-write.

## Props Interface

```typescript
interface DeleteRunModalProps {
  run: RunSummary
  pending: boolean
  error: string | null
  onClose: () => void
  onConfirm: () => void
}
```

## Buttons

**Keep it** (`btn btn-sm btn-ghost`) and **Delete** (`btn btn-sm btn-error`, `aria-label="Delete run
<name>"`, label "Deleting…" while pending). Both are disabled while `pending`. The refusal alert
carries `role="alert"` so it is announced, not just shown.

Backdrop clicks are guarded: the overlay closes the modal only while no request is in
flight — the handler reads `if (!pending) onClose()`, so a click-away cannot dismiss
a confirmation whose request is still running. The inner panel stops propagation, so a
click on the sentence does nothing.

## Related

- [[atlas/ui/components/features/testing/ReportsTable|ReportsTable]] — where Delete lives
- [[atlas/ui/pages/TestingDashboard|Testing Dashboard]] — the page that owns the call
