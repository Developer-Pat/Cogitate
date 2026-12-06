/**
 * Modal — the house modal shell.
 *
 * A NATIVE `<dialog className="modal">` opened with `showModal()`, containing the house PLAIN
 * panel (a `--dialog-width-*` token + `p-6`). NEVER DaisyUI's `modal-box` — in this Tailwind v4
 * setup its size classes resolve against the SPACING namespace (`max-w-md` = 16px), which is the
 * sliver bug that recurred five times. The procedure is `wiki/dev-notes/frontend/modal-dialogs.md`.
 *
 * WHY NATIVE: `showModal()` is what gives Escape-to-close, focus containment, focus RETURN to the
 * trigger and the browser's top layer. The plain overlay-div template has to hand-roll all four and
 * historically had none of them.
 *
 * THE BACKDROP comes from `dialog.modal::backdrop` in `frontend/src/index.css` — the browser default
 * is `rgba(0,0,0,.1)`, too light to separate a data panel from the page behind it.
 *
 * MOUNTED IS OPEN — the parent renders this only while the surface should be up, so there is no
 * `open` prop to disagree with the dialog's own state. Escape, a backdrop click and any control
 * that calls `onClose` all end in the parent unmounting it.
 *
 * VERIFY a new instance by MEASURING the panel, never by looking:
 * `document.querySelector('dialog.modal[open] > div').getBoundingClientRect().width` — 1000 for
 * `--dialog-width-xl`, 800 for `lg`, 600 for `md`, 500 for `sm`.
 */
import React, { useEffect, useRef } from 'react'

export interface ModalProps {
  /** Called when the dialog closes itself (Escape, backdrop click, or the panel's own control). */
  onClose: () => void
  /** Accessible name for the dialog (`aria-label`); the panel also carries a visible title. */
  label: string
  /** A `--dialog-width-*` value: `xl` (1000px) for data panels, `lg` (800) / `md` (600) for forms. */
  width?: string
  /** Extra classes for the panel (the shell owns the width token, padding and scroll). */
  panelClassName?: string
  /**
   * Whether Escape and a backdrop click close the surface. `false` is for a confirm whose request
   * is in flight — the hand-rolled overlays guarded the backdrop this way (`if (!pending) onClose()`),
   * and a dialog that vanishes mid-write would leave the caller guessing. Escape is still CONSUMED
   * (prevented) so the browser cannot close the dialog behind our back, and the panel's own control
   * remains the way out.
   */
  dismissible?: boolean
  /**
   * The shell's `p-6` (default). `false` is for a surface that carries its OWN section padding —
   * a picker whose header, toolbar and body each set their own inset. Without it those panels get a
   * 24px double inset, which is a geometry change a conversion has no business making.
   */
  padded?: boolean
  children: React.ReactNode
}

const Modal: React.FC<ModalProps> = ({
  onClose,
  label,
  width = 'var(--dialog-width-md)',
  panelClassName = '',
  dismissible = true,
  padded = true,
  children,
}) => {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const panelRef = useRef<HTMLDivElement>(null)

  // THE ESCAPE ROUTER — Escape is OURS to route, not the browser's. Chrome fires `cancel` on
  // EVERY open modal `<dialog>` for one Escape press when one is nested inside another (measured:
  // the Manage Tools shell and the tool config inside it BOTH closed on one press), and that
  // `cancel` cannot be cancelled — `preventDefault()` leaves `defaultPrevented` false. What DOES
  // work is preventing the Escape at the keydown itself (measured: the dialog stays open), so the
  // INNERMOST shell — the last `dialog[open]` in document order, a nested dialog being a
  // descendant — prevents the key and closes itself. One Escape, one modal, always.
  useEffect(() => {
    const el = dialogRef.current
    if (!el) return
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || e.defaultPrevented) return
      const open = [...document.querySelectorAll<HTMLDialogElement>('dialog.modal[open]')]
      if (open[open.length - 1] !== el) return
      // Ours to route either way: preventing at the KEYDOWN is what stops Chrome closing it, so a
      // non-dismissible surface still consumes the press without closing.
      e.preventDefault()
      if (!dismissible) return
      el.close()
    }
    document.addEventListener('keydown', handleKeyDown, true)
    return () => document.removeEventListener('keydown', handleKeyDown, true)
  }, [dismissible])

  useEffect(() => {
    const el = dialogRef.current
    if (!el || el.open) return
    el.showModal()
    // THE CARET — the browser's own "focus the first focusable descendant" step cannot be relied
    // on: when the first control disables itself a moment after open, the browser drops the caret
    // to `body` (measured). So the PANEL takes it one frame after `showModal()`; `tabIndex={-1}`
    // keeps it out of the Tab order and Tab from there walks into the controls from the top.
    requestAnimationFrame(() => {
      panelRef.current?.focus()
    })
  }, [])

  // THE STATE SYNC: Escape (or anything else) can close the dialog ITSELF, and the `close` event is
  // the only place that knows it went away for a reason we did not ask for. Without this the
  // parent's open state stays true and the next render puts the dialog straight back up.
  useEffect(() => {
    const el = dialogRef.current
    if (!el) return
    const handleClose = () => onClose()
    el.addEventListener('close', handleClose)
    return () => el.removeEventListener('close', handleClose)
  }, [onClose])

  // A native dialog does NOT close on a backdrop click; the house template does, so keep it. The
  // panel is a child element, so a click inside it never has the dialog as its target.
  const handleClick = (e: React.MouseEvent<HTMLDialogElement>) => {
    if (!dismissible) return
    if (e.target === dialogRef.current) onClose()
  }

  return (
    <dialog ref={dialogRef} className="modal" aria-label={label} onClick={handleClick}>
      <div
        ref={panelRef}
        tabIndex={-1}
        className={`bg-base-100 rounded-lg shadow-xl max-h-[90vh] overflow-y-auto focus:outline-none ${padded ? 'p-6 ' : ''}${panelClassName}`.trim()}
        style={{ width: `min(${width}, 95vw)` }}
      >
        {children}
      </div>
    </dialog>
  )
}

export default Modal
