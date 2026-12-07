/**
 * TeamToolsTab — the toolbar's toolkit grouping (comp 133).
 *
 * Toolbox rows carry the toolkit as `source_id`; the tab groups by it so one toolkit reads as ONE entry
 * with a single remove action, beside the direct tools' individual rows.
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, waitFor, cleanup } from '@testing-library/react'
import { TeamToolsTab } from '../TeamToolsTab'
import type { Team, TeamTool } from '@/types/team_tools'

vi.mock('@/services/domain/CollectionsService', () => ({
  collectionsService: {
    getCollection: vi.fn(),
  },
}))

import { collectionsService } from '@/services/domain/CollectionsService'

const row = (over: Partial<TeamTool>): TeamTool => ({
  id: over.id ?? 'row-1',
  team_id: 'team-1',
  tool_id: over.tool_id ?? 'tool-1',
  source_type: over.source_type ?? 'direct',
  source_id: over.source_id ?? null,
  priority: 0,
  is_active: true,
  config: {},
  created_at: '',
  updated_at: '',
  tool: { id: over.tool_id ?? 'tool-1', name: 'Probe Tool', slug: 'probe', description: '', icon: null, color: null, is_active: true },
})

const team = {
  id: 'team-1',
  name: 'Test Crew',
  user_key: 'default',
  description: null,
  entity_type: 'agent',
  color: '#3B82F6',
  icon: 'folder',
  is_active: true,
  created_at: '',
  updated_at: '',
  members: [],
  tools: [
    row({ id: 'direct-1', tool_id: 'tool-1', source_type: 'direct' }),
    row({ id: 'kit-a-1', tool_id: 'tool-2', source_type: 'toolbox', source_id: 'kit-a' }),
    row({ id: 'kit-b-1', tool_id: 'tool-3', source_type: 'toolbox', source_id: 'kit-b' }),
  ],
} as unknown as Team

const noop = async () => {}

describe('TeamToolsTab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(collectionsService.getCollection).mockResolvedValue({ name: 'Kit Name' } as never)
  })

  afterEach(() => {
    cleanup()
  })

  it('groups toolbox rows by their toolkit instead of listing them flat', async () => {
    render(
      <TeamToolsTab team={team} onAddTools={noop} onAddToolboxes={noop} onRemoveTool={noop} onRemoveToolbox={noop} />,
    )

    expect(screen.getByText(/Toolkits \(2 · 2 tools\)/)).toBeTruthy()
    expect(screen.getAllByText('Remove toolkit')).toHaveLength(2)
    await waitFor(() => {
      expect(screen.getAllByText('Kit Name')).toHaveLength(2)
    })
  })

  it('removes a whole toolkit through its own action', async () => {
    const onRemoveToolbox = vi.fn().mockResolvedValue(undefined)
    render(
      <TeamToolsTab team={team} onAddTools={noop} onAddToolboxes={noop} onRemoveTool={noop} onRemoveToolbox={onRemoveToolbox} />,
    )

    const [first] = screen.getAllByText('Remove toolkit')
    first.click()

    await waitFor(() => {
      expect(onRemoveToolbox).toHaveBeenCalledTimes(1)
    })
    expect(onRemoveToolbox.mock.calls[0][0]).toMatch(/^kit-/)
  })
})
