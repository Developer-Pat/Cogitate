/**
 * `workflowService.getExecution` — the run's failure reaches the panel's two props.
 *
 * The mapper is the OTHER half of the panel's contract: the panel can only show the ONE wording
 * and the raw exception if this translation carries them. Two rules bite here:
 *
 * 1. **The backend records a failed run as `"error"`; the UI's union and every `=== 'failed'`
 *    branch say `"failed"`.** Without the rename the run detail recognises no failure at all.
 * 2. **`failure_statement` → `failureStatement`, and `error` keeps the RAW exception** — the
 *    statement is the sentence, the raw cause stays recoverable (A1).
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { workflowService } from '../workflowService'

const STATEMENT =
  'Deepseek V4 Flash (deepseek) is not functioning properly — the provider reported: boom. ' +
  'You can have Exa attempt diagnosis (ask Exa).'

const STATUS = {
  workflow_id: 'wf-1',
  template_id: 'tpl',
  status: 'error',
  error: 'litellm.APIConnectionError: boom',
  failure_statement: STATEMENT,
  started_at: '2026-10-04T12:00:00Z',
  completed_at: '2026-10-04T12:00:05Z',
}

describe('workflowService.getExecution — the run-level failure', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({ ok: true, json: async () => STATUS })))
  })

  afterEach(() => vi.unstubAllGlobals())

  it("reads the backend's 'error' as the frontend's 'failed'", async () => {
    const res = await workflowService.getExecution('wf-1')

    expect(res.data?.status).toBe('failed')
  })

  it('carries the ONE wording AND keeps the raw exception', async () => {
    const res = await workflowService.getExecution('wf-1')

    expect(res.data?.failureStatement).toBe(STATEMENT)
    expect(res.data?.error).toBe('litellm.APIConnectionError: boom')
  })
})

// THE SECOND AXIS: a run that COMPLETED with a failure absorbed inside it. The status word stays
// the execution outcome — the flag rides beside it, never folded into one word.
// THE THIRD AXIS: the template list. The two endpoints serve the database's own row — snake_case
// for the flags and the workflow type — so a raw push leaves `isCustomizable`, `isPublic` and
// `workflowType` undefined on every row. The list then reads every template as read-only and every
// type as "simple", and the runner dispatches a multi-agent template down the simple path.
describe('workflowService.getTemplates — the served row reaches the UI', () => {
  const SIMPLE_ROW = {
    id: 'rss-monitor',
    name: 'RSS News Monitor',
    description: 'Hourly digest',
    category: 'monitoring',
    version: '1.0.0',
    author: 'system',
    tags: ['monitor'],
    workflow_type: 'monitor',
    is_public: true,
    is_customizable: true,
    createdAt: '2026-08-10T00:00:00Z',
    updatedAt: '2026-08-10T00:00:00Z',
    executionCount: 0,
    successRate: 0.0,
    averageExecutionTime: 0,
    metadata: { complexity: 'advanced' },
    inputs: [],
  }

  const MULTI_AGENT_ROW = {
    id: 'parallel-review',
    name: 'Parallel Review',
    description: 'Three agents review in parallel',
    tags: ['multi-agent'],
    workflow_type: 'multi_agent',
    is_public: false,
    is_customizable: false,
  }

  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn((url: string) => Promise.resolve({
      ok: true,
      json: async () => (String(url).includes('/multi-agent/templates')
        ? [MULTI_AGENT_ROW]
        : { templates: [SIMPLE_ROW], total: 1 }),
    })))
  })

  afterEach(() => vi.unstubAllGlobals())

  it('keeps the served customizability — the list is not uniformly read-only', async () => {
    const res = await workflowService.getTemplates()

    const monitor = res.data?.find(t => t.id === 'rss-monitor')
    expect(monitor?.isCustomizable).toBe(true)
  })

  it('keeps the served public flag', async () => {
    const res = await workflowService.getTemplates()

    expect(res.data?.find(t => t.id === 'rss-monitor')?.isPublic).toBe(true)
  })

  it('keeps the served workflow type, so the type column and the runner dispatch are real', async () => {
    const res = await workflowService.getTemplates()

    expect(res.data?.find(t => t.id === 'rss-monitor')?.workflowType).toBe('monitor')
  })

  it('carries a multi-agent row the simple list does not serve, on its own flags', async () => {
    const res = await workflowService.getTemplates()

    const row = res.data?.find(t => t.id === 'parallel-review')
    expect(row).toMatchObject({
      category: 'Multi-Agent',
      workflowType: 'multi_agent',
      isCustomizable: false,
      isPublic: false,
      steps: [],
    })
    expect(row?.metadata.complexity).toBe('complex')
  })
})

describe('workflowService.getExecution — a degraded run', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('carries the flag while the status stays the execution outcome', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({
      ok: true,
      json: async () => ({ ...STATUS, status: 'completed', degraded: true }),
    })))

    const res = await workflowService.getExecution('wf-1')

    expect(res.data?.status).toBe('completed')
    expect(res.data?.degraded).toBe(true)
  })

  it('reads a run the backend did not mark as not degraded', async () => {
    vi.stubGlobal('fetch', vi.fn(() => Promise.resolve({
      ok: true,
      json: async () => ({ ...STATUS, status: 'completed' }),
    })))

    const res = await workflowService.getExecution('wf-1')

    expect(res.data?.degraded).toBe(false)
  })
})
