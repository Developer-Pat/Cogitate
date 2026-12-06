import { describe, it, expect } from 'vitest'
import { sessionSyncService } from '../sessionSyncService'

// comp 129: `deleteMessage` used to log a warning and resolve. Every caller above it then reported
// a deletion that never happened — MessageService logged "Message deleted successfully" over it, and
// the hook that offers the call to the UI treats a rejection as a warning. A refusal is the honest
// answer while the backend has no message-delete route.
describe('sessionSyncService.deleteMessage', () => {
  it('refuses instead of reporting a deletion the backend cannot perform', async () => {
    await expect(sessionSyncService.deleteMessage('1', 'msg-1')).rejects.toThrow(
      /Message deletion is not supported/,
    )
  })
})
