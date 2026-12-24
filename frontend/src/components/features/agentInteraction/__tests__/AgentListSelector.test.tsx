/**
 * AgentListSelector — the team picker in the chat header.
 *
 * The chat filters the agent dropdown to the selected team, so the auto-select
 * rule decides whether a newly created agent outside every team is reachable:
 * - only a team actually named "Default" is auto-selected;
 * - with no "Default" team the selector stays on "All Agents" (no filter);
 * - the '' sentinel ("All Agents") is an explicit choice and must never be
 *   overridden back to a team.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, waitFor } from '@testing-library/react'

const listCollections = vi.fn()

vi.mock('@/services/domain/CollectionsService', () => ({
  collectionsService: { listCollections: (...args: unknown[]) => listCollections(...args) },
}))

import AgentListSelector from '../AgentListSelector'

const team = (id: string, name: string) => ({
  id,
  name,
  description: '',
  entity_type: 'agent',
  user_key: 'default',
  is_active: true,
  items: [],
  item_count: 0,
  created_at: '',
  updated_at: '',
})

describe('AgentListSelector auto-select', () => {
  beforeEach(() => {
    listCollections.mockReset()
  })

  it('does not pin the chat to a team when no team is named Default', async () => {
    listCollections.mockResolvedValue({
      collections: [team('t-news', 'News Team'), team('t-qa', 'QA Team')],
    })
    const onSelectList = vi.fn()
    render(<AgentListSelector selectedListId={null} onSelectList={onSelectList} />)

    await waitFor(() => expect(listCollections).toHaveBeenCalled())
    // give the effect its chance to fire
    await new Promise(r => setTimeout(r, 20))
    expect(onSelectList).not.toHaveBeenCalled()
  })

  it('auto-selects a team named Default', async () => {
    listCollections.mockResolvedValue({
      collections: [team('t-news', 'News Team'), team('t-default', 'Default')],
    })
    const onSelectList = vi.fn()
    render(<AgentListSelector selectedListId={null} onSelectList={onSelectList} />)

    await waitFor(() => expect(onSelectList).toHaveBeenCalledWith('t-default'))
  })

  it('keeps the All Agents choice (the empty-string sentinel)', async () => {
    listCollections.mockResolvedValue({
      collections: [team('t-news', 'News Team'), team('t-default', 'Default')],
    })
    const onSelectList = vi.fn()
    render(<AgentListSelector selectedListId="" onSelectList={onSelectList} />)

    await waitFor(() => expect(listCollections).toHaveBeenCalled())
    await new Promise(r => setTimeout(r, 20))
    expect(onSelectList).not.toHaveBeenCalled()
  })
})
