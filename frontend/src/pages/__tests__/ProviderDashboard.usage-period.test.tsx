/**
 * The Usage tab's period selector — it must change the period the page ASKS FOR.
 *
 * Measured on the running app (2026-11-28): clicking Daily, Weekly or All Time repainted the
 * button and left the figures identical, because the page created the usage hook with a constant
 * `period: 'monthly'` and its change handler only called `refreshUsage()` — which reloads with the
 * same period it was given. A selector that decides nothing is worse than no selector: the reader
 * concludes the numbers are wrong.
 *
 * So this pins the WIRING: the page passes the chosen period to the hook. The hook's own refetch is
 * its business (`useUsage` reloads when the period it receives changes).
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fireEvent, render, screen } from '@/test/test-utils'
import ProviderDashboard from '../ProviderDashboard'

const { useUsage } = vi.hoisted(() => ({ useUsage: vi.fn() }))

vi.mock('@/hooks/useUsage', () => ({ useUsage }))

vi.mock('@/hooks/useProviderConfig', () => ({
  useProviderConfig: () => ({
    providers: [],
    loading: false,
    error: null,
    refreshProviders: vi.fn(),
    createProvider: vi.fn(),
    updateProvider: vi.fn(),
    deleteProvider: vi.fn(),
    setApiKey: vi.fn(),
  }),
}))

vi.mock('@/hooks/useSyncSchedule', () => ({
  useSyncSchedule: () => ({
    schedule: null,
    syncStatus: null,
    loading: false,
    error: null,
    setSchedule: vi.fn(),
    disableSchedule: vi.fn(),
    runSync: vi.fn(),
    getSyncStatus: vi.fn(),
  }),
}))

// The setup tiles read the readiness payload; the period selector has nothing to do with it.
vi.mock('@/components/features/providers/SetupTiles', () => ({ default: () => null }))

vi.mock('@/components/help/HelpButton', () => ({ HelpButton: () => null }))

beforeEach(() => {
  useUsage.mockReset()
  useUsage.mockImplementation(() => ({
    usage: null,
    usageByModel: [],
    usageTrend: [],
    costBreakdown: null,
    loading: false,
    error: null,
    refreshUsage: vi.fn(),
  }))
  // The tab comes from the URL; the period buttons live in the Usage tab.
  window.history.pushState({}, '', '/providers/cloud?tab=usage')
})

/** The period the page last handed the hook. */
function lastPeriod(): string | undefined {
  const calls = useUsage.mock.calls
  return (calls[calls.length - 1]?.[0] as { period?: string } | undefined)?.period
}

describe('ProviderDashboard — the Usage period selector', () => {
  it('opens on monthly', () => {
    render(<ProviderDashboard />)
    expect(lastPeriod()).toBe('monthly')
  })

  it('asks for the period the reader picks', () => {
    render(<ProviderDashboard />)

    fireEvent.click(screen.getByRole('button', { name: 'Daily' }))
    expect(lastPeriod()).toBe('daily')

    fireEvent.click(screen.getByRole('button', { name: 'All Time' }))
    expect(lastPeriod()).toBe('all_time')

    fireEvent.click(screen.getByRole('button', { name: 'Weekly' }))
    expect(lastPeriod()).toBe('weekly')
  })
})
