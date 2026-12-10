/**
 * LocalLLMTab — the first-run local door's SCREEN.
 *
 * What is pinned here is what the tab is allowed to SAY, because each of these is a way it could
 * quietly mislead a stranger:
 *
 *  - **the honest fourth state.** A server that answers with an empty catalogue is "running,
 *    nothing pulled yet" — not a failure and not a model picker with no options.
 *  - **the answer is the server's.** The picker's options are the names the server listed, and the
 *    adopt press sends the chosen one — no model name is invented on this side.
 *  - **a configured server is named, not duplicated.** `configured_as` says which row already
 *    lives at that address.
 *  - **the typed address is the LAN door.** It asks the read with `?base_url=&provider_type=`, and
 *    the candidate that came back is marked as the address the user typed.
 *  - **an unanswered probe is not a verdict.** A failed read says the check did not answer.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'

const discoverLocal = vi.fn()
const adoptLocalModel = vi.fn()

vi.mock('@/services/domains/providers/discoveryService', async () => {
  const actual = await vi.importActual<typeof import('@/services/domains/providers/discoveryService')>(
    '@/services/domains/providers/discoveryService',
  )
  return {
    ...actual,
    discoverLocal: (...args: unknown[]) => discoverLocal(...args),
    adoptLocalModel: (...args: unknown[]) => adoptLocalModel(...args),
  }
})

vi.mock('@/hooks/useProviderConfig', () => ({
  useProviderConfig: () => ({
    providers: [],
    loading: false,
    error: null,
    createProvider: vi.fn(),
    updateProvider: vi.fn(),
    deleteProvider: vi.fn(),
    setApiKey: vi.fn(),
    testProvider: vi.fn(),
    refreshProviders: vi.fn(),
  }),
}))

import LocalLLMTab from '../LocalLLMTab'
import type { LocalDiscovery } from '@/services/domains/providers/discoveryService'

const candidate = (over: Partial<LocalDiscovery['candidates'][number]> = {}) => ({
  provider_type: 'ollama',
  base_url: 'http://localhost:11434',
  source: 'default' as const,
  state: 'healthy' as const,
  models: ['llama3.2'],
  configured_as: null,
  ...over,
})

const discovery = (over: Partial<LocalDiscovery> = {}): LocalDiscovery => ({
  candidates: [candidate()],
  running: ['ollama'],
  generated_at: '2026-12-09T00:00:00Z',
  ...over,
})

beforeEach(() => {
  discoverLocal.mockReset()
  adoptLocalModel.mockReset()
})

describe('LocalLLMTab', () => {
  it('says nothing answered on this machine, and still tells a stranger how to start one', async () => {
    discoverLocal.mockResolvedValue(
      discovery({
        candidates: [
          candidate({ state: 'down' }),
          candidate({ provider_type: 'llama', base_url: 'http://127.0.0.1:8080/v1', state: 'down', models: [] }),
        ],
        running: [],
      }),
    )
    render(<LocalLLMTab />)
    expect(await screen.findByText('Nothing answered on this machine.')).toBeTruthy()
    expect(screen.getByText(/ollama serve/)).toBeTruthy()
  })

  it('renders a running server’s own model list and adopts the one chosen', async () => {
    discoverLocal.mockResolvedValue(
      discovery({ candidates: [candidate({ models: ['llama3.2', 'qwen2.5:7b'] })] }),
    )
    adoptLocalModel.mockResolvedValue({
      adopted: { provider_type: 'ollama', base_url: 'http://localhost:11434', model: 'qwen2.5:7b' },
      log: ['provider: ollama (row #1)'],
      readiness: { ready: true, remaining: 0, items: [] },
    })
    render(<LocalLLMTab />)

    const select = (await screen.findByLabelText('Model the server lists')) as HTMLSelectElement
    expect(Array.from(select.options).map((o) => o.value)).toEqual(['llama3.2', 'qwen2.5:7b'])

    fireEvent.change(select, { target: { value: 'qwen2.5:7b' } })
    fireEvent.click(screen.getByRole('button', { name: 'Use this model' }))

    await waitFor(() =>
      expect(adoptLocalModel).toHaveBeenCalledWith({
        provider_type: 'ollama',
        base_url: 'http://localhost:11434',
        model: 'qwen2.5:7b',
      }),
    )
    expect(await screen.findByText('provider: ollama (row #1)')).toBeTruthy()
  })

  it('calls a running server with no models "running, nothing pulled yet" — not a failure', async () => {
    discoverLocal.mockResolvedValue(discovery({ candidates: [candidate({ models: [] })] }))
    render(<LocalLLMTab />)
    expect(await screen.findByText(/lists no models yet/)).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Use this model' })).toBeNull()
  })

  it('names the row already at that address instead of offering a duplicate', async () => {
    discoverLocal.mockResolvedValue(
      discovery({ candidates: [candidate({ configured_as: 'ollama' })] }),
    )
    render(<LocalLLMTab />)
    expect(await screen.findByText(/Already configured as “ollama”/)).toBeTruthy()
  })

  it('dials the typed address and marks what came back as the typed one', async () => {
    discoverLocal.mockResolvedValueOnce(
      discovery({
        candidates: [candidate({ state: 'down', models: [] })],
        running: [],
      }),
    )
    render(<LocalLLMTab />)
    await screen.findByText('Nothing answered on this machine.')

    discoverLocal.mockResolvedValueOnce(
      discovery({
        candidates: [
          candidate({ state: 'down', models: [] }),
          candidate({
            base_url: 'http://192.168.0.10:11434',
            source: 'typed',
            models: ['mistral:7b'],
          }),
        ],
        running: ['ollama'],
      }),
    )

    fireEvent.change(screen.getByLabelText('Address'), {
      target: { value: 'http://192.168.0.10:11434' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Check this address' }))

    await waitFor(() =>
      expect(discoverLocal).toHaveBeenLastCalledWith({
        base_url: 'http://192.168.0.10:11434',
        provider_type: 'ollama',
      }),
    )
    expect(await screen.findByText('you typed this')).toBeTruthy()
    expect(screen.getByText('mistral:7b')).toBeTruthy()
  })

  it('refuses an address without a scheme before dialling anything', async () => {
    discoverLocal.mockResolvedValue(discovery({ candidates: [], running: [] }))
    render(<LocalLLMTab />)
    await screen.findByText('Nothing answered on this machine.')

    fireEvent.change(screen.getByLabelText('Address'), { target: { value: '192.168.0.10:11434' } })
    fireEvent.click(screen.getByRole('button', { name: 'Check this address' }))

    expect(await screen.findByText(/must start with http/)).toBeTruthy()
    expect(discoverLocal).toHaveBeenCalledTimes(1)
  })

  it('reports a failed probe as a failed probe, not as an empty machine', async () => {
    discoverLocal.mockRejectedValue(new Error('Local discovery failed: NETWORK_ERROR — no answer'))
    render(<LocalLLMTab />)
    expect(await screen.findByText(/Nothing here is a verdict about this machine/)).toBeTruthy()
    expect(screen.queryByText('Nothing answered on this machine.')).toBeNull()
  })

  it('states the two copy facts: a local model answers chat, and Exa is unaffected', async () => {
    discoverLocal.mockResolvedValue(discovery({ candidates: [], running: [] }))
    render(<LocalLLMTab />)
    expect(await screen.findByText(/A local model answers chat/)).toBeTruthy()
    expect(screen.getByText('Exa is unaffected.')).toBeTruthy()
  })
})
