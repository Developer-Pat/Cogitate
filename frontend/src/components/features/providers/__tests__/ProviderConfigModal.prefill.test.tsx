/**
 * ProviderConfigModal — the DEEP LINK (the first-run local door, design §4f).
 *
 * The Add Provider form has always filled its address from the provider registry once a TYPE is
 * chosen. What it could not do is arrive filled: a caller that has just dialled a server (the
 * Local LLM tab) knows the type and the address, and a form that discards them asks the user to
 * retype the one fact the app just proved.
 *
 * What is pinned:
 *  1. `initial` puts the type and address in the form.
 *  2. The NAME fills from the type — including llama.cpp, which the registry has no address for —
 *     so "arrives filled" is not "arrives mostly filled".
 *  3. With no `initial`, the form behaves as before (ollama, the registry's address).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'

const get = vi.fn()

vi.mock('@/services/apiClient', async () => {
  const actual = await vi.importActual<typeof import('@/services/apiClient')>('@/services/apiClient')
  const client = {
    get: (...args: unknown[]) => get(...args),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
    upload: vi.fn(),
  }
  return { ...actual, apiClient: client, default: client }
})

import ProviderConfigModal from '../ProviderConfigModal'

beforeEach(() => {
  get.mockReset()
  get.mockResolvedValue({
    data: {
      providers: [
        { id: 'ollama', base_url: 'http://localhost:11434' },
        { id: 'openai', base_url: 'https://api.openai.com/v1' },
      ],
    },
  })
})

describe('ProviderConfigModal — arrival state', () => {
  it('opens with the type and address a caller already knows', async () => {
    render(
      <ProviderConfigModal
        provider={null}
        mode="add"
        location="local"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        initial={{ provider_type: 'llama', base_url: 'http://192.168.0.10:8080/v1' }}
      />,
    )

    const url = screen.getByPlaceholderText('e.g., https://api.openai.com/v1') as HTMLInputElement
    await waitFor(() => expect(url.value).toBe('http://192.168.0.10:8080/v1'))
    const type = screen.getByDisplayValue('llama.cpp (Local)') as HTMLSelectElement
    expect(type.value).toBe('llama')
  })

  it('fills the NAME from the caller, even where the registry has no address', async () => {
    render(
      <ProviderConfigModal
        provider={null}
        mode="add"
        location="local"
        onSave={vi.fn()}
        onCancel={vi.fn()}
        initial={{
          provider_type: 'llama',
          base_url: 'http://192.168.0.10:8080/v1',
          name: 'llama-192-168-0-10',
        }}
      />,
    )
    const name = screen.getByPlaceholderText('e.g., openai, ollama') as HTMLInputElement
    await waitFor(() => expect(name.value).toBe('llama-192-168-0-10'))
  })

  it('still defaults to Ollama and the registry address when no initial state is given', async () => {
    render(
      <ProviderConfigModal
        provider={null}
        mode="add"
        location="local"
        onSave={vi.fn()}
        onCancel={vi.fn()}
      />,
    )
    const name = screen.getByPlaceholderText('e.g., openai, ollama') as HTMLInputElement
    await waitFor(() => expect(name.value).toBe('ollama'))
    const url = screen.getByPlaceholderText('e.g., https://api.openai.com/v1') as HTMLInputElement
    await waitFor(() => expect(url.value).toBe('http://localhost:11434'))
  })
})
