import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, act, waitFor } from '@testing-library/react'

/**
 * A SESSION BELONGS TO ITS AGENT (2026-11-29, the help-walk defect).
 *
 * The chat page used to let the two drift apart in both directions: switching
 * the agent kept the previous agent's session open (the next send carried the
 * new `profile` into the old conversation), and opening another agent's session
 * kept the dropdown on the current one. These two tests pin the invariant —
 * whenever a session is open, the selected agent is its owner.
 */

vi.mock('@/services/domain/AgentService', () => {
  class AgentService {
    getAgents = vi.fn(async () => [])
    getAgent = vi.fn(async () => null)
    clearCache = vi.fn()
  }
  return { AgentService }
})

import { useAgentSelection } from '../useAgentSelection'
import { useSessionManagement } from '../useSessionManagement'
import { sessionSyncService } from '@/services/sessionSyncService'
import { useCognitiveHubStore } from '@/stores/cognitiveHubStore'
import type { Agent, ConversationSession } from '@/types/agentInteraction'

const bob = { id: '1', name: 'Bob', provider: 'openrouter', model: 'x' } as unknown as Agent
const lois = { id: '2', name: 'Lois', provider: 'ollama_cloud', model: 'y' } as unknown as Agent

function session(agentId: string, id = '77'): ConversationSession {
  return {
    id,
    title: 'A session',
    agentId,
    messages: [],
    createdAt: new Date(),
    updatedAt: new Date(),
    isActive: true,
  } as ConversationSession
}

describe('agent / session ownership', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(sessionSyncService, 'reloadSessionsWithMessages').mockResolvedValue([] as never)
    vi.spyOn(sessionSyncService, 'getSessions').mockResolvedValue([] as never)
    vi.spyOn(sessionSyncService, 'convertToFrontendSession').mockImplementation(
      (s: unknown) => s as never
    )
    const hub = useCognitiveHubStore.getState()
    hub.setAgents([bob, lois])
    hub.setActiveAgent(lois)
    hub.setActiveSession(session('2'))
  })

  it('switching the agent deselects the other agent’s session', async () => {
    const { result } = renderHook(() => useAgentSelection())
    await act(async () => {})

    await act(async () => {
      result.current.selectAgent(bob)
    })

    await waitFor(() => {
      expect(useCognitiveHubStore.getState().activeSession).toBeNull()
    })
    expect(String(useCognitiveHubStore.getState().activeAgent?.id)).toBe('1')
  })

  it('keeping the same agent leaves its session open', async () => {
    const { result } = renderHook(() => useAgentSelection())
    await act(async () => {})

    await act(async () => {
      result.current.selectAgent(lois)
    })

    await waitFor(() => {
      expect(useCognitiveHubStore.getState().activeSession?.id).toBe('77')
    })
  })

  it('opening a session selects the agent that owns it', async () => {
    useCognitiveHubStore.getState().setActiveAgent(bob)
    useCognitiveHubStore.getState().setActiveSession(null)
    vi.spyOn(sessionSyncService, 'getSession').mockResolvedValue(session('2') as never)

    const { result } = renderHook(() => useSessionManagement())
    await act(async () => {})

    await act(async () => {
      await result.current.switchSession(session('2'))
    })

    await waitFor(() => {
      expect(String(useCognitiveHubStore.getState().activeAgent?.id)).toBe('2')
    })
    expect(useCognitiveHubStore.getState().activeSession?.id).toBe('77')
  })
})
