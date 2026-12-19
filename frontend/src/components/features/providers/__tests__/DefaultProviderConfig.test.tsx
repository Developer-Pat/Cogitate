import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@/test/test-utils'

vi.mock('@/services/apiClient', () => {
  const client = { get: vi.fn(), post: vi.fn(), put: vi.fn(), delete: vi.fn() }
  return { apiClient: client, default: client }
})

import { apiClient } from '@/services/apiClient'
import { DefaultProviderConfig } from '../DefaultProviderConfig'

// MEASURED ON A FROM-ZERO INSTALL (2026-11-21): this component is also how a fresh install CHOOSES
// its default — there is no `currentProviderId` then — and it used to seed itself with provider `1`
// and the model `llama3.2:latest`. Neither is a guess a component is entitled to make about a
// machine nobody has looked at: the install's own first provider is.
describe('DefaultProviderConfig — an install with no default yet', () => {
  const onProviderChange = vi.fn()
  const onModelChange = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url === '/api/v1/providers/managed') {
        return {
          data: {
            providers: [
              { id: 7, name: 'deepseek', provider_type: 'deepseek', is_active: true, is_default: false },
              { id: 8, name: 'groq', provider_type: 'groq', is_active: true, is_default: false },
            ],
          },
        } as never
      }
      if (url === '/api/v1/providers/managed/7/models') {
        return {
          data: {
            models: [
              { id: 'deepseek-flash', name: 'deepseek-flash', display_name: 'Deepseek Flash', function_calling: true },
            ],
          },
        } as never
      }
      return { data: { models: [] } } as never
    })
  })

  it('takes the install\'s first provider instead of a hardcoded id', async () => {
    render(<DefaultProviderConfig onProviderChange={onProviderChange} onModelChange={onModelChange} />)

    await waitFor(() => {
      expect(onProviderChange).toHaveBeenCalledWith(7, 'deepseek', 'deepseek')
    })
    // the provider select shows what was chosen, and the model list came from THAT provider
    // (a model is never auto-picked: the search box + list are the choice, so the option must be
    // there and the selection must still be empty)
    expect(await screen.findByRole('option', { name: 'Deepseek Flash' })).toBeInTheDocument()
    expect(screen.getByDisplayValue('Select a model...')).toBeInTheDocument()
    expect(apiClient.get).toHaveBeenCalledWith('/api/v1/providers/managed/7/models')
  })

  it('invents no model: the model list is empty until a provider answers', async () => {
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url === '/api/v1/providers/managed') {
        return {
          data: {
            providers: [{ id: 9, name: 'llama', provider_type: 'llama', is_active: true, is_default: false }],
          },
        } as never
      }
      return { data: { models: [] } } as never
    })

    render(<DefaultProviderConfig onProviderChange={onProviderChange} onModelChange={onModelChange} />)

    await waitFor(() => expect(onProviderChange).toHaveBeenCalledWith(9, 'llama', 'llama'))
    // "No models available" is the honest state — never a `llama3.2:latest` nobody chose.
    expect(await screen.findByText('No models available')).toBeInTheDocument()
  })
})

// THE STORED VALUE MUST SURVIVE (2026-11-22). An install's default model can be a string its
// provider's catalogue no longer lists — measured on this box: `deepseek-v4-flash` stored, the
// provider listing `deepseek-flash`. A select with no matching option renders BLANK, so the first
// Save would silently replace a working model string with whatever the reader picked next.
describe('DefaultProviderConfig — a stored model the catalogue does not list', () => {
  const onProviderChange = vi.fn()
  const onModelChange = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url === '/api/v1/providers/managed') {
        return {
          data: {
            providers: [
              { id: 7, name: 'deepseek', provider_type: 'deepseek', is_active: true, is_default: true },
            ],
          },
        } as never
      }
      if (url === '/api/v1/providers/managed/7/models') {
        return {
          data: {
            models: [
              { id: 'deepseek-flash', name: 'deepseek-flash', display_name: 'Deepseek Flash', function_calling: true },
            ],
          },
        } as never
      }
      return { data: { models: [] } } as never
    })
  })

  it('offers the stored model as an option, marked current', async () => {
    render(
      <DefaultProviderConfig
        currentProviderId={7}
        currentProviderName="deepseek"
        currentModel="deepseek-v4-flash"
        onProviderChange={onProviderChange}
        onModelChange={onModelChange}
      />
    )

    await waitFor(() => {
      expect(screen.getByRole('option', { name: /deepseek-v4-flash \(current\)/ })).toBeTruthy()
    })
  })
})

// THE PICKER WRITES THE SLUG, AND THE LIST IS FILTERED BEFORE IT IS DRAWN (2026-12-08).
//
// OpenRouter's catalogue is ~476 rows and its `name` is a DISPLAY string ("Google: Gemma 4 31B
// (free)"). That string used to be this select's value, so the row's `config.default_model` held
// a sentence no handler can dial — measured on the first genuine install: chat answered from the
// previous model while the page showed the new pick. 13 of those 476 are free AND tool-capable,
// and they are the rows a stranger at Setup needs to find.
describe('DefaultProviderConfig — the slug, and the facets', () => {
  const onProviderChange = vi.fn()
  const onModelChange = vi.fn()

  const catalogue = [
    {
      id: 'google/gemma-4-31b-it:free',
      name: 'Google: Gemma 4 31B (free)',
      display_name: 'Google: Gemma 4 31B (free)',
      context_length: 32768,
      is_free: true,
      supported_parameters: ['tools', 'tool_choice'],
    },
    {
      id: 'deepseek/deepseek-v4-flash',
      name: 'DeepSeek: V4 Flash',
      display_name: 'DeepSeek: V4 Flash',
      context_length: 1048576,
      is_free: false,
      supported_parameters: ['tools'],
    },
    {
      id: 'meta/muse-ember-1.1:free',
      name: 'Meta: Muse Ember',
      display_name: 'Meta: Muse Ember',
      context_length: 8192,
      is_free: true,
      supported_parameters: ['max_tokens'],
    },
  ]

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url === '/api/v1/providers/managed') {
        return {
          data: {
            providers: [
              { id: 2, name: 'openrouter', provider_type: 'openrouter', is_active: true, is_default: true },
            ],
          },
        } as never
      }
      if (url === '/api/v1/providers/managed/2/models') {
        return { data: { models: catalogue } } as never
      }
      return { data: { models: [] } } as never
    })
  })

  async function renderPicker() {
    render(<DefaultProviderConfig onProviderChange={onProviderChange} onModelChange={onModelChange} />)
    await waitFor(() => expect(screen.getByLabelText('Model')).toBeInTheDocument())
    return screen.getByLabelText('Model') as HTMLSelectElement
  }

  it('hands back the model ID, never the display label', async () => {
    const select = await renderPicker()

    fireEvent.change(select, { target: { value: 'google/gemma-4-31b-it:free' } })

    expect(onModelChange).toHaveBeenCalledWith('google/gemma-4-31b-it:free')
    // the label is what the reader SEES; the value is what gets stored
    expect(screen.getByRole('option', { name: /Google: Gemma 4 31B \(free\)/ })).toHaveValue(
      'google/gemma-4-31b-it:free'
    )
  })

  it('"Tools only" keeps the models that declare tools', async () => {
    const select = await renderPicker()
    expect(select.querySelectorAll('option')).toHaveLength(4) // prompt + 3 models

    fireEvent.click(screen.getByLabelText('Tools only'))

    const options = Array.from(select.querySelectorAll('option')).map((o) => o.value)
    expect(options).toEqual(['', 'google/gemma-4-31b-it:free', 'deepseek/deepseek-v4-flash'])
    expect(screen.getByText('2 of 3 models match')).toBeInTheDocument()
  })

  it('"Free only" and a context floor narrow together', async () => {
    const select = await renderPicker()

    fireEvent.click(screen.getByLabelText('Free only'))
    fireEvent.change(screen.getByLabelText('Minimum context'), { target: { value: '32000' } })

    const options = Array.from(select.querySelectorAll('option')).map((o) => o.value)
    expect(options).toEqual(['', 'google/gemma-4-31b-it:free'])
  })

  it('keeps a selected model offered even when a filter hides it', async () => {
    const select = await renderPicker()

    fireEvent.change(select, { target: { value: 'meta/muse-ember-1.1:free' } })
    fireEvent.click(screen.getByLabelText('Tools only'))

    // the selection survives, so the next Save cannot silently replace it
    expect((screen.getByLabelText('Model') as HTMLSelectElement).value).toBe('meta/muse-ember-1.1:free')
    expect(screen.getByRole('option', { name: /meta\/muse-ember-1\.1:free \(selected\)/ })).toBeInTheDocument()
  })
})

// TILDE ALIASES ARE NOT OFFERED (2026-12-17, C1). OpenRouter lists "latest" alias ids that start
// with a tilde (`~z-ai/glm-flash-latest`) — a moving target the vendor re-points under whoever
// pinned it. The list does not offer them; a stored one survives as the "(current)" option, and
// its label drops the routing tilde.
describe('DefaultProviderConfig — tilde alias ids', () => {
  const onProviderChange = vi.fn()
  const onModelChange = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(apiClient.get).mockImplementation(async (url: string) => {
      if (url === '/api/v1/providers/managed') {
        return {
          data: {
            providers: [
              { id: 1, name: 'openrouter', provider_type: 'openrouter', is_active: true, is_default: true },
            ],
          },
        } as never
      }
      if (url === '/api/v1/providers/managed/1/models') {
        return {
          data: {
            models: [
              { id: '~z-ai/glm-flash-latest', name: 'Z-AI: GLM Flash Latest', function_calling: true },
              { id: 'z-ai/glm-5.3', name: 'Z-AI: GLM 5.3', function_calling: true },
            ],
          },
        } as never
      }
      return { data: { models: [] } } as never
    })
  })

  it('hides the aliases and keeps a stored one as the current option, tilde dropped from the label', async () => {
    render(
      <DefaultProviderConfig
        currentProviderId={1}
        currentProviderName="openrouter"
        currentModel="~z-ai/glm-flash-latest"
        onProviderChange={onProviderChange}
        onModelChange={onModelChange}
      />
    )

    await screen.findByRole('option', { name: /Z-AI: GLM 5\.3/ })
    // the alias is NOT in the offered list...
    expect(screen.queryByRole('option', { name: /GLM Flash Latest/ })).toBeNull()
    // ...but the stored alias survives, labelled without the tilde, with its EXACT value
    const current = screen.getByRole('option', { name: /z-ai\/glm-flash-latest \(current\)/ })
    expect(current.getAttribute('value')).toBe('~z-ai/glm-flash-latest')
    // and the count says what is offered (1 of the 2 rows)
    expect(screen.getByText('1 models')).toBeInTheDocument()
  })
})
