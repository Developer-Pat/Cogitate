// THE INSPECTOR CONTRACT (D1, ruled A): the Pipeline tab shows what a profile's turns
// actually run with, and edits nothing. The memory row is the regression pin — it used to
// render 'default' for every profile while the backend ran the profile's own strategy.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  getMemoryProfile: vi.fn(),
  logError: vi.fn(),
}))

vi.mock('@/services/domain/CognitiveProfileService', () => ({
  cognitiveProfileService: { list: mocks.list },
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

describe('the Pipeline inspector tab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mocks.list.mockResolvedValue([chatSkill, noMemoryProfile])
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
      screen.getByText('Stateless - no memory stored or retrieved'),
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
