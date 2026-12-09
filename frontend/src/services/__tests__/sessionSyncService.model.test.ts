/**
 * sessionSyncService — the session's OWN model (2026-12-09, the fresh-install walk).
 *
 * Found on `base-01`: every page load logged `Session model missing, using fallback` for a session
 * whose API row carried `"model": "llama3.2:1b"`. The mapper never saw it — `BackendSession` did
 * not declare `model` — and the fallback it invented was the literal `'llama3.2'`, a model that
 * need not exist on the machine.
 *
 * What is pinned:
 *  1. The payload's model is carried through.
 *  2. No model in the payload = NO model on the session (an absence, not a guessed name).
 *  3. Neither case warns: absence is a legitimate state (an Exa session, or one made before a
 *     model was chosen), and a warning per session per load is the log-noise class.
 *  4. A caller-supplied model still wins (the create path).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'

vi.mock('@/services/apiClient', () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
}))

import { apiClient } from '@/services/apiClient'
import { frontendLoggingService } from '@/services/frontendLoggingService'
import { sessionSyncService } from '../sessionSyncService'

const mockGet = apiClient.get as ReturnType<typeof vi.fn>
const mockPost = apiClient.post as ReturnType<typeof vi.fn>

const row = (over: Record<string, unknown> = {}) => ({
  id: 1,
  title: 'Conversation',
  agent_id: 1,
  source: 'agent',
  is_active: true,
  created_at: '2026-12-09T23:40:02',
  updated_at: '2026-12-09T23:44:29',
  message_count: 2,
  ...over,
})

beforeEach(() => {
  mockGet.mockReset()
  vi.restoreAllMocks()
})

describe('the session model', () => {
  it('carries the model the API sends on the row', async () => {
    mockGet.mockResolvedValue({ data: { sessions: [row({ model: 'llama3.2:1b' })] }, status: 200 })
    const [session] = await sessionSyncService.getSessions('agent')
    expect(session.model).toBe('llama3.2:1b')
  })

  it('leaves the model ABSENT when the payload has none — never a guessed name', async () => {
    const warn = vi.spyOn(frontendLoggingService, 'warning')
    mockGet.mockResolvedValue({ data: { sessions: [row()] }, status: 200 })
    const [session] = await sessionSyncService.getSessions('agent')
    expect(session.model).toBeUndefined()
    expect(session).not.toHaveProperty('model')
    const modelWarnings = warn.mock.calls.filter(([, msg]) => String(msg).includes('model'))
    expect(modelWarnings).toEqual([])
  })

  it('does not warn about a model the payload already names', async () => {
    const warn = vi.spyOn(frontendLoggingService, 'warning')
    mockGet.mockResolvedValue({ data: { sessions: [row({ model: 'llama3.2:1b' })] }, status: 200 })
    await sessionSyncService.getSessions('agent')
    expect(warn.mock.calls.filter(([, msg]) => String(msg).includes('model'))).toEqual([])
  })

  it('reads the model on the single-session path too', async () => {
    mockGet.mockResolvedValue({
      data: row({ model: 'llama3.2:1b', messages: [] }),
      status: 200,
    })
    const session = await sessionSyncService.getSession('1')
    expect(session.model).toBe('llama3.2:1b')
  })

  it('lets a caller-supplied model win (the create path labels it before the payload settles)', async () => {
    mockPost.mockResolvedValue({ data: row(), status: 200 })
    const created = await sessionSyncService.createSession('t-1', 'New session', '1', 'qwen2.5:7b')
    expect(created.model).toBe('qwen2.5:7b')
  })
})
