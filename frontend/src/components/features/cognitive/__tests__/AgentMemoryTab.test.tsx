// THE HONEST-RESULT CONTRACT: this tab clears and exports agent memory, so an HTTP refusal must
// reach the user as an error. The bug this pins: every action read `res.json()` and toasted the body
// as a success — a 500 carrying `{detail: …}` cleared nothing, said it worked, and the export wrote
// the error body into `<folder>-memory-export.json`.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

const mocks = vi.hoisted(() => ({ addSuccess: vi.fn(), addError: vi.fn() }))

vi.mock('@/stores/notificationStore', () => ({
  useNotificationStore: {
    getState: () => ({ addSuccess: mocks.addSuccess, addError: mocks.addError }),
  },
}))

import AgentMemoryTab from '../AgentMemoryTab'

const AGENTS = [{ folder: 'researcher', name: 'Researcher', description: 'deep agent' }]
const STATUS = {
  agent_folder: 'researcher',
  has_cognitive_memory_db: true,
  session_count: 2,
  turn_count: 9,
  has_summaries: true,
  summary_count: 1,
  fact_count: 3,
  has_vector_index: true,
  vector_turn_count: 9,
}

const json = (body: unknown, status = 200) =>
  ({ ok: status >= 200 && status < 300, status, statusText: status === 200 ? 'OK' : 'Internal Server Error', json: async () => body }) as Response

let fetchMock: ReturnType<typeof vi.fn>

type Override = [fragment: string, body: unknown, status?: number]

const respond = (overrides: Override[]) => {
  fetchMock.mockImplementation(async (url: string) => {
    for (const [fragment, body, status] of overrides) {
      if (url.includes(fragment)) return json(body, status ?? 200)
    }
    if (url.endsWith('/agents')) return json(AGENTS)
    if (url.endsWith('/status')) return json(STATUS)
    return json({}, 200)
  })
}

describe('AgentMemoryTab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    respond([])
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  const openDetails = async () => {
    const details = await screen.findByRole('button', { name: 'Details' })
    fireEvent.click(details)
  }

  it('reports a refused clear as an error, not a success', async () => {
    respond([['/clear/all', { detail: 'Mounted read-only' }, 500]])
    render(<AgentMemoryTab />)
    await openDetails()

    fireEvent.click(screen.getByRole('button', { name: 'Clear All Memory' }))

    await waitFor(() => expect(mocks.addError).toHaveBeenCalledWith('Memory Action', 'Mounted read-only'))
    expect(mocks.addSuccess).not.toHaveBeenCalled()
  })

  it('reports a successful clear with the server’s own message', async () => {
    respond([['/clear/sessions', { message: 'Cleared 4 sessions' }]])
    render(<AgentMemoryTab />)
    await openDetails()

    fireEvent.click(screen.getByRole('button', { name: 'Clear Sessions' }))

    await waitFor(() => expect(mocks.addSuccess).toHaveBeenCalledWith('Memory Action', 'Cleared 4 sessions'))
    expect(mocks.addError).not.toHaveBeenCalled()
  })

  it('does not write a refused export to a file', async () => {
    respond([['/export', { detail: 'No memory for this agent' }, 500]])
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    render(<AgentMemoryTab />)
    await screen.findByText('Researcher')

    fireEvent.click(screen.getByRole('button', { name: 'Export' }))

    await waitFor(() => expect(mocks.addError).toHaveBeenCalledWith('Export', 'No memory for this agent'))
    expect(click).not.toHaveBeenCalled()
    click.mockRestore()
  })
})
