import { describe, it, expect, vi, beforeEach } from 'vitest'

vi.mock('@/services/apiClient', () => {
  const client = { get: vi.fn() }
  return { apiClient: client, default: client, API_BASE_URL: 'http://test.local' }
})

import { apiClient } from '@/services/apiClient'
import { readinessService } from '../readinessService'

// THE ERROR BRANCH (comp 127): `apiClient` reports a failure in the envelope instead of
// throwing. Without a check here the failure resolved `undefined` wearing ReadinessReport,
// every consumer's catch was dead, and ReadinessCard sat on "Checking…" forever rather than
// showing "Readiness unknown" — the state its own comment says it must show.
describe('readinessService.get()', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('returns the verdict the backend sent', async () => {
    const report = {
      ready: false,
      remaining: 2,
      items: [
        { key: 'model', label: 'A model', state: 'unmet', detail: 'none yet', href: '/setup', counted: true },
      ],
    }
    vi.mocked(apiClient.get).mockResolvedValue({ data: report, status: 200 } as never)

    await expect(readinessService.get()).resolves.toEqual(report)
    expect(apiClient.get).toHaveBeenCalledWith('/api/v1/setup/readiness')
  })

  it('rejects when the client reports an error in the envelope', async () => {
    vi.mocked(apiClient.get).mockResolvedValue({
      status: 0,
      error: { code: 'NETWORK_ERROR', message: 'Network request failed' },
    } as never)

    await expect(readinessService.get()).rejects.toThrow(/Readiness check failed: NETWORK_ERROR/)
  })

  it('rejects when the backend answers with no verdict', async () => {
    vi.mocked(apiClient.get).mockResolvedValue({ data: undefined, status: 200 } as never)

    await expect(readinessService.get()).rejects.toThrow(/no verdict/)
  })
})
