/**
 * Agent Chat — the team filter wired in the page (2026-12-29, the team at install).
 *
 *  - a team with NO agents shows NO agents (the old `size === 0 → all agents` hid it);
 *  - picking a team clears a selected agent that is outside the team.
 *
 * The page's hook and the heavy children are mocked; the header's team picker and
 * agent picker are the real components, and the active agent is the real store.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent, within } from '@/test/test-utils'
import { useCognitiveHubStore } from '@/stores/cognitiveHubStore'

const { mocks } = vi.hoisted(() => ({
  mocks: {
    listCollections: vi.fn(),
    getCollectionItems: vi.fn(),
  },
}))

vi.mock('@/services/domain/CollectionsService', () => ({
  collectionsService: {
    listCollections: (...a: unknown[]) => mocks.listCollections(...a),
    getCollectionItems: (...a: unknown[]) => mocks.getCollectionItems(...a),
  },
}))

vi.mock('@/hooks/useAgentInteraction', async () => {
  const { useCognitiveHubStore: store } = await import('@/stores/cognitiveHubStore')
  const agents = [
    {
      id: '2',
      name: 'Bob',
      description: 'Reporter',
      capabilities: [],
      provider: 'deepseek',
      model: 'deepseek-flash',
      parameters: {},
      isAvailable: true,
    },
    {
      id: '3',
      name: 'Lois',
      description: 'Reporter',
      capabilities: [],
      provider: 'deepseek',
      model: 'deepseek-flash',
      parameters: {},
      isAvailable: true,
    },
  ]
  const noop = () => undefined
  return {
    default: () => {
      const selectedAgent = store((s) => s.activeAgent)
      return {
        agents,
        sessions: [],
        state: {
          selectedAgent,
          currentSession: null,
          isStreaming: false,
          isReloadingSessions: false,
        },
        handleAgentSelect: noop,
        handleSendMessage: noop,
        handleSessionSelect: noop,
        handleSessionDelete: noop,
        handleSessionRename: noop,
        handleSessionSmartRename: noop,
        handleGenerateTitle: noop,
        handleImportSession: noop,
        createNewSession: () => null,
        handleReloadSessions: noop,
        handleCloseSession: noop,
        handleDeselectSession: noop,
        handleTossSession: noop,
        handleClearMessages: noop,
        stopStreaming: noop,
      }
    },
  }
})

vi.mock('@/components/features/agentInteraction/ResponseStream', () => ({ default: () => null }))
vi.mock('@/components/features/agentInteraction/ChatInterface', () => ({ default: () => null }))
vi.mock('@/components/features/agentInteraction/SessionManager', () => ({ default: () => null }))
vi.mock('@/components/features/agentInteraction/CognitiveTraceDebugOverlay', () => ({
  default: () => null,
}))
vi.mock('@/components/features/agentInteraction/ExaPromptFlyout', () => ({
  ExaPromptFlyout: () => null,
}))
vi.mock('@/components/help', () => ({ HelpButton: () => null }))
vi.mock('@/hooks/useTracePanel', () => ({ useTracePanel: () => null }))

import Chat from '../AgentInteraction'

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

describe('Agent Chat — the team filter', () => {
  beforeEach(() => {
    sessionStorage.clear()
    mocks.listCollections.mockReset()
    mocks.getCollectionItems.mockReset()
    useCognitiveHubStore.setState({ activeAgent: null })
  })

  it('an empty team shows no agents — not every agent', async () => {
    sessionStorage.setItem('team-selection-store', JSON.stringify({ teamId: 'team-empty' }))
    mocks.listCollections.mockResolvedValue({ collections: [team('team-empty', 'Empty Team')] })
    mocks.getCollectionItems.mockResolvedValue([])

    render(<Chat />)
    await waitFor(() => expect(mocks.getCollectionItems).toHaveBeenCalledWith('team-empty'))

    const selector = document.querySelector('[data-tip="Select an agent"]') as HTMLElement
    fireEvent.click(within(selector).getByRole('button'))
    await waitFor(() => expect(within(selector).getByText(/0 agents/)).toBeTruthy())
    expect(within(selector).queryByText('Bob')).toBeNull()
    expect(within(selector).queryByText('Lois')).toBeNull()
  })

  it('clears a selected agent that is outside the chosen team', async () => {
    sessionStorage.setItem('team-selection-store', JSON.stringify({ teamId: 'team-news' }))
    mocks.listCollections.mockResolvedValue({ collections: [team('team-news', 'Newsroom')] })
    // the team holds Lois (3) only — Bob (2) is selected
    mocks.getCollectionItems.mockResolvedValue([
      { id: 'i1', collection_id: 'team-news', entity_id: '3', entity_type: 'agent', entity_name: 'Lois' },
    ])
    useCognitiveHubStore.setState({
      activeAgent: {
        id: '2',
        name: 'Bob',
        description: 'Reporter',
        capabilities: [],
        provider: 'deepseek',
        model: 'deepseek-flash',
        parameters: {},
        isAvailable: true,
      } as never,
    })

    render(<Chat />)
    await waitFor(() => expect(mocks.getCollectionItems).toHaveBeenCalledWith('team-news'))
    await waitFor(() => expect(useCognitiveHubStore.getState().activeAgent).toBeNull())
  })

  it('keeps a selected agent that IS in the chosen team, and lists only the team', async () => {
    sessionStorage.setItem('team-selection-store', JSON.stringify({ teamId: 'team-news' }))
    mocks.listCollections.mockResolvedValue({ collections: [team('team-news', 'Newsroom')] })
    mocks.getCollectionItems.mockResolvedValue([
      { id: 'i1', collection_id: 'team-news', entity_id: '3', entity_type: 'agent', entity_name: 'Lois' },
    ])
    useCognitiveHubStore.setState({
      activeAgent: {
        id: '3',
        name: 'Lois',
        description: 'Reporter',
        capabilities: [],
        provider: 'deepseek',
        model: 'deepseek-flash',
        parameters: {},
        isAvailable: true,
      } as never,
    })

    render(<Chat />)
    await waitFor(() => expect(mocks.getCollectionItems).toHaveBeenCalledWith('team-news'))
    await waitFor(() => expect(useCognitiveHubStore.getState().activeAgent?.id).toBe('3'))

    fireEvent.click(screen.getByRole('button', { name: /lois/i }))
    await waitFor(() => expect(screen.getByText(/1 agent\b/)).toBeTruthy())
    expect(screen.queryByText('Bob')).toBeNull()
  })
})
