/**
 * discoveryService — the first-run reads, and what a REFUSAL does here.
 *
 * The apiClient reports failure in its envelope instead of throwing, so a service that returns
 * `res.data as T` hands back `undefined` wearing the type: the tab's catch never runs and its
 * success path reports a model that was never written. These pin the two branches that stop that,
 * plus the request shapes (the typed address rides `params`; the adopt body is the endpoint's).
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'

vi.mock('@/services/apiClient', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

import { apiClient } from '@/services/apiClient'
import { adoptLocalModel, discoverLocal, localRowName, providerTypeLabel } from '../discoveryService'

const mockGet = apiClient.get as ReturnType<typeof vi.fn>
const mockPost = apiClient.post as ReturnType<typeof vi.fn>

beforeEach(() => {
  mockGet.mockReset()
  mockPost.mockReset()
})

describe('discoverLocal', () => {
  it('reads the endpoint with no query on the loopback pass', async () => {
    mockGet.mockResolvedValue({
      data: { candidates: [], running: [], generated_at: 'x' },
      status: 200,
    })
    const result = await discoverLocal()
    expect(mockGet).toHaveBeenCalledWith('/api/v1/providers/local/discover', {})
    expect(result.candidates).toEqual([])
  })

  it('sends a typed address and its kind as params', async () => {
    mockGet.mockResolvedValue({ data: { candidates: [], running: [], generated_at: 'x' }, status: 200 })
    await discoverLocal({ base_url: 'http://192.168.0.10:11434', provider_type: 'ollama' })
    expect(mockGet).toHaveBeenCalledWith('/api/v1/providers/local/discover', {
      params: { base_url: 'http://192.168.0.10:11434', provider_type: 'ollama' },
    })
  })

  it('throws on an error envelope — the refusal must reach the caller', async () => {
    mockGet.mockResolvedValue({
      error: { code: 'HTTP_400', message: "an address must start with http:// or https://" },
      status: 400,
    })
    await expect(
      discoverLocal({ base_url: 'nope', provider_type: 'ollama' }),
    ).rejects.toThrow(/must start with http/)
  })

  it('throws when the backend answers with no body', async () => {
    mockGet.mockResolvedValue({ status: 200 })
    await expect(discoverLocal()).rejects.toThrow(/returned no answer/)
  })
})

describe('adoptLocalModel', () => {
  it('posts the endpoint’s own body and returns the log plus the re-read verdict', async () => {
    mockPost.mockResolvedValue({
      data: { adopted: {}, log: ['default provider -> ollama'], readiness: { ready: true } },
      status: 200,
    })
    const result = await adoptLocalModel({
      provider_type: 'llama',
      base_url: 'http://127.0.0.1:8080/v1',
      model: 'qwen2.5-7b',
    })
    expect(mockPost).toHaveBeenCalledWith('/api/v1/providers/local/adopt', {
      provider_type: 'llama',
      base_url: 'http://127.0.0.1:8080/v1',
      model: 'qwen2.5-7b',
    })
    expect(result.log).toEqual(['default provider -> ollama'])
    expect(result.readiness.ready).toBe(true)
  })

  it('surfaces the server’s own reason on a refusal', async () => {
    mockPost.mockResolvedValue({
      error: { code: 'HTTP_400', message: 'choose a model the server listed — an empty name cannot be dialled' },
      status: 400,
    })
    await expect(
      adoptLocalModel({ provider_type: 'ollama', base_url: 'http://localhost:11434', model: '' }),
    ).rejects.toThrow(/choose a model the server listed/)
  })
})

describe('providerTypeLabel', () => {
  it('names the two servers the API names as slugs', () => {
    expect(providerTypeLabel('ollama')).toBe('Ollama')
    expect(providerTypeLabel('llama')).toBe('llama.cpp')
    expect(providerTypeLabel('something-else')).toBe('something-else')
  })
})

describe('localRowName', () => {
  it('keeps the plain type name for a local default address', () => {
    expect(localRowName('ollama', 'http://localhost:11434')).toBe('ollama')
    expect(localRowName('llama', 'http://127.0.0.1:8080/v1')).toBe('llama')
  })

  it('names a server elsewhere for its host', () => {
    expect(localRowName('llama', 'http://192.168.0.10:8080/v1')).toBe('llama-192-168-0-10')
    expect(localRowName('ollama', 'http://10.0.0.5:11434')).toBe('ollama-10-0-0-5')
  })

  it('suffixes when a row already sits at that address', () => {
    expect(localRowName('llama', 'http://127.0.0.1:8080/v1', 'llama')).toBe('llama-2')
    expect(localRowName('ollama', 'http://192.168.0.10:11434', 'desk-ollama')).toBe(
      'ollama-192-168-0-10',
    )
  })

  it('never throws on an unparseable address', () => {
    expect(localRowName('ollama', 'not a url')).toBe('ollama')
  })
})
