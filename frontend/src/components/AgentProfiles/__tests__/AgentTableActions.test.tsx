/**
 * comp 65 — the row menu's Delete performs a delete.
 *
 * The bank said the item was a button with no `onClick`, so the row's only delete path was the
 * bulk bar. The drawn fix: the row opens the SAME delete dialog the detail pane opens (the BOM
 * disclosure), so the two delete surfaces on this page disclose the same thing and neither adds
 * a native `confirm()`.
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@/test/test-utils'
import AgentTableActions from '../AgentTableActions'

const PROFILE = {
  id: '42',
  name: 'Probe Agent',
  description: 'd',
  provider: 'deepseek',
  model: 'deepseek-v4-flash',
  system_prompt: '',
  tools: ['web-search', 'file-read'],
  memory: true,
  workspace_key: 'probe-agent',
} as never

const REPORT = {
  deleted: true,
  agent_id: 42,
  agent_name: 'Probe Agent',
  bom: { tool_links: 2, grants: 0, collections: 1, chat_sessions: 0 },
  archived_path: '/home/user/Projects/cogitate/agents/.archived/probe-agent-20260816_000000',
}

function renderMenu(props: { onDelete?: (id: string) => Promise<Record<string, unknown> | null> } = {}) {
  const onDelete = props.onDelete ?? vi.fn().mockResolvedValue(REPORT)
  render(
    <AgentTableActions
      profile={PROFILE}
      onDuplicate={vi.fn()}
      isLoading={false}
      onDelete={onDelete}
    />
  )
  return { onDelete }
}

describe('AgentTableActions — the row menu deletes', () => {
  it('opens the delete dialog with the footprint disclosed', () => {
    renderMenu()
    expect(screen.queryByRole('dialog')).toBeNull()

    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))

    const dialog = screen.getByRole('dialog', { name: 'Delete Probe Agent' })
    expect(dialog.textContent).toContain('2 tool link(s)')
    expect(dialog.textContent).toContain('Workspace folder')
    expect(dialog.textContent).toContain('recoverable')
    expect(dialog.textContent).toContain('Delete permanently')
  })

  it('deletes the row through the page handler on confirm', async () => {
    const { onDelete } = renderMenu()

    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))
    fireEvent.click(screen.getByRole('button', { name: 'Archive' }))

    await waitFor(() => expect(onDelete).toHaveBeenCalledWith('42'))
    expect(onDelete).toHaveBeenCalledTimes(1)
    // The report replaces the question — the same acknowledgement the detail pane shows.
    await waitFor(() => expect(screen.getByText('Profile archived')).toBeTruthy())
    expect(screen.getByText(/probe-agent-20260816_000000/)).toBeTruthy()
  })

  it('closes without deleting on Cancel', () => {
    const { onDelete } = renderMenu()

    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))
    fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))

    expect(onDelete).not.toHaveBeenCalled()
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})
