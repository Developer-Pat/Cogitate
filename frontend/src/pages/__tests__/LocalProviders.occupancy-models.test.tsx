/**
 * LocalProviders — the Occupancy card's model choice (2026-12-20).
 *
 * What is pinned here is the ruled shape for the local runtime selector (option 1a):
 *
 *  - the card lists what each healthy daemon can RUN (`available_models`), marking the loaded
 *    and install models;
 *  - `Use` opens a confirm that states what it writes (the install's model: chat, capabilities,
 *    default provider, shipped agents) and the one-slot tradeoff (the loaded model unloads);
 *  - confirming calls the ONE local door (`adoptLocalModel`) with the daemon's door `kind` (an
 *    openai-typed llama row is `llama`) and the model chosen;
 *  - a refusal is surfaced as an error notification and the confirm stays open.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@/test/test-utils'

const { fetchLocalOccupancy, adoptLocalModel, refreshProviders } = vi.hoisted(() => ({
  fetchLocalOccupancy: vi.fn(),
  adoptLocalModel: vi.fn(),
  refreshProviders: vi.fn(),
}))

vi.mock('@/services/domains/providers/occupancyService', () => ({
  fetchLocalOccupancy,
}))

vi.mock('@/services/domains/providers/discoveryService', async () => {
  const actual = await vi.importActual<typeof import('@/services/domains/providers/discoveryService')>(
    '@/services/domains/providers/discoveryService',
  )
  return { ...actual, adoptLocalModel }
})

vi.mock('@/hooks/useProviderConfig', () => ({
  useProviderConfig: () => ({
    providers: [],
    loading: false,
    error: null,
    refreshProviders,
    createProvider: vi.fn(),
    updateProvider: vi.fn(),
    deleteProvider: vi.fn(),
    setApiKey: vi.fn(),
    testProvider: vi.fn(),
  }),
}))

import LocalProviders from '../LocalProviders'
import { useNotificationStore } from '@/stores/notificationStore'
import type { LocalOccupancy } from '@/services/domains/providers/occupancyService'

const llamaDaemon = {
  provider_id: 6,
  name: 'llama',
  display_name: 'Llama Server (local llama.cpp)',
  provider_type: 'openai',
  kind: 'llama' as const,
  base_url: 'http://127.0.0.1:8080/v1',
  state: 'healthy' as const,
  loaded_models: ['Bonsai-27B-Q1_0'],
  available_models: ['Bonsai-27B-Q1_0', 'LFM2.5-2.6B-Q4_K_M', 'gemma-3n-E4B-it-Q4_K_M'],
  default_model: 'Bonsai-27B-Q1_0',
}

const ollamaDaemon = {
  provider_id: 1,
  name: 'ollama',
  display_name: 'Ollama (Local)',
  provider_type: 'ollama',
  kind: 'ollama' as const,
  base_url: 'http://localhost:11434',
  state: 'down-by-occupancy' as const,
  loaded_models: [],
  available_models: [],
  default_model: '',
}

const occupancy: LocalOccupancy = {
  daemons: [ollamaDaemon, llamaDaemon],
  running: ['llama'],
  generated_at: '2026-12-20T00:00:00Z',
}

beforeEach(() => {
  fetchLocalOccupancy.mockReset()
  adoptLocalModel.mockReset()
  refreshProviders.mockReset()
  useNotificationStore.setState({ notifications: [] })
  fetchLocalOccupancy.mockResolvedValue(occupancy)
})

describe('LocalProviders — the Occupancy model choice', () => {
  it('lists what a serving daemon can run, with the loaded and install models marked', async () => {
    render(<LocalProviders />)

    const list = await screen.findByLabelText('Models Llama Server (local llama.cpp) can run')
    const rows = Array.from(list.querySelectorAll('li')).map((li) => li.textContent)
    expect(rows[0]).toContain('Bonsai-27B-Q1_0')
    expect(rows[0]).toContain('loaded')
    expect(rows[0]).toContain('install')
    expect(rows[1]).toContain('LFM2.5-2.6B-Q4_K_M')
    expect(rows[2]).toContain('gemma-3n-E4B-it-Q4_K_M')

    // the swapped-out daemon keeps its daemon-level Start control
    expect(screen.getByRole('button', { name: 'Start instead' })).toBeTruthy()
    // one Use press per listed model
    expect(screen.getAllByRole('button', { name: 'Use' })).toHaveLength(3)
  })

  it('confirms the tradeoff, then adopts the chosen model through the local door', async () => {
    adoptLocalModel.mockResolvedValue({
      adopted: {
        provider_type: 'llama',
        base_url: 'http://127.0.0.1:8080/v1',
        model: 'LFM2.5-2.6B-Q4_K_M',
      },
      log: ['provider: llama (row #6)'],
      readiness: { ready: true, remaining: 0, items: [] },
    })
    render(<LocalProviders />)

    await screen.findByLabelText('Models Llama Server (local llama.cpp) can run')
    fireEvent.click(screen.getAllByRole('button', { name: 'Use' })[1])

    expect(
      await screen.findByText('Make LFM2.5-2.6B-Q4_K_M the install’s model?'),
    ).toBeTruthy()
    // the one-slot tradeoff names the loaded model that will unload
    expect(screen.getByText(/holds Bonsai-27B-Q1_0 now, which unloads/)).toBeTruthy()
    // nothing is written before the confirm
    expect(adoptLocalModel).not.toHaveBeenCalled()

    fireEvent.click(screen.getByRole('button', { name: 'Use this model' }))

    await waitFor(() =>
      expect(adoptLocalModel).toHaveBeenCalledWith({
        provider_type: 'llama',
        base_url: 'http://127.0.0.1:8080/v1',
        model: 'LFM2.5-2.6B-Q4_K_M',
      }),
    )
    await waitFor(() =>
      expect(
        useNotificationStore.getState().notifications.some((n) => n.title === 'Model set'),
      ).toBe(true),
    )
    // the occupancy and the provider list are re-read after the write
    await waitFor(() => expect(fetchLocalOccupancy).toHaveBeenCalledTimes(2))
    expect(refreshProviders).toHaveBeenCalled()
  })

  it('reports a refused adopt and keeps the confirm open', async () => {
    adoptLocalModel.mockRejectedValue(new Error('no provider row at that address'))
    render(<LocalProviders />)

    await screen.findByLabelText('Models Llama Server (local llama.cpp) can run')
    fireEvent.click(screen.getAllByRole('button', { name: 'Use' })[0])
    await screen.findByText('Make Bonsai-27B-Q1_0 the install’s model?')
    fireEvent.click(screen.getByRole('button', { name: 'Use this model' }))

    await waitFor(() =>
      expect(
        useNotificationStore
          .getState()
          .notifications.some(
            (n) =>
              n.title === 'Local model not adopted' &&
              n.message === 'no provider row at that address',
          ),
      ).toBe(true),
    )
    expect(screen.getByText('Make Bonsai-27B-Q1_0 the install’s model?')).toBeTruthy()
    expect(fetchLocalOccupancy).toHaveBeenCalledTimes(1)
  })
})
