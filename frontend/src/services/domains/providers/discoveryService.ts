/**
 * The first-run discovery read and the adopt press (the Local LLM tab).
 *
 * Two endpoints, one shape of answer:
 *  - `GET /api/v1/providers/local/discover` dials this machine's local defaults (ollama, llama.cpp)
 *    whether or not a provider row names them, and reports what answered plus the models each
 *    server can run. A typed `base_url` is appended so a server on ANOTHER box — the ordinary
 *    home-lab shape, invisible to a loopback poll — is reported beside them with `source: 'typed'`.
 *  - `POST /api/v1/providers/local/adopt` writes the chosen model through the one adopt path and
 *    returns the re-measured readiness, so the tab reports what the write produced.
 *
 * `apiClient` reports failure in the envelope rather than throwing, so every call here checks
 * `res.error` and throws — otherwise a refusal would resolve `undefined` wearing the type and the
 * tab's success path would run over a write that never happened.
 */
import { apiClient } from '@/services/apiClient'
import type { ReadinessReport } from '@/services/readinessService'

export type LocalCandidateState = 'healthy' | 'down'
export type LocalCandidateSource = 'default' | 'typed'

export interface LocalCandidate {
  provider_type: string
  base_url: string
  source: LocalCandidateSource
  state: LocalCandidateState
  /** The CATALOGUE the server lists, not what is resident — a pulled-but-cold model is adoptable. */
  models: string[]
  /** The provider row already at this address, or null. A configured server is never duplicated. */
  configured_as: string | null
}

export interface LocalDiscovery {
  candidates: LocalCandidate[]
  /** The candidate provider types that answered. Empty = nothing answered on this query. */
  running: string[]
  generated_at: string
}

export interface AdoptResult {
  adopted: { provider_type: string; base_url: string; model: string }
  log: string[]
  readiness: ReadinessReport
}

/** The names the tab says out loud. The API's types are slugs; a stranger reads servers. */
export function providerTypeLabel(type: string): string {
  if (type === 'ollama') return 'Ollama'
  if (type === 'llama') return 'llama.cpp'
  return type
}

const LOOPBACK_HOSTS = /^(localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1\])$/

/**
 * A row name for a server adopted by ADDRESS — the rule `adoption._derived_name` uses on the
 * backend, kept here for the one form that must name a row before the backend sees it.
 *
 * A server elsewhere is named for its host (`llama-192-168-0-10`); the local defaults keep the
 * plain type. When a row already sits at that address, the name is suffixed, because the form
 * cannot know which names are taken and a collision would otherwise be reported by the very
 * prefilled value.
 */
export function localRowName(
  providerType: string,
  baseUrl: string,
  configuredAs: string | null = null,
): string {
  let derived = providerType
  try {
    const host = new URL(baseUrl).hostname
    if (!LOOPBACK_HOSTS.test(host)) derived = `${providerType}-${host.replace(/\./g, '-')}`
  } catch {
    derived = providerType
  }
  return configuredAs && configuredAs === derived ? `${derived}-2` : derived
}

export async function discoverLocal(target?: {
  base_url: string
  provider_type: string
}): Promise<LocalDiscovery> {
  const res = await apiClient.get<LocalDiscovery>(
    '/api/v1/providers/local/discover',
    target ? { params: { base_url: target.base_url, provider_type: target.provider_type } } : {},
  )
  if (res.error) {
    throw new Error(`Local discovery failed: ${res.error.code} — ${res.error.message}`)
  }
  if (!res.data) {
    throw new Error('Local discovery failed: the backend returned no answer')
  }
  return res.data
}

export async function adoptLocalModel(input: {
  provider_type: string
  base_url: string
  model: string
  display_name?: string
}): Promise<AdoptResult> {
  const res = await apiClient.post<AdoptResult>('/api/v1/providers/local/adopt', input)
  if (res.error) {
    throw new Error(res.error.message || `Could not adopt the model (${res.error.code})`)
  }
  if (!res.data) {
    throw new Error('Could not adopt the model: the backend returned no answer')
  }
  return res.data
}
