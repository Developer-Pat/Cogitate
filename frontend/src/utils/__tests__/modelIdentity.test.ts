import { describe, expect, it } from 'vitest'

import {
  displayModelId,
  isAliasModelId,
  modelIdentityValue,
  parseModelIdentityValue,
} from '../modelIdentity'

describe('the tilde "latest" alias id — routing, not identity (C1)', () => {
  it('recognizes an alias id and leaves every real id alone', () => {
    expect(isAliasModelId('~z-ai/glm-flash-latest')).toBe(true)
    expect(isAliasModelId('  ~moonshotai/kimi-latest ')).toBe(true)
    expect(isAliasModelId('z-ai/glm-5.3')).toBe(false)
    expect(isAliasModelId('deepseek-flash')).toBe(false)
    expect(isAliasModelId('')).toBe(false)
    expect(isAliasModelId(null)).toBe(false)
  })

  it('shows an id without the routing tilde', () => {
    expect(displayModelId('~moonshotai/kimi-latest')).toBe('moonshotai/kimi-latest')
    expect(displayModelId('z-ai/glm-5.3')).toBe('z-ai/glm-5.3')
    expect(displayModelId(null)).toBe('')
  })
})

describe('the model identity pair — the option value carries (provider, model id)', () => {
  it('round-trips a plain pair', () => {
    const value = modelIdentityValue('openrouter', 'qwen/qwen3.7-flash')
    expect(value).toBe('openrouter|qwen/qwen3.7-flash')
    expect(parseModelIdentityValue(value)).toEqual({
      provider: 'openrouter',
      modelId: 'qwen/qwen3.7-flash',
    })
  })

  it('keeps a model id whole — slashes, colons, tildes, even the separator', () => {
    for (const modelId of ['deepseek-v4-pro', 'llama3.2:1b', '~deepseek/deepseek-v4-flash-latest', 'a|b']) {
      expect(parseModelIdentityValue(modelIdentityValue('ollama_cloud', modelId))).toEqual({
        provider: 'ollama_cloud',
        modelId,
      })
    }
  })

  it('keeps a provider name whole even if it contains the separator', () => {
    // The provider side is percent-encoded, so the first `|` is always the separator.
    expect(modelIdentityValue('a|b', 'shared/model')).toBe('a%7Cb|shared/model')
    expect(parseModelIdentityValue(modelIdentityValue('a|b', 'shared/model'))).toEqual({
      provider: 'a|b',
      modelId: 'shared/model',
    })
  })

  it('two providers serving one model id are two distinct values', () => {
    const onOpenRouter = modelIdentityValue('openrouter', 'openai/gpt-oss-120b')
    const onGroq = modelIdentityValue('groq', 'openai/gpt-oss-120b')
    expect(onOpenRouter).not.toBe(onGroq)
    expect(parseModelIdentityValue(onOpenRouter)?.provider).toBe('openrouter')
    expect(parseModelIdentityValue(onGroq)?.provider).toBe('groq')
  })

  it('an empty model id still round-trips (the provider half is intact)', () => {
    expect(parseModelIdentityValue(modelIdentityValue('openrouter', ''))).toEqual({
      provider: 'openrouter',
      modelId: '',
    })
  })

  it('a bare slug or the empty placeholder is NOT an identity', () => {
    expect(parseModelIdentityValue('')).toBeNull()
    expect(parseModelIdentityValue('qwen/qwen3.7-flash')).toBeNull()
    expect(parseModelIdentityValue('|qwen/qwen3.7-flash')).toBeNull()
    expect(parseModelIdentityValue('%E0%A4%A|x')).toBeNull()
  })
})
