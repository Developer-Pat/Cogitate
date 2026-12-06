---
title: ProviderModal
type: atlas-component
path: frontend/src/components/features/providers/ProviderModal.tsx
confidence: high
updated: 2026-12-03
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# ProviderModal

**Path**: `frontend/src/components/features/providers/ProviderModal.tsx`
**Last Updated**: 2026-12-03

## Purpose

The providers feature's entry point to the house modal shell
([[atlas/ui/components/ui/Modal|Modal]]): a thin wrapper that fixes the feature's default width at
`--dialog-width-xl` and passes everything else through. The shell is a **native
`<dialog className="modal">` opened with `showModal()`**, holding the house PLAIN panel — a
`--dialog-width-*` token plus `p-6`. It never uses DaisyUI's `modal-box`, which the project's modal
procedure forbids ([[dev-notes/frontend/modal-dialogs|Modal Dialogs]]).

**Mounted is open.** The parent renders it only while the surface should be up (the house
conditional-render convention), so there is no `open` prop that could disagree with the dialog's own
state. Closing is signalled back through `onClose` — from the panel's own controls, from a backdrop
click, or from the native `close` event that Escape fires.

Why native: `showModal()` is what supplies **Escape-to-close, focus containment, focus return to the
trigger, and the browser's top layer**. A plain overlay `<div>` has to hand-roll all four, and the
surface this shell was written for (the Model Browser) had none of them.

## Props

```typescript
interface ProviderModalProps {
  onClose: () => void          // called when the dialog closes itself
  label: string                // aria-label for the dialog; the panel also carries a visible title
  width?: string               // a --dialog-width-* value; default 'var(--dialog-width-xl)'
  children: React.ReactNode
}
```

Widths live in `frontend/src/styles/tokens.css`: `--dialog-width-sm` 500 · `md` 600 · `lg` 800 ·
`xl` 1000. A data panel takes `xl`, a form `md`.

## Behaviour worth knowing

All four behaviours below are the shared shell's — see
[[atlas/ui/components/ui/Modal|Modal]]; this wrapper only supplies the feature's default width.

- **The caret goes to the PANEL, one frame after `showModal()`** (`tabIndex={-1}`, never a Tab stop,
  `focus:outline-none`).
- **A click on the backdrop closes it**; the panel is a child, so no `stopPropagation` is needed.
- **`dialog.modal::backdrop` in `frontend/src/index.css`** supplies the house dim.

## Used by

- [[atlas/ui/components/features/providers/CapabilityEditModal|CapabilityEditModal]] — the
  capability chain editor (`xl`).
- [[atlas/ui/components/features/providers/ProviderHealthModal|ProviderHealthModal]] — the provider
  health report (`md`).
- [[atlas/ui/pages/ProviderDashboard|Provider Dashboard]] — the Model Browser panel (default `xl`).

## Related

- [[atlas/ui/components/ui/Modal|Modal]] — the shared shell this wrapper renders.
- [[dev-notes/frontend/modal-dialogs|Modal Dialogs]] — the project's modal procedure it follows.
- `frontend/src/index.css` — the backdrop rule and the `modal-box` width rescue that the shell
  deliberately does not use.
