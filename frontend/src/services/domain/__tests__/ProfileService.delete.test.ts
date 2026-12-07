/**
 * ProfileService — the delete / restore contract (comp 132).
 *
 * `apiClient` RESOLVES `{error}`. The delete methods read the response only for its body, so a refused
 * DELETE dropped the row from the cache anyway and returned `null` — the dialog closed with nothing
 * said, and the next 60-second sync put the row back with no explanation. `restoreProfile` checked the
 * status but returned `false` into a caller with no else branch, so a refusal said nothing at all.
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

const agentRow = (id: string, name: string) => ({
  id,
  name,
  description: '',
  provider: 'deepseek',
  model: 'deepseek-v4-flash',
  parameters: {},
})

/** Seed the cache through the real load path — the delete methods read the cache's index. */
async function seed(ids: string[]) {
  vi.mocked(apiClient.get).mockResolvedValue({
    data: { agents: ids.map((id) => agentRow(id, `Agent ${id}`)), total: ids.length, page: 1, page_size: 100 },
    status: 200,
    timestamp: new Date().toISOString(),
  } as unknown as ApiResponse<unknown>)
  await profileService.loadFromBackend()
}

describe('profileService.deleteProfile', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('rejects a refused delete and leaves the row in the cache', async () => {
    await seed(['7'])
    vi.mocked(apiClient.delete).mockResolvedValue({
      error: { code: 'HTTP_409', message: 'Profile 7 has references — detach them first', timestamp: '' },
      status: 409,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    await expect(profileService.deleteProfile('7')).rejects.toThrow(
      'Profile 7 has references — detach them first',
    )
    expect(profileService.getProfiles().map((p) => p.id)).toContain('7')
  })

  it('returns the archive report and drops the row when the server deletes', async () => {
    await seed(['7'])
    vi.mocked(apiClient.delete).mockResolvedValue({
      data: { archived_path: 'agents/_archive/agent-7', removed: ['workspace'] },
      status: 200,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    const report = await profileService.deleteProfile('7')

    expect(report).toEqual({ archived_path: 'agents/_archive/agent-7', removed: ['workspace'] })
    expect(profileService.getProfiles().map((p) => p.id)).not.toContain('7')
  })
})

describe('profileService.hardDeleteProfile', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('rejects a refused scrub and leaves the row in the cache', async () => {
    await seed(['9'])
    vi.mocked(apiClient.delete).mockResolvedValue({
      error: { code: 'HTTP_500', message: 'Scrub failed: the workspace is locked', timestamp: '' },
      status: 500,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    await expect(profileService.hardDeleteProfile('9')).rejects.toThrow(
      'Scrub failed: the workspace is locked',
    )
    expect(profileService.getProfiles().map((p) => p.id)).toContain('9')
  })
})

describe('profileService.restoreProfile', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('rejects a refused restore instead of returning false into a silent caller', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      error: { code: 'HTTP_404', message: 'Profile 12 is not in the archive', timestamp: '' },
      status: 404,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    await expect(profileService.restoreProfile('12')).rejects.toThrow('Profile 12 is not in the archive')
  })

  it('reloads the pool and resolves true when the server restores', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      data: { status: 'restored' },
      status: 200,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)
    await seed(['12'])

    await expect(profileService.restoreProfile('12')).resolves.toBe(true)
  })
})
