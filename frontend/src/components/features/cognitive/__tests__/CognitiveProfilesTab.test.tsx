// THE OVERWRITE CONTRACT: a strategy select offers what the backend catalog lists, plus
// the row's OWN stored value — and Save writes back whatever the select shows. The bug this
// pins: the option list was typed into the TSX and had lost `skill_aware`, so opening
// `system-admin` (7) or `chat-skill` (8) rendered `default` and saving wrote it over.
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react'

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  create: vi.fn(),
  update: vi.fn(),
  remove: vi.fn(),
  getComponents: vi.fn(),
  listMemory: vi.fn(),
  logError: vi.fn(),
}))

vi.mock('@/services/domain/CognitiveProfileService', () => ({
  cognitiveProfileService: {
    list: mocks.list,
    create: mocks.create,
    update: mocks.update,
    delete: mocks.remove,
    getComponents: mocks.getComponents,
  },
}))

vi.mock('@/services/domain/MemoryProfileService', () => ({
  memoryProfileService: { list: mocks.listMemory },
}))

vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: { error: mocks.logError },
}))

import CognitiveProfilesTab from '../CognitiveProfilesTab'

const slot = (key: string, label: string, names: string[]) => ({
  key,
  label,
  strategies: names.map((name) => ({ name, description: `${name} does ${key} things` })),
})

const catalog = {
  components: [
    slot('context_builder', 'Context Builder', ['default', 'augmented', 'minimal', 'skill_aware']),
    slot('executor', 'Executor', ['default', 'fast', 'hybrid', 'stub']),
    slot('memory_manager', 'Memory Manager', ['default', 'kv_store', 'noop']),
    slot('response_formatter', 'Response Formatter', ['default', 'direct_yield', 'structured']),
  ],
}

const profile = (over: Record<string, unknown>) => ({
  id: 1,
  name: 'p',
  description: null,
  context_builder: 'default',
  executor: 'default',
  response_formatter: 'default',
  memory_profile_id: null,
  memory_profile_name: null,
  is_builtin: false,
  ...over,
})

const chatSkill = profile({ id: 8, name: 'chat-skill', context_builder: 'skill_aware', executor: 'hybrid' })
const systemAdmin = profile({ id: 7, name: 'system-admin', context_builder: 'skill_aware' })

const openEditFor = async (rowName: string) => {
  const row = (await screen.findByText(rowName)).closest('tr') as HTMLElement
  fireEvent.click(within(row).getByRole('button', { name: 'Edit' }))
  return row
}

/** The select the Save handler reads for a row — found the same way the handler finds it. */
const contextSelectFor = (id: number) =>
  document.getElementById(`ce-cb-${id}`) as HTMLSelectElement

describe('the Cognitive Profiles tab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mocks.list.mockResolvedValue([chatSkill, systemAdmin])
    mocks.listMemory.mockResolvedValue([])
    mocks.getComponents.mockResolvedValue(catalog)
    mocks.update.mockResolvedValue(chatSkill)
  })

  it("shows the row's own context builder — including skill_aware", async () => {
    render(<CognitiveProfilesTab />)
    await openEditFor('chat-skill')

    expect(contextSelectFor(8).value).toBe('skill_aware')
  })

  it('saves an untouched row back with its own value, not the first option', async () => {
    render(<CognitiveProfilesTab />)
    const row = await openEditFor('chat-skill')

    fireEvent.click(within(row).getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(1))
    const [id, payload] = mocks.update.mock.calls[0]
    expect(id).toBe(8)
    expect(payload.context_builder).toBe('skill_aware')
    expect(payload.executor).toBe('hybrid')
  })

  it('still offers a stored value the catalog does not list, and writes it back', async () => {
    // A row written by a backend that knows a strategy this build's catalog does not.
    mocks.list.mockResolvedValue([profile({ id: 12, name: 'experimental', context_builder: 'plasma' })])
    render(<CognitiveProfilesTab />)
    const row = await openEditFor('experimental')

    const select = contextSelectFor(12)
    expect(select.value).toBe('plasma')
    expect(within(select).getByRole('option', { name: 'plasma' })).toBeInTheDocument()

    fireEvent.click(within(row).getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(1))
    expect(mocks.update.mock.calls[0][1].context_builder).toBe('plasma')
  })

  it('renders the create form from the catalog, not a list of its own', async () => {
    render(<CognitiveProfilesTab />)
    await screen.findByText('chat-skill')
    fireEvent.click(screen.getByRole('button', { name: '+ New Profile' }))

    const [contextSelect, executorSelect] = screen.getAllByRole('combobox')
    const contextNames = within(contextSelect)
      .getAllByRole('option')
      .map((option) => (option as HTMLOptionElement).value)
    expect(contextNames).toEqual(['default', 'augmented', 'minimal', 'skill_aware'])

    const executorNames = within(executorSelect)
      .getAllByRole('option')
      .map((option) => (option as HTMLOptionElement).value)
    expect(executorNames).toEqual(['default', 'fast', 'hybrid', 'stub'])
  })

  it('follows the catalog when it grows — no frontend edit needed', async () => {
    mocks.getComponents.mockResolvedValue({
      components: [
        ...catalog.components.filter((entry) => entry.key !== 'context_builder'),
        slot('context_builder', 'Context Builder', ['default', 'plasma', 'skill_aware']),
      ],
    })

    render(<CognitiveProfilesTab />)
    await screen.findByText('chat-skill')
    fireEvent.click(screen.getByRole('button', { name: '+ New Profile' }))

    const [contextSelect] = screen.getAllByRole('combobox')
    expect(
      within(contextSelect).getByRole('option', { name: 'plasma' }),
    ).toBeInTheDocument()
  })

  // A description is collected on create; without a column and an edit field it could never be read
  // or changed again — only the API could write the field.
  it('shows each profile’s description, and edits it through the row', async () => {
    mocks.list.mockResolvedValue([
      profile({ id: 8, name: 'chat-skill', description: 'Skill-aware chat profile' }),
    ])
    render(<CognitiveProfilesTab />)

    expect(await screen.findByText('Skill-aware chat profile')).toBeInTheDocument()

    const row = await openEditFor('chat-skill')
    const description = document.getElementById('ce-desc-8') as HTMLInputElement
    expect(description.value).toBe('Skill-aware chat profile')

    fireEvent.change(description, { target: { value: 'Skill-aware chat, revised' } })
    fireEvent.click(within(row).getByRole('button', { name: 'Save' }))

    await waitFor(() => expect(mocks.update).toHaveBeenCalledTimes(1))
    expect(mocks.update.mock.calls[0][1].description).toBe('Skill-aware chat, revised')
  })
})
