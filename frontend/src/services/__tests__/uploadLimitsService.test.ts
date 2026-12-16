import { describe, it, expect, beforeEach, vi } from 'vitest'

vi.mock('@/services/apiClient', () => ({
  apiClient: { get: vi.fn() },
  API_BASE_URL: 'http://test',
}))

import { apiClient } from '@/services/apiClient'
import { getUploadLimits, resetUploadLimitsCache } from '../uploadLimitsService'
import { AttachmentService } from '../domain/AttachmentService'

const limits = {
  max_upload_size: 5 * 1024 * 1024,
  max_attachment_size: 10 * 1024 * 1024,
  max_audio_size: 25 * 1024 * 1024,
  max_sound_upload_size: 2 * 1024 * 1024,
  allowed_image_types: ['image/png', 'image/jpeg', 'image/gif', 'image/webp'],
  allowed_sound_types: ['audio/wav'],
  attachment_extensions: ['.txt', '.png'],
}

const ok = (data: unknown) => ({ data, status: 200, timestamp: '' }) as never

describe('server upload limits', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    resetUploadLimitsCache()
  })

  it('fetches the limits once per session', async () => {
    vi.mocked(apiClient.get).mockResolvedValue(ok(limits))
    await getUploadLimits()
    await getUploadLimits()
    expect(apiClient.get).toHaveBeenCalledTimes(1)
    expect(apiClient.get).toHaveBeenCalledWith('/api/v1/settings/limits', expect.anything())
  })

  it('attachment validation follows the served caps and extensions', async () => {
    vi.mocked(apiClient.get).mockResolvedValue(ok(limits))
    const svc = new AttachmentService()
    const big = new File(['x'], 'big.txt')
    Object.defineProperty(big, 'size', { value: 11 * 1024 * 1024 })
    expect((await svc.validateFile(big)).valid).toBe(false)
    expect((await svc.validateFile(new File(['x'], 'notes.exe'))).valid).toBe(false)
    expect((await svc.validateFile(new File(['x'], 'notes.txt'))).valid).toBe(true)
  })

  it('lets the upload through when limits are unreachable (server enforces)', async () => {
    vi.mocked(apiClient.get).mockResolvedValue({
      error: { code: 'HTTP_404', message: 'nope' },
      status: 404,
      timestamp: '',
    } as never)
    const svc = new AttachmentService()
    expect((await svc.validateFile(new File(['x'], 'notes.exe'))).valid).toBe(true)
  })
})
