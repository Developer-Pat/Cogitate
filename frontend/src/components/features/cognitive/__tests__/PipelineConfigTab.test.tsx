// THE INSPECTOR CONTRACT (D1, ruled A): the Pipeline tab shows what a profile's turns
// actually run with, and edits nothing. The memory row is the regression pin — it used to
// render 'default' for every profile while the backend ran the profile's own strategy.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  getComponents: vi.fn(),
  getMemoryProfile: vi.fn(),
  logError: vi.fn(),
}))

vi.mock('@/services/domain/CognitiveProfileService', () => ({
  cognitiveProfileService: { list: mocks.list, getComponents: mocks.getComponents },
}))

vi.mock('@/services/domain/MemoryProfileService', () => ({
  memoryProfileService: { get: mocks.getMemoryProfile },
}))

vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: { error: mocks.logError },
}))

vi.mock('@/stores/settingsStore', () => ({
  useSettingsStore: Object.assign(
    (selector: (s: unknown) => unknown) =>
      selector({ settings: { general: { showPipelineIndicators: false } } }),
    {
      getState: () => ({
        settings: { general: { showPipelineIndicators: false } },
        updateSettings: vi.fn(),
      }),
    },
  ),
}))

import PipelineConfigTab from '../PipelineConfigTab'

const chatSkill = {
  id: 8,
  name: 'chat-skill',
  description: null,
  context_builder: 'skill_aware',
  executor: 'hybrid',
  response_formatter: 'direct_yield',
  memory_profile_id: 2,
  memory_profile_name: 'stateless',
  is_builtin: false,
}

const noMemoryProfile = {
  ...chatSkill,
  id: 3,
  name: 'research-std',
  context_builder: 'augmented',
  memory_profile_id: null,
  memory_profile_name: null,
}

const statelessMemoryProfile = {
  id: 2,
  name: 'stateless',
  description: 'No memory — stateless operation',
  strategy: 'noop',
  window_size: 0,
  persistence: 'memory',
  compaction_threshold: null,
  summarization: false,
  is_builtin: true,
}

const selectProfile = async (id: number) => {
  const select = await screen.findByLabelText(/Cognitive Profile/)
  // The select is disabled while the profile list loads; a change fired on it would be dropped.
  await waitFor(() => expect(select).not.toBeDisabled())
  fireEvent.change(select, { target: { value: String(id) } })
}

// The wording now arrives from the backend catalog (the registries' own descriptions),
// so the mock serves what the route serves.
const catalog = {
  components: [
    {
      key: 'context_builder',
      label: 'Context Builder',
      strategies: [
        { name: 'default', description: 'Standard context assembly from session history' },
        { name: 'augmented', description: 'Enhanced context with RAG and external sources' },
        { name: 'minimal', description: 'Only current message + system prompt, no history' },
        { name: 'skill_aware', description: 'Injects skills from global and per-agent skill files' },
      ],
    },
    {
      key: 'executor',
      label: 'Executor',
      strategies: [
        { name: 'default', description: 'Standard LLM call with tool execution (LiteLLM)' },
        { name: 'fast', description: 'Single-pass, low tokens, no history. Optimized for speed' },
        { name: 'hybrid', description: 'Two-pass: fast shallow then deep reasoning when needed' },
        { name: 'stub', description: 'Test stub - no real LLM call' },
      ],
    },
    {
      key: 'memory_manager',
      label: 'Memory Manager',
      strategies: [
        { name: 'default', description: 'In-memory sliding window (50 turns)' },
        { name: 'kv_store', description: 'Persistent key-value memory across sessions' },
        { name: 'noop', description: 'Stateless - no memory stored or retrieved' },
      ],
    },
    {
      key: 'response_formatter',
      label: 'Response Formatter',
      strategies: [
        { name: 'default', description: 'Pass-through response formatting' },
        { name: 'direct_yield', description: 'Return raw LLM output, no post-processing' },
        { name: 'structured', description: 'Validate and enforce JSON schema output' },
      ],
    },
  ],
}

describe('the Pipeline inspector tab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mocks.list.mockResolvedValue([chatSkill, noMemoryProfile])
    mocks.getComponents.mockResolvedValue(catalog)
    mocks.getMemoryProfile.mockResolvedValue(statelessMemoryProfile)
  })

  it('asks for a profile before it shows anything', async () => {
    render(<PipelineConfigTab />)

    expect(
      await screen.findByText(/Choose a profile to see the strategies/),
    ).toBeInTheDocument()
    expect(mocks.getMemoryProfile).not.toHaveBeenCalled()
  })

  it('shows the strategies the chosen profile runs with', async () => {
    render(<PipelineConfigTab />)
    await selectProfile(8)

    expect(await screen.findByText('skill_aware')).toBeInTheDocument()
    expect(screen.getByText('hybrid')).toBeInTheDocument()
    expect(screen.getByText('direct_yield')).toBeInTheDocument()
    expect(
      screen.getByText('Injects skills from global and per-agent skill files'),
    ).toBeInTheDocument()
  })

  it("shows the profile's memory strategy, NOT 'default'", async () => {
    render(<PipelineConfigTab />)
    await selectProfile(8)

    expect(await screen.findByText('noop')).toBeInTheDocument()
    expect(screen.getByText('Memory profile: stateless')).toBeInTheDocument()
    expect(
      await screen.findByText('Stateless - no memory stored or retrieved'),
    ).toBeInTheDocument()
    expect(screen.queryByText('default')).toBeNull()
  })

  it('falls back to default, and says so, when no memory profile is linked', async () => {
    render(<PipelineConfigTab />)
    await selectProfile(3)

    expect(await screen.findByText('augmented')).toBeInTheDocument()
    expect(screen.getByText('default')).toBeInTheDocument()
    expect(
      screen.getByText(/No memory profile linked — the pipeline falls back to default/),
    ).toBeInTheDocument()
    expect(mocks.getMemoryProfile).not.toHaveBeenCalled()
  })

  it('offers no editable strategy control — the profile picker is the only select', async () => {
    render(<PipelineConfigTab />)
    await selectProfile(8)
    await screen.findByText('noop')

    expect(screen.getAllByRole('combobox')).toHaveLength(1)
    expect(screen.queryByRole('button', { name: /Reset to Defaults/ })).toBeNull()
  })
})
