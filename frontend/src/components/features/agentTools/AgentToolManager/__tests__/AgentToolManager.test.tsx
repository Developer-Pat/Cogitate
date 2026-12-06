// TWO CONTRACTS on the agent's tool table:
//  1. a priority edit is written ONCE, when the field is left — it used to fire a PUT per keystroke;
//  2. a refused write reaches the user — every handler's catch was a console line, so the toggle or
//     priority simply did nothing.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

const mocks = vi.hoisted(() => ({
  listAgentTools: vi.fn(),
  enableToolForAgent: vi.fn(),
  disableToolForAgent: vi.fn(),
  updateAgentTool: vi.fn(),
  disableAllToolsForAgent: vi.fn(),
  listTools: vi.fn(),
  logError: vi.fn(),
  addError: vi.fn(),
  addSuccess: vi.fn(),
}))

vi.mock('@/services/domain/AgentToolService', () => ({
  agentToolService: {
    listAgentTools: mocks.listAgentTools,
    enableToolForAgent: mocks.enableToolForAgent,
    disableToolForAgent: mocks.disableToolForAgent,
    updateAgentTool: mocks.updateAgentTool,
    disableAllToolsForAgent: mocks.disableAllToolsForAgent,
  },
}))

vi.mock('@/services/domain/ToolService', () => ({
  toolService: { listTools: mocks.listTools },
}))

vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: { error: mocks.logError, info: vi.fn(), warning: vi.fn(), debug: vi.fn() },
}))

vi.mock('@/stores/notificationStore', () => ({
  useNotificationStore: {
    getState: () => ({ addError: mocks.addError, addSuccess: mocks.addSuccess }),
  },
}))

import { AgentToolManager } from '../AgentToolManager'

const catalogTool = {
  id: 't1',
  name: 'wiki_lookup',
  slug: 'wiki-lookup',
  description: 'Read the project wiki',
  version: '1.0.0',
  category_id: null,
  provider: null,
  type: null,
  config_schema: {},
  endpoint: null,
  timeout_ms: 1000,
  requires_auth: false,
  icon: 'book',
  color: null,
  tags: ['docs'],
  is_active: true,
  is_builtin: true,
  capability: 'read',
  usage_count: 0,
  created_at: '',
  updated_at: '',
  category: null,
}

const association = {
  id: 'a1',
  agent_id: '3',
  tool_id: 't1',
  is_enabled: true,
  priority: 5,
  config: {},
  created_at: '',
  updated_at: '',
  tool: {
    id: 't1',
    name: 'wiki_lookup',
    slug: 'wiki-lookup',
    description: 'Read the project wiki',
    icon: 'book',
    color: null,
    category: null,
    config_schema: {},
  },
}

const priorityField = () => screen.getByRole('spinbutton') as HTMLInputElement

describe('AgentToolManager writes', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mocks.listAgentTools.mockResolvedValue({ tools: [association], total: 1 })
    mocks.listTools.mockResolvedValue({ tools: [catalogTool], total: 1 })
    mocks.updateAgentTool.mockResolvedValue(association)
  })

  it('writes the priority once, when the field is left — not per keystroke', async () => {
    render(<AgentToolManager agentId="3" />)
    const field = await waitFor(() => priorityField())

    fireEvent.change(field, { target: { value: '4' } })
    fireEvent.change(field, { target: { value: '42' } })
    expect(mocks.updateAgentTool).not.toHaveBeenCalled()

    fireEvent.blur(field)

    await waitFor(() => expect(mocks.updateAgentTool).toHaveBeenCalledTimes(1))
    expect(mocks.updateAgentTool).toHaveBeenCalledWith('3', 't1', { priority: 42 })
  })

  it('leaves an unchanged priority alone', async () => {
    render(<AgentToolManager agentId="3" />)
    const field = await waitFor(() => priorityField())

    fireEvent.blur(field)

    expect(mocks.updateAgentTool).not.toHaveBeenCalled()
  })

  it('reports a refused priority write instead of swallowing it', async () => {
    mocks.updateAgentTool.mockRejectedValue(new Error('Priority out of range'))
    render(<AgentToolManager agentId="3" />)
    const field = await waitFor(() => priorityField())

    fireEvent.change(field, { target: { value: '999' } })
    fireEvent.blur(field)

    await waitFor(() =>
      expect(mocks.addError).toHaveBeenCalledWith('Could not change the priority', 'Priority out of range'),
    )
    expect(mocks.logError).toHaveBeenCalled()
  })
})
