/**
 * THE MODEL'S IDENTITY IS THE PAIR — the agent-profile picker's option value.
 *
 * A curated row's unique key is `(provider_id, model_id)`, so two providers can serve the same
 * model id. The picker's option VALUE must therefore carry the pair (provider, model id), and
 * choosing an option selects both halves; changing the provider alone breaks the pair and clears
 * the model rather than leaving a slug the new provider may not serve.
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fireEvent, render, screen, waitFor, within } from '@/test/test-utils'
import ProfileDetail from '../ProfileDetail'

const { fetchCurated, browseModels, getProviders, getTemplates, getFormState, saveFormState, clearFormState } =
  vi.hoisted(() => ({
    fetchCurated: vi.fn(),
    browseModels: vi.fn(),
    getProviders: vi.fn(),
    getTemplates: vi.fn(),
    getFormState: vi.fn(),
    saveFormState: vi.fn(),
    clearFormState: vi.fn(),
  }))

vi.mock('@/services/domains/providers/curatedModelsService', () => ({
  fetchCuratedModels: fetchCurated,
}))

vi.mock('@/services/domains/providers/modelBrowserService', () => ({
  modelBrowserService: { browseModels },
}))

vi.mock('@/services/domains/providers/providerConfigService', () => ({
  providerConfigService: { getProviders },
}))

vi.mock('@/services/domain/ProfileService', () => ({
  profileService: {
    budgetCeiling: null,
    getTemplates,
    getFormState,
    saveFormState,
    clearFormState,
  },
  budgetReasonLabel: (reason: string | null | undefined) => reason ?? '',
}))

const PROVIDERS = {
  providers: [
    { id: 1, name: 'openrouter', display_name: 'OpenRouter', provider_type: 'openrouter', is_active: true },
    { id: 2, name: 'groq', display_name: 'Groq', provider_type: 'groq', is_active: true },
  ],
  total: 2,
}

/** One curated model id, curated on TWO providers — the collision this picker must not collapse. */
const ON_OPENROUTER = { id: 'shared/model', name: 'Shared (OpenRouter)', provider: 'openrouter', category: 'chat' }
const ON_GROQ = { id: 'shared/model', name: 'Shared (Groq)', provider: 'groq', category: 'chat' }

const PROFILE = {
  id: '42',
  name: 'Probe Agent',
  description: '',
  provider: 'openrouter',
  model: 'shared/model',
  system_prompt: '',
  tools: [],
  memory: false,
  image_url: '',
  cognitive_profile_id: null,
  fallback_enabled: false,
  preferred_providers: [],
}

function renderDetail() {
  const onSave = vi.fn().mockResolvedValue(undefined)
  render(
    <ProfileDetail
      profile={PROFILE as never}
      action="edit"
      onSave={onSave as never}
      onCancel={vi.fn()}
      isSaving={false}
    />,
  )
  return { onSave }
}

async function openProviderTab() {
  fireEvent.click(screen.getByText('Provider Settings'))
  const modelSelect = await screen.findByRole('combobox', { name: 'Model' })
  return {
    providerSelect: screen.getByRole('combobox', { name: 'Provider' }) as HTMLSelectElement,
    modelSelect: modelSelect as HTMLSelectElement,
  }
}

describe('ProfileDetail — the model option value carries the pair (provider, model id)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    getProviders.mockResolvedValue(PROVIDERS)
    getTemplates.mockResolvedValue([])
    getFormState.mockReturnValue({ profileId: null, formData: null, hasUnsavedChanges: false })
    browseModels.mockResolvedValue({ data: null })
    fetchCurated.mockImplementation(async (provider?: string) => {
      if (provider === 'openrouter') return [ON_OPENROUTER, ON_GROQ]
      if (provider === 'groq') return [ON_GROQ]
      return []
    })
  })

  it('two curated rows for one model under two providers are two distinct values, not one', async () => {
    renderDetail()
    const { modelSelect } = await openProviderTab()

    await waitFor(() => {
      const options = within(modelSelect).getAllByRole('option')
      expect(options.length).toBe(3) // placeholder + the two rows
    })

    const options = within(modelSelect).getAllByRole('option')
    expect(options.map((o) => o.getAttribute('value'))).toEqual([
      '',
      'openrouter|shared/model',
      'groq|shared/model',
    ])
    // the selected option is the current (provider, model) pair, not a bare slug
    expect(modelSelect.value).toBe('openrouter|shared/model')
    expect(modelSelect.selectedOptions[0].textContent).toBe('Shared (OpenRouter)')
  })

  it('choosing the option under another provider moves provider AND model together', async () => {
    const { onSave } = renderDetail()
    const { providerSelect, modelSelect } = await openProviderTab()

    await screen.findByRole('option', { name: 'Shared (Groq)' })
    fireEvent.change(modelSelect, { target: { value: 'groq|shared/model' } })

    await waitFor(() => {
      expect(providerSelect.value).toBe('groq')
      expect(modelSelect.value).toBe('groq|shared/model')
    })
    expect(modelSelect.selectedOptions[0].textContent).toBe('Shared (Groq)')

    fireEvent.click(screen.getByRole('button', { name: 'Save Profile' }))
    await waitFor(() => expect(onSave).toHaveBeenCalled())
    const saved = onSave.mock.calls[0][0] as { provider: string; model: string }
    expect(saved.provider).toBe('groq')
    expect(saved.model).toBe('shared/model')
  })

  it('changing the provider clears the model — the slug is not an identity of its own', async () => {
    const { onSave } = renderDetail()
    const { providerSelect } = await openProviderTab()

    await screen.findByRole('option', { name: 'Shared (OpenRouter)' })
    fireEvent.change(providerSelect, { target: { value: 'groq' } })

    const modelSelect = (await screen.findByRole('combobox', { name: 'Model' })) as HTMLSelectElement
    await waitFor(() => expect(modelSelect.value).toBe(''))
    expect(modelSelect.selectedOptions[0].textContent).toBe('Select a model...')
    expect(within(modelSelect).queryByRole('option', { name: 'Shared (OpenRouter)' })).toBeNull()

    // the form no longer holds the old provider's slug — Save refuses on the ground it shows
    fireEvent.click(screen.getByRole('button', { name: 'Save Profile' }))
    expect(await screen.findByText('Model is required')).toBeTruthy()
    expect(onSave).not.toHaveBeenCalled()
  })
})
