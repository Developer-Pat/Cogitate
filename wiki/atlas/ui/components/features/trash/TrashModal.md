---
title: TrashModal
type: atlas-component
path: frontend/src/components/features/trash/TrashModal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# TrashModal

**Path**: `frontend/src/components/features/trash/TrashModal.tsx`

## Purpose

The trash feature's entry point to the house modal shell, [[atlas/ui/components/ui/Modal|ui/Modal]]:
a native `<dialog className="modal">` opened with `showModal()`, the house PLAIN panel (a
`--dialog-width-*` token plus `p-6`). Never DaisyUI's `modal-box`.

**It is a thin wrapper, not a second implementation.** The file used to be a COPY of the shell, and
the copy had drifted: it carried no Escape router, so a dialog opened inside a trash confirm would
have closed with its parent (Chrome fires `cancel` on every open shell when they nest). The router —
one Escape, one modal — now comes from the shell, as do the caret rule, the `close`-event sync and
the backdrop click. `ProviderModal` is the same shape for the providers family.

**Why native:** `showModal()` is what gives Escape-to-close, focus containment, focus RETURN to
the trigger and the browser's top layer; the plain overlay-div template has to hand-roll all four.
**Why not `modal-box`:** the project's procedure ([[dev-notes/frontend/modal-dialogs|Modal
dialogs]]) forbids it — the DaisyUI size classes resolve against the spacing namespace and squeeze
the panel.

The recipe it inherits, carried whole by the shell:

- **Mounted is open** — no `open` prop, so nothing can disagree with the DOM.
- **The panel takes the caret** one frame after `showModal()` (`tabIndex={-1}` +
  `focus:outline-none`), because the browser's own focus step can land on a control that disables
  itself and drop the caret to `body`.
- **The `close` event syncs the parent's state** — Escape can close the dialog itself, and without
  the listener the next render would put it straight back up.
- **A backdrop click closes it** — a native dialog does not do that on its own; the click handler
  compares `event.target` with the dialog element, so a click inside the panel never closes.
- The **backdrop dim** comes from `dialog.modal::backdrop` in `frontend/src/index.css`; the browser
  default is too light to separate a confirm from the page behind it.

## Props

```typescript
interface TrashModalProps {
  /** Called when the dialog closes itself (Escape, backdrop click, or a control's action). */
  onClose: () => void
  /** Accessible name (`aria-label`); the panel also carries a visible title. */
  label: string
  /** A `--dialog-width-*` value: `md` (600px) for confirmations, `lg` (800) for the data-heavy. */
  width?: string
  children: React.ReactNode
}
```

`width` defaults to `var(--dialog-width-md)`; the panel is `min(width, 95vw)`, capped at
`max-h-[90vh]` with its own scroll.

## Verifying a new instance

Measure the panel, never look at it:

```js
document.querySelector('dialog.modal[open] > div').getBoundingClientRect().width  // 600 for md
```

## Related

- [[dev-notes/frontend/modal-dialogs|Modal dialogs]] — the procedure this follows.
- [[atlas/ui/components/features/trash/PurgeEntryModal|PurgeEntryModal]] ·
  [[atlas/ui/components/features/trash/EmptyShelfModal|EmptyShelfModal]] — its two users.
