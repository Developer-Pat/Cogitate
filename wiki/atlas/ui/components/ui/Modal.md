---
title: Modal
type: atlas-component
path: frontend/src/components/ui/Modal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# Modal

**Path**: `frontend/src/components/ui/Modal.tsx`

## Purpose

The house modal shell — the one every modal in the app is meant to render through. A **native
`<dialog className="modal">` opened with `showModal()`**, holding the house PLAIN panel: a
`--dialog-width-*` token plus `p-6`. It never uses DaisyUI's `modal-box`, whose size classes resolve
against this project's spacing namespace (`max-w-md` measures 16px) — the sliver bug the procedure
records five times ([[dev-notes/frontend/modal-dialogs|Modal Dialogs]]).

Why native: `showModal()` is what supplies **Escape-to-close, focus containment, focus return to the
trigger, and the browser's top layer** for free. A plain overlay `<div>` has to hand-roll all four,
and the hand-rolled sites in this app historically had none of them.

**Mounted is open.** The parent renders it only while the surface should be up (the house
conditional-render convention), so there is no `open` prop to disagree with the dialog's own state.
Closing is signalled back through `onClose` — from the panel's own controls, from a backdrop click,
or from the native `close` event that Escape fires.

## Props

```typescript
interface ModalProps {
  onClose: () => void          // called when the dialog closes itself
  label: string                // aria-label for the dialog; the panel carries the visible title
  width?: string               // a --dialog-width-* value; default 'var(--dialog-width-md)'
  panelClassName?: string      // extra panel classes (the shell owns width, padding and scroll)
  dismissible?: boolean        // Escape/backdrop close it; default true. false while a write is in flight
  padded?: boolean             // the shell's p-6; default true. false for a panel with its own section padding
  children: React.ReactNode
}
```

Widths live in `frontend/src/styles/tokens.css`: `--dialog-width-sm` 500 · `md` 600 · `lg` 800 ·
`xl` 1000. A data panel takes `xl`, a form `md`/`lg`.

## Behaviour worth knowing

- **The caret goes to the PANEL, one frame after `showModal()`** (`tabIndex={-1}`, never a Tab stop,
  `focus:outline-none`). The browser's own "focus the first focusable descendant" step cannot be
  relied on: when the first control disables itself a moment after open, the browser drops the caret
  to `body` — measured, the caret never entered the open dialog.
- **The `close` event is the state sync.** Escape closes the dialog itself and fires `close`; the
  shell forwards it to `onClose` so the parent unmounts it. Without that listener the parent's open
  state stays true and the next render puts the dialog straight back up.
- **Escape is routed by the shell, not the browser — one press, one modal.** Chrome fires `cancel`
  on EVERY open shell when one is nested inside another (measured: Manage Tools and the tool config
  inside it both closed on one press), and that `cancel` cannot be cancelled. So the shell takes
  Escape at the keydown (capture, document-level), and the INNERMOST open shell — the last
  `dialog.modal[open]` in document order — prevents the key and closes itself. Every other shell
  sees `defaultPrevented` and stands down.
- **A click on the backdrop closes it** (`e.target === dialogRef.current`); the panel is a child, so
  no `stopPropagation` is needed.
- **`dismissible={false}` holds the dialog open while a request is in flight.** The hand-rolled
  overlays guarded the backdrop this way (`if (!pending) onClose()`); the shell expresses it once.
  Escape is still CONSUMED (prevented) so the browser cannot close the dialog behind the caller's
  back — the panel's own control is then the only way out, which is the intent while a write settles.
- **`padded={false}`** drops the shell's `p-6` for a panel that carries its own section padding (a
  picker whose header, toolbar and body each set their own inset); without it those panels get a
  24px double inset.
- **`dialog.modal::backdrop` in `frontend/src/index.css`** supplies the house dim
  (`rgba(0,0,0,.5)`); the browser default is `rgba(0,0,0,.1)`, too light to separate a panel from
  the page behind it.
- The `<dialog>` element carries an implicit `dialog` role; `label` fills its accessible name.

## Testing

jsdom implements `HTMLDialogElement` without its methods; `frontend/src/test/setup.ts` polyfills
`show` / `showModal` / `close` (`open` is reflected, and the polyfilled `close` dispatches the event
the shell listens for). Escape is therefore exercised in tests by dispatching `close` on the dialog.

## Verification

Measure the panel, never eyeball it:
`document.querySelector('dialog.modal[open] > div').getBoundingClientRect().width` — 1000 for `xl`,
800 for `lg`, 600 for `md`. A reading that is not the token means something else is sizing the panel.

## Consumers

Thirty-three modules render a surface through the shell. By area:

- **collections** (5): `AddToCollectionModal`, `AddToolsToToolboxModal`, `CreateCollectionModal`,
  `EditCollectionModal`, `DeleteConfirmationModal`
- **workflows** (6): `WorkflowEditor`, `WorkflowImport`, `WorkflowListEditor`, `WorkflowListPreview`,
  `WorkflowPreview`, `WorkflowSelectionModal`
- **agentInteraction** (2): `SessionListItem` (the view modal), `PromptHistoryList`
- **debugging** (2): `DebugControls`, `ErrorAnalysis`
- **Teams** (3): `AddToolsModal`, `AddToolboxesModal`, `TeamMembersTab`
- **pages** (5): `AgentProfiles`, `AgentTemplates`, `LocalProviders`, `Messages`, `Sessions`
- **single surfaces** (7): `dashboard/AboutModal`, `agentTools/AgentToolManager/ToolConfigModal` (`lg`),
  `logs/LogDetailsModal`, `sessions/SessionDetailsModal`, `features/exa/ExaModelAskDialog`,
  `features/rag/IngestablesTab`, `Tools/ToolPermissionsManager`
- wrappers built on the shell: `features/providers/ProviderModal` (defaults `xl`),
  `AgentProfiles/ProfileDetail`, `BuildModeSwitch`

## Related

- [[dev-notes/frontend/modal-dialogs|Modal Dialogs]] — the project's modal procedure this shell
  enforces (plain panel, token widths, measure-to-verify).
- `frontend/src/index.css` — the backdrop rule and the `modal-box` width rescue this shell
  deliberately does not use.
