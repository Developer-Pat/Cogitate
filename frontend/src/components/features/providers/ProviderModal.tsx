/**
 * ProviderModal — the providers feature's entry point to the house modal shell.
 *
 * Thin wrapper over `components/ui/Modal` (the shared shell), kept so the providers pages read
 * as they did when the shell was feature-scoped: `--dialog-width-xl` is this feature's default
 * (a model browser / capability editor is a data panel), and callers narrow it deliberately.
 *
 * The shell's own doc covers the WHY — native `<dialog>` + `showModal()` for Escape, focus
 * containment and the top layer; the plain panel with a `--dialog-width-*` token and `p-6`,
 * never `modal-box`. Verify a new instance by MEASURING the panel.
 */
import React from 'react'
import Modal from '../../ui/Modal'

interface ProviderModalProps {
  /** Called when the dialog closes itself (Escape, backdrop click, or the panel's own control). */
  onClose: () => void
  /** Accessible name for the dialog (`aria-label`); the panel also carries a visible title. */
  label: string
  /** A `--dialog-width-*` value: `xl` (1000px) for a data panel, `lg` (800) / `md` (600) for forms. */
  width?: string
  children: React.ReactNode
}

/**
 * MOUNTED IS OPEN — the parent renders this only while the surface should be up, the house's
 * conditional-render convention, so there is no `open` prop to disagree with the dialog's own state.
 */
const ProviderModal: React.FC<ProviderModalProps> = ({
  onClose,
  label,
  width = 'var(--dialog-width-xl)',
  children,
}) => (
  <Modal onClose={onClose} label={label} width={width}>
    {children}
  </Modal>
)

export default ProviderModal
