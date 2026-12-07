/**
 * TeamToolService — the toolkit assignment contract (comp 133).
 *
 * The two methods the page never had: `assignToolboxToTeam` (the server expands the toolkit) and
 * `removeToolboxFromTeam` (the whole set as one act). Both must surface a refusal — apiClient resolves
 * `{error}` and never throws, which is what let the old flow fail into console.error.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'

vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: {
    debug: vi.fn(),
    info: vi.fn(),
    warning: vi.fn(),
    error: vi.fn(),
  },
}))

import { teamToolService } from '../TeamToolService'
import { apiClient } from '@/services/apiClient'
import type { ApiResponse } from '@/types'

describe('teamToolService toolkits', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('posts the toolkit id to the toolboxes route and returns the expansion result', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      data: { team_id: 'team-1', collection_id: 'kit-9', created: 3, tool_ids: ['t1', 't2', 't3'] },
      status: 201,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    const result = await teamToolService.assignToolboxToTeam('team-1', { collection_id: 'kit-9', priority: 2 })

    expect(apiClient.post).toHaveBeenCalledWith('/api/v1/teams/team-1/toolboxes', {
      collection_id: 'kit-9',
      priority: 2,
    })
    expect(result.created).toBe(3)
  })

  it('rejects with the server message when the toolkit assignment is refused', async () => {
    vi.mocked(apiClient.post).mockResolvedValue({
      error: {
        code: 'HTTP_400',
        message: 'Nothing assigned — the collective or the toolkit does not exist',
        timestamp: '',
      },
      status: 400,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    await expect(
      teamToolService.assignToolboxToTeam('team-1', { collection_id: 'kit-9' }),
    ).rejects.toThrow(/Nothing assigned/)
  })

  it('removes the whole toolkit through its own route', async () => {
    vi.mocked(apiClient.delete).mockResolvedValue({
      data: null,
      status: 204,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    await teamToolService.removeToolboxFromTeam('team-1', 'kit-9')

    expect(apiClient.delete).toHaveBeenCalledWith('/api/v1/teams/team-1/toolboxes/kit-9')
  })

  it('rejects when the toolkit removal finds no assignment', async () => {
    vi.mocked(apiClient.delete).mockResolvedValue({
      error: { code: 'HTTP_404', message: 'No toolbox assignment for kit-9', timestamp: '' },
      status: 404,
      timestamp: '',
    } as unknown as ApiResponse<unknown>)

    await expect(teamToolService.removeToolboxFromTeam('team-1', 'kit-9')).rejects.toThrow(
      /No toolbox assignment/,
    )
  })
})
