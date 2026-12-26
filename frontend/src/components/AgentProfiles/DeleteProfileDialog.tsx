/**
 * DeleteProfileDialog — the profile delete, disclosed before it happens.
 *
 * ONE surface for both places a profile is deleted from the agent list: the detail pane's
 * "Delete Profile" and the row menu's "Delete". It states the bill of materials the delete takes
 * (tool links, memory, workspace folder), then offers the two outcomes:
 *
 * - ARCHIVE — recoverable: the workspace moves to the archive folder and the profile record
 *   returns to the Archived list.
 * - DELETE PERMANENTLY — the permanent scrub (IRREVERSIBLE): the row, every reference, the
 *   workspace and the memory are removed. One confirming press (never a typed name).
 *
 * After either outcome the question is replaced by the server's own report: what was removed,
 * and what still exists and where.
 *
 * MOUNTED IS OPEN: the caller renders it only while the surface should be up (the house `Modal`
 * contract). It never closes itself on a successful delete either — the report is the acknowledgement.
 */
import { useState } from 'react'
import type { Profile } from '@/services/domain/ProfileService'
import { archiveFolderName, profileService } from '@/services/domain/ProfileService'
import { useNotificationStore } from '@/stores/notificationStore'
import Modal from '../ui/Modal'

interface DeleteProfileDialogProps {
  profile: Profile
  /** The archive handler; its resolved value IS the result report (BOM + archive path). */
  onDelete: (profileId: string) => Promise<Record<string, unknown> | null>
  /** Dismissed. `didDelete` is true once the report has been shown, so a caller can reset its selection. */
  onClose: (didDelete?: boolean) => void
}

type Outcome = 'archived' | 'permanent'

export default function DeleteProfileDialog({ profile, onDelete, onClose }: DeleteProfileDialogProps) {
  const [busy, setBusy] = useState<Outcome | null>(null)
  const [report, setReport] = useState<Record<string, unknown> | null>(null)
  const [outcome, setOutcome] = useState<Outcome | null>(null)
  const { addSuccess, addError } = useNotificationStore()

  const run = async (kind: Outcome) => {
    setBusy(kind)
    try {
      const result = kind === 'archived'
        ? await onDelete(profile.id)
        : await profileService.hardDeleteProfile(profile.id)
      setReport(result ?? {})
      setOutcome(kind)
      addSuccess(
        kind === 'archived'
          ? 'Profile archived — recoverable from the Archived list.'
          : 'Profile permanently deleted — scrubbed from the system.'
      )
    } catch (err) {
      // The surface stays up: the question is still answerable, and the toast names the failure.
      addError(
        kind === 'archived' ? 'Archive failed' : 'Permanent delete failed',
        err instanceof Error ? err.message : 'Failed to delete profile'
      )
    } finally {
      setBusy(null)
    }
  }

  const handleClose = () => {
    if (busy) return
    onClose(!!report)
  }

  const bom = (report?.bom ?? {}) as Record<string, number>

  return (
    <Modal
      onClose={handleClose}
      label={outcome ? (outcome === 'archived' ? 'Profile archived' : 'Profile deleted permanently') : `Delete ${profile.name}`}
      width="var(--dialog-width-md)"
      dismissible={!busy}
    >
      {!outcome ? (
        <>
          <h3 className="text-lg font-bold">Delete {profile.name}?</h3>
          <p className="text-sm text-readout mt-2">Removed either way:</p>
          <ul className="list-disc list-inside text-sm space-y-1 mt-2">
            <li>{profile.tools?.length ?? 0} tool link(s)</li>
            <li>Memory {profile.memory ? 'store' : '(none)'}</li>
            {profile.workspace_key ? (
              <li>Workspace folder (agent.json, skills)</li>
            ) : (
              <li>No workspace folder</li>
            )}
          </ul>
          <dl className="text-xs text-readout mt-3 space-y-1">
            <div>
              <dt className="font-semibold inline">Archive</dt>
              <dd className="inline"> — recoverable: the workspace moves to the archive and the profile returns to the Archived list.</dd>
            </div>
            <div>
              <dt className="font-semibold inline">Delete permanently</dt>
              <dd className="inline"> — irreversible: the profile, its workspace, its memory and every reference are gone.</dd>
            </div>
          </dl>
          <div className="flex justify-end gap-2 mt-4">
            <button className="btn btn-ghost btn-sm" onClick={handleClose} disabled={busy !== null}>
              Cancel
            </button>
            <button className="btn btn-warning btn-outline btn-sm" onClick={() => run('archived')} disabled={busy !== null}>
              {busy === 'archived' ? 'Archiving…' : 'Archive'}
            </button>
            <button className="btn btn-error btn-sm" onClick={() => run('permanent')} disabled={busy !== null}>
              {busy === 'permanent' ? 'Deleting…' : 'Delete permanently'}
            </button>
          </div>
        </>
      ) : (
        <>
          <h3 className="text-lg font-bold">
            {outcome === 'archived' ? 'Profile archived' : 'Profile deleted permanently'}
          </h3>
          <p className="text-sm text-readout mt-2">
            Removed: {String(bom.tool_links ?? 0)} tool link(s), {String(bom.collections ?? 0)}{' '}
            collection(s), {String(bom.chat_sessions ?? 0)} chat session(s).
          </p>
          {outcome === 'archived' ? (
            report?.archived_path ? (
              <p className="text-xs text-readout break-all mt-2">
                Still exists — recoverable from the Archived list: the profile record and the workspace folder{' '}
                {archiveFolderName(String(report.archived_path ?? ''))}.
              </p>
            ) : (
              <p className="text-xs text-readout mt-2">
                Still exists — recoverable from the Archived list: the profile record. No workspace to archive (the profile had none).
              </p>
            )
          ) : (
            <p className="text-xs text-readout mt-2">
              Nothing remains — the profile row, its workspace, its memory and every reference are gone.
            </p>
          )}
          <div className="flex justify-end gap-2 mt-4">
            <button className="btn btn-primary btn-sm" onClick={handleClose}>
              Done
            </button>
          </div>
        </>
      )}
    </Modal>
  )
}
