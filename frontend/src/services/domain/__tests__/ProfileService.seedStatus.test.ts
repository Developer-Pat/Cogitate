/**
 * ProfileService.getShippedSeedStatus — the EMPTY ROSTER'S REASON (2026-12-11).
 *
 * The seed computes `SeedOutcome(DEFERRED, reason)` and used to only log it, so the page could
 * say what the state was and never why. `GET /api/v1/agents/seed-status` serves the recorded
 * outcome; this pins the wire contract (endpoint + flat `{packages}` body) and the two failure
 * shapes — `apiClient` RESOLVES `{error}`, so an unchecked call would hand the page `undefined`
 * wearing a type and its `catch` would never run.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'

vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
  API_BASE_URL: 'http://test',
}))

vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: {
    debug: vi.fn(),
    info: vi.fn(),
    error: vi.fn(),
    warning: vi.fn(),
  },
}))

import { profileService } from '../ProfileService'
import { apiClient } from '@/services/apiClient'
import type { ApiResponse } from '@/types'

const deferredRow = {
  key: 'bob',
  name: 'Bob',
  status: 'deferred',
  detail: "No service is configured for the 'chat' capability. Choose one on the Providers → Capabilities page (/providers/capabilities).",
  recorded_at: '2026-12-11T05:30:00+00:00',
}

describe('profileService.getShippedSeedStatus', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('reads the recorded outcomes from the seed-status endpoint', async () => {
    vi.mocked(apiClient.get).mockResolvedValue({
      data: { packages: [deferredRow] },
      status: 200,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    const packages = await profileService.getShippedSeedStatus()

    expect(vi.mocked(apiClient.get).mock.calls[0][0]).toBe('/api/v1/agents/seed-status')
    expect(packages).toEqual([deferredRow])
  })

  it('rejects a refusal instead of handing the page an undefined body', async () => {
    vi.mocked(apiClient.get).mockResolvedValue({
      error: { code: 'HTTP_500', message: 'seed status unavailable' },
      status: 500,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(profileService.getShippedSeedStatus()).rejects.toThrow('seed status unavailable')
  })

  it('rejects a body that does not carry a packages list', async () => {
    vi.mocked(apiClient.get).mockResolvedValue({
      data: { agents: [] },
      status: 200,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(profileService.getShippedSeedStatus()).rejects.toThrow(/without a packages list/)
  })
})
