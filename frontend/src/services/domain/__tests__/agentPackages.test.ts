/**
 * agentPackagesService — the adopt contract (comp 131).
 *
 * `apiClient` RESOLVES `{error}` instead of throwing, so a client that discards the envelope hands its
 * caller a success over a refused request. `adopt()` did exactly that: `PackageTab` toasted "Package
 * adopted" and reloaded a profile the server never changed. These tests pin the refusal.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { agentPackagesService } from '../agentPackages'
import { apiClient } from '@/services/apiClient'
import type { ApiResponse } from '@/types'

vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

describe('agentPackagesService.adopt', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('rejects when the server refuses the adopt', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      error: { code: 'HTTP_404', message: 'Package not found', timestamp: new Date().toISOString() },
      status: 404,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(agentPackagesService.adopt('agent-1', 'pkg-9')).rejects.toThrow('Package not found')
  })

  it('rejects with the transport message when the request never reached the server', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      error: { code: 'NETWORK_ERROR', message: 'Failed to fetch', timestamp: new Date().toISOString() },
      status: 0,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(agentPackagesService.adopt('agent-1', 'pkg-9')).rejects.toThrow('Failed to fetch')
  })

  it('resolves when the server accepts the adopt', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      data: { status: 'adopted' },
      status: 200,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(agentPackagesService.adopt('agent-1', 'pkg-9')).resolves.toBeUndefined()
    expect(apiClient.post).toHaveBeenCalledWith('/api/v1/agents/agent-1/adopt-package', {
      package_id: 'pkg-9',
    })
  })
})
