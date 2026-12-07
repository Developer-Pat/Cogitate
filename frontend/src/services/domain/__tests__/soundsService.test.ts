/**
 * soundsService — the upload contract (comp 134).
 *
 * `uploadSound` passed a `FormData` to `apiClient.post`, which JSON-stringifies every body: the request
 * carried the string `{}` under `multipart/form-data` with no boundary, so the backend's
 * `upload_sound(file: UploadFile)` never received a part, and `SoundsManagement` toasted "Uploaded" per
 * file. `apiClient.upload()` is the helper that sends a `FormData` intact. These tests pin the helper and
 * the failure path.
 */

import { describe, it, expect, beforeEach, vi } from 'vitest'
import { soundsService } from '../soundsService'
import { apiClient } from '@/services/apiClient'
import type { ApiResponse } from '@/types'

vi.mock('@/services/apiClient', () => ({
  API_BASE_URL: 'http://localhost:9999',
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
    upload: vi.fn(),
  },
}))

const wav = () => new File([new Uint8Array([0x52, 0x49, 0x46, 0x46])], 'ping.wav', { type: 'audio/wav' })

describe('soundsService.uploadSound', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('sends the file through the multipart helper, not the JSON post', async () => {
    vi.mocked(apiClient.upload).mockResolvedValue({
      data: { filename: 'snd_abc.wav', url: '/api/v1/sounds/snd_abc.wav/file', size: 4 },
      status: 201,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    const result = await soundsService.uploadSound(wav())

    expect(apiClient.post).not.toHaveBeenCalled()
    expect(apiClient.upload).toHaveBeenCalledTimes(1)
    const [endpoint, body] = vi.mocked(apiClient.upload).mock.calls[0]
    expect(endpoint).toBe('/api/v1/sounds/upload')
    expect(body).toBeInstanceOf(FormData)
    expect((body as FormData).get('file')).toBeInstanceOf(File)
    expect(result.filename).toBe('snd_abc.wav')
  })

  it('rejects when the server refuses the file', async () => {
    vi.mocked(apiClient.upload).mockResolvedValue({
      error: {
        code: 'HTTP_400',
        message: 'Only audio/wav files are accepted',
        timestamp: new Date().toISOString(),
      },
      status: 400,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(soundsService.uploadSound(wav())).rejects.toThrow('Only audio/wav files are accepted')
  })

  it('rejects when the request never reached the server', async () => {
    vi.mocked(apiClient.upload).mockResolvedValue({
      error: { code: 'NETWORK_ERROR', message: 'Failed to fetch', timestamp: new Date().toISOString() },
      status: 0,
      timestamp: new Date().toISOString(),
    } as unknown as ApiResponse<unknown>)

    await expect(soundsService.uploadSound(wav())).rejects.toThrow('Failed to fetch')
  })
})
