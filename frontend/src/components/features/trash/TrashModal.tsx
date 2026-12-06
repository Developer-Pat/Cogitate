/**
 * TrashModal — the trash feature's entry point to the house modal shell.
 *
 * Thin wrapper over `components/ui/Modal`, kept so the two trash confirmations read as they did
 * when the shell was feature-scoped (`--dialog-width-md` is the confirm default). It used to be a
 * COPY of the shell, and the copy had drifted: it carried no Escape router, so a dialog opened
 * inside a trash confirm would have closed BOTH on one press (Chrome fires `cancel` on every open
 * modal `<dialog>` when they nest — the reason the router exists).
 *
 * The shell's own doc covers the WHY — native `<dialog>` + `showModal()` for Escape, focus
 * containment and the top layer; the plain panel with a `--dialog-width-*` token and `p-6`, never
 * `modal-box`. Verify a new instance by MEASURING the panel, never by looking.
 */
import React from 'react'
import Modal from '../../ui/Modal'

interface TrashModalProps {
  /** Called when the dialog closes itself (Escape, backdrop click, or a control's own action). */
  onClose: () => void
  /** Accessible name for the dialog (`aria-label`); the panel also carries a visible title. */
  label: string
  /** A `--dialog-width-*` value: `md` (600px) for confirmations, `lg` (800) for the data-heavy. */
  width?: string
  children: React.ReactNode
}

/**
 * MOUNTED IS OPEN — the parent renders this only while the surface should be up, the house's
 * conditional-render convention, so there is no `open` prop to disagree with the dialog's own state.
 */
const TrashModal: React.FC<TrashModalProps> = ({
  onClose,
  label,
  width = 'var(--dialog-width-md)',
  children,
}) => (
  <Modal onClose={onClose} label={label} width={width}>
    {children}
  </Modal>
)

export default TrashModal
