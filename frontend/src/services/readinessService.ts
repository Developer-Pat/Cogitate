/**
 * The install's readiness — ONE call, one verdict.
 *
 * The verdict is measured in the backend (`domain/providers/readiness.py`) because a page
 * cannot know what it has not asked: the Setup checklist used to compute this from three
 * browser calls and a hardcoded provider id, while the Dashboard showed nothing at all.
 */
import { apiClient } from './apiClient'

export type ReadinessState = 'ok' | 'unmet' | 'blocked' | 'optional'

export interface ReadinessItem {
  key: string
  label: string
  state: ReadinessState
  detail: string
  href: string
  /** The optional runtime is not counted — Exa is a decision, not a requirement. */
  counted: boolean
}

export interface ReadinessReport {
  ready: boolean
  remaining: number
  items: ReadinessItem[]
}

export const readinessService = {
  async get(): Promise<ReadinessReport> {
    const res = await apiClient.get<ReadinessReport>('/api/v1/setup/readiness')
    // THE ERROR BRANCH: `apiClient` reports failure in the envelope rather than throwing, so
    // without this the failure resolves `undefined` wearing ReadinessReport and every caller's
    // catch is dead — the dashboard then shows its "Checking…" state forever instead of saying
    // the verdict is unknown. Throwing is what every consumer already catches.
    if (res.error) {
      throw new Error(`Readiness check failed: ${res.error.code} — ${res.error.message}`)
    }
    if (!res.data) {
      throw new Error('Readiness check failed: the backend returned no verdict')
    }
    return res.data
  },
}

export default readinessService
