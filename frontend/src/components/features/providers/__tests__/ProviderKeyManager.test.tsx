import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor, within } from '@/test/test-utils'

// Mock the apiClient
vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

import { apiClient } from '@/services/apiClient'
import ProviderKeyManager from '../ProviderKeyManager'

const mockRows = {
  providers: [
    { provider_id: 1, provider_name: 'ollama', provider_type: 'ollama', key_source: 'none', has_key: false },
    { provider_id: 2, provider_name: 'openrouter', provider_type: 'openrouter', key_source: 'env', has_key: true },
    { provider_id: 3, provider_name: 'deepseek', provider_type: 'deepseek', key_source: 'env', has_key: true },
  ],
}

/** The row a provider's controls live in — the tab is a table, not a list of cards. */
function rowOf(providerName: string): HTMLElement {
  const cell = screen.getAllByText(providerName)[0]
  return cell.closest('tr') as HTMLElement
}

describe('ProviderKeyManager', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(apiClient.get).mockResolvedValue({ data: mockRows } as never)
  })

  it('renders providers with key-source badges', async () => {
    render(<ProviderKeyManager />)
    await waitFor(() => {
      expect(screen.getAllByText('openrouter').length).toBeGreaterThan(0)
    })
    expect(screen.getAllByText('Env (.env)')).toHaveLength(2)
    expect(screen.getByText('None')).toBeInTheDocument()
  })

  it('says the key goes to .env, not "encrypted at rest"', async () => {
    render(<ProviderKeyManager />)
    await waitFor(() => {
      expect(screen.getAllByText('openrouter').length).toBeGreaterThan(0)
    })
    expect(screen.getByText(/the app's only key store/i)).toBeInTheDocument()
    expect(screen.queryByText(/encrypted at rest/i)).not.toBeInTheDocument()
  })

  it('offers Clear on an env key — the reachable door the tab was missing', async () => {
    render(<ProviderKeyManager />)
    await waitFor(() => {
      expect(screen.getAllByText('openrouter').length).toBeGreaterThan(0)
    })
    // env rows rendered Rotate with no Clear at all, so DELETE /managed/{id}/key had no door.
    expect(within(rowOf('openrouter')).getByText('Clear')).toBeInTheDocument()
  })

  it('opens the rotate modal on an env key and writes it', async () => {
    vi.mocked(apiClient.put).mockResolvedValue({ data: {} } as never)
    render(<ProviderKeyManager />)
    await waitFor(() => {
      expect(screen.getAllByText('openrouter').length).toBeGreaterThan(0)
    })

    fireEvent.click(within(rowOf('openrouter')).getByText('Rotate'))
    expect(screen.getByText(/Rotate API Key — openrouter/)).toBeInTheDocument()

    fireEvent.change(screen.getByPlaceholderText('sk-... or Bearer key'), {
      target: { value: 'new-secret-key' },
    })
    fireEvent.click(screen.getByText('Rotate Key'))

    await waitFor(() => {
      expect(apiClient.put).toHaveBeenCalledWith(
        '/api/v1/providers/managed/2/key',
        { api_key: 'new-secret-key' }
      )
    })
  })

  it('clears a key with confirmation', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true)
    vi.mocked(apiClient.delete).mockResolvedValue({ data: {} } as never)
    render(<ProviderKeyManager />)
    await waitFor(() => {
      expect(screen.getAllByText('deepseek').length).toBeGreaterThan(0)
    })

    fireEvent.click(within(rowOf('deepseek')).getByText('Clear'))
    await waitFor(() => {
      expect(apiClient.delete).toHaveBeenCalledWith('/api/v1/providers/managed/3/key')
    })
  })
})
