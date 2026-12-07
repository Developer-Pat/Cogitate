/**
 * DeleteProfileDialog — the profile delete, disclosed before it happens.
 *
 * ONE surface for both places a profile is deleted from the agent list: the detail pane's
 * "Delete Profile" and the row menu's "Delete". It states the bill of materials the delete takes
 * (tool links, memory, workspace folder), then replaces the question with the server's own report
 * (what was removed and where the workspace was archived). The delete is a SOFT delete — the
 * workspace moves to `agents/.archived/` and the profile record is recoverable — so the gate is a
 * plain confirm with buttons, not a typed name.
 *
 * MOUNTED IS OPEN: the caller renders it only while the surface should be up (the house `Modal`
 * contract). It never closes itself on a successful delete either — the report is the acknowledgement.
 */
import { useState } from 'react'
import type { Profile } from '@/services/domain/ProfileService'
import { archiveFolderName } from '@/services/domain/ProfileService'
import { useNotificationStore } from '@/stores/notificationStore'
import Modal from '../ui/Modal'

interface DeleteProfileDialogProps {
  profile: Profile
  /** The page's delete handler; its resolved value IS the result report (BOM + archive path). */
  onDelete: (profileId: string) => Promise<Record<string, unknown> | null>
  /** Dismissed. `didDelete` is true once the report has been shown, so a caller can reset its selection. */
  onClose: (didDelete?: boolean) => void
}

export default function DeleteProfileDialog({ profile, onDelete, onClose }: DeleteProfileDialogProps) {
  const [deleting, setDeleting] = useState(false)
  const [report, setReport] = useState<Record<string, unknown> | null>(null)
  const { addSuccess, addError } = useNotificationStore()

  const confirmDelete = async () => {
    setDeleting(true)
    try {
      const result = await onDelete(profile.id)
      setReport(result)
      addSuccess('Profile deleted — the workspace was archived.')
    } catch (err) {
      // The surface stays up: the question is still answerable, and the toast names the failure.
      addError('Delete failed', err instanceof Error ? err.message : 'Failed to delete profile')
    } finally {
      setDeleting(false)
    }
  }

  const handleClose = () => {
    if (deleting) return
    onClose(!!report)
  }

  const bom = (report?.bom ?? {}) as Record<string, number>

  return (
    <Modal
      onClose={handleClose}
      label={report ? 'Profile deleted' : `Delete ${profile.name}`}
      width="var(--dialog-width-md)"
      dismissible={!deleting}
    >
      {!report ? (
        <>
          <h3 className="text-lg font-bold">Delete {profile.name}?</h3>
          <p className="text-sm text-readout mt-2">This removes the profile and its workspace:</p>
          <ul className="list-disc list-inside text-sm space-y-1 mt-2">
            <li>{profile.tools?.length ?? 0} tool link(s)</li>
            <li>Memory {profile.memory ? 'store' : '(none)'}</li>
            {profile.workspace_key ? (
              <li>Workspace folder (agent.json, skills)</li>
            ) : (
              <li>No workspace folder</li>
            )}
          </ul>
          <p className="text-xs text-readout mt-3">
            The workspace is archived (agents/.archived/) and can be restored later — the profile
            record is recoverable.
          </p>
          <div className="flex justify-end gap-2 mt-4">
            <button className="btn btn-ghost btn-sm" onClick={handleClose}>
              Cancel
            </button>
            <button className="btn btn-error btn-sm" onClick={confirmDelete} disabled={deleting}>
              {deleting ? 'Deleting…' : 'Delete Profile'}
            </button>
          </div>
        </>
      ) : (
        <>
          <h3 className="text-lg font-bold">Profile deleted</h3>
          <p className="text-sm text-readout mt-2">
            Removed: {String(bom.tool_links ?? 0)} tool link(s), {String(bom.collections ?? 0)}{' '}
            collection(s), {String(bom.chat_sessions ?? 0)} chat session(s).
          </p>
          {report.archived_path ? (
            <p className="text-xs text-readout break-all mt-2">
              Archived at: {archiveFolderName(String(report.archived_path ?? ''))}
            </p>
          ) : (
            <p className="text-xs text-readout mt-2">
              No workspace to archive (the profile had none).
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
