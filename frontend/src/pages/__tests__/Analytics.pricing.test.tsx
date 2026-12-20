/**
 * The Analytics / Costs tab — the listed rate beside the realised spend, the disclaimer, and the
 * "Update prices" action.
 *
 * Pinned here:
 *  - each cost row shows its LISTED rate per 1K (prompt / completion) and, where the vendor has a
 *    time-of-day tier, the off-peak rates beside it;
 *  - a model the public catalog does not price reads "unknown" (never $0) and raises ONE warning
 *    toast;
 *  - the disclaimer + the catalog's provenance line are shown;
 *  - the Update prices button POSTs the refresh and re-reads the costs on success.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@/test/test-utils'
import Analytics from '../Analytics'
import { useNotificationStore } from '@/stores/notificationStore'

const { get, post } = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }))

vi.mock('@/services/apiClient', () => ({ apiClient: { get, post } }))
vi.mock('@/services/frontendLoggingService', () => ({
  frontendLoggingService: { error: vi.fn(), warn: vi.fn(), info: vi.fn(), debug: vi.fn() },
}))

// Recharts needs layout measurements jsdom does not provide; the pricing assertions do not read it.
vi.mock('recharts', () => {
  const Stub = ({ children }: { children?: React.ReactNode }) => <div>{children}</div>
  return {
    ResponsiveContainer: Stub,
    LineChart: Stub,
    Line: Stub,
    XAxis: Stub,
    YAxis: Stub,
    CartesianGrid: Stub,
    Tooltip: Stub,
    Legend: Stub,
    PieChart: Stub,
    Pie: Stub,
    Cell: Stub,
    BarChart: Stub,
    Bar: Stub,
  }
})

const DISCLAIMER =
  'Prices are best-effort estimates from a public catalog (LiteLLM). They can change at any time and may be out of date, and they do not include promotional discounts.'

const COSTS = {
  period: '30d',
  days: 30,
  total_cost_usd: 0.00085,
  projected_monthly_cost_usd: 0.01,
  cost_by_model: [
    {
      provider: 'deepseek',
      model: 'deepseek-flash',
      cost_usd: 0.00075,
      tokens: 2000,
      requests: 1,
      avg_cost_per_1k_tokens: 0.000375,
      rate: {
        prompt_per_1k: 0.0003,
        completion_per_1k: 0.0012,
        off_peak: { prompt_per_1k: 0.00015, completion_per_1k: 0.0006 },
        source: 'https://api-docs.deepseek.com/quick_start/pricing',
      },
    },
    {
      provider: 'openrouter',
      model: 'zz-unknown/model',
      cost_usd: 0.0001,
      tokens: 500,
      requests: 1,
      avg_cost_per_1k_tokens: 0.0002,
      rate: null,
    },
  ],
  price_catalog: {
    source: 'remote',
    url: 'https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json',
    loaded_at: '2026-12-20T13:49:31.216721+00:00',
    source_revision: '69e678fabf8b7bf8a9284abe946d630e49c0e4d3',
    fallback_reason: null,
    disclaimer: DISCLAIMER,
  },
}

const USAGE = {
  period: '30d',
  days: 30,
  summary: {
    total_requests: 2,
    total_tokens: 2500,
    total_cost_usd: 0.00085,
    unique_sessions: 1,
    success_rate: 100,
    avg_response_time_ms: 12,
  },
  usage_by_agent: [],
  usage_by_provider: [],
  daily_usage: [],
}

const PERF = {
  period: '30d',
  agent_id: null,
  response_time: { p50_ms: 10, p95_ms: 12, p99_ms: 12, min_ms: 10, max_ms: 12, avg_ms: 11 },
  token_stats: { total_prompt_tokens: 1000, total_completion_tokens: 1000, total_tokens: 2000, avg_tokens_per_request: 1000 },
  error_rate: 0,
  total_requests: 2,
}

beforeEach(() => {
  get.mockReset()
  post.mockReset()
  useNotificationStore.getState().clearNotifications()
  get.mockImplementation((url: string) => {
    if (url.includes('/analytics/costs')) return Promise.resolve({ data: COSTS })
    if (url.includes('/analytics/usage')) return Promise.resolve({ data: USAGE })
    if (url.includes('/analytics/performance')) return Promise.resolve({ data: PERF })
    return Promise.resolve({ data: null })
  })
})

describe('Analytics — the rate card on Costs', () => {
  it('shows the listed rate (both tiers), the unknown model, the disclaimer and provenance', async () => {
    render(<Analytics />)
    fireEvent.click(screen.getByRole('button', { name: 'Cost' }))

    expect(await screen.findByText(/deepseek-flash/)).toBeTruthy()
    expect(screen.getByText(/\$0\.0003 in · \$0\.0012 out/)).toBeTruthy()
    expect(screen.getByText(/off-peak \$0\.00015 in · \$0\.0006 out/)).toBeTruthy()
    expect(screen.getByText('unknown')).toBeTruthy()
    expect(screen.getByText(DISCLAIMER)).toBeTruthy()
    expect(screen.getByText(/fetched from the public map/)).toBeTruthy()

    // ONE warning toast for the unpriced model — not one per row / render.
    const warnings = useNotificationStore.getState().notifications.filter((n) => n.title === 'Price unknown')
    expect(warnings).toHaveLength(1)
  })

  it('Update prices POSTs the refresh and reloads the costs', async () => {
    post.mockResolvedValue({
      data: { refreshed: true, model_count: 7634, reason: null, catalog: COSTS.price_catalog },
    })
    render(<Analytics />)
    fireEvent.click(screen.getByRole('button', { name: 'Cost' }))

    const button = await screen.findByRole('button', { name: 'Update prices' })
    const before = get.mock.calls.filter((call) => String(call[0]).includes('/analytics/costs')).length
    fireEvent.click(button)

    await waitFor(() => expect(post).toHaveBeenCalledWith('/api/v1/analytics/prices/refresh'))
    await waitFor(() =>
      expect(get.mock.calls.filter((call) => String(call[0]).includes('/analytics/costs')).length).toBeGreaterThan(before),
    )
  })

  it('a failed refresh says so and does not reload', async () => {
    post.mockResolvedValue({
      data: { refreshed: false, model_count: null, reason: 'timed out after 20s', catalog: COSTS.price_catalog },
    })
    render(<Analytics />)
    fireEvent.click(screen.getByRole('button', { name: 'Cost' }))

    const button = await screen.findByRole('button', { name: 'Update prices' })
    const before = get.mock.calls.filter((call) => String(call[0]).includes('/analytics/costs')).length
    fireEvent.click(button)

    await waitFor(() => {
      const failed = useNotificationStore.getState().notifications.filter((n) => n.title === 'Prices not updated')
      expect(failed).toHaveLength(1)
      expect(failed[0].message).toContain('timed out after 20s')
    })
    expect(get.mock.calls.filter((call) => String(call[0]).includes('/analytics/costs')).length).toBe(before)
  })
})
