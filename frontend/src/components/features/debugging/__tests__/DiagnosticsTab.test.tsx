/**
 * DiagnosticsTab — the manual diagnostics surface (comp 135).
 *
 * The tab is what makes the diagnostics client a live service: it starts the 10-second poll on mount,
 * stops it on unmount, renders the metrics the poll pushes, and runs the backend's three checks on
 * demand. The service is mocked here; its own contract is pinned in the service's test file.
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, waitFor, cleanup, fireEvent } from '@testing-library/react'
import { DiagnosticsTab } from '../DiagnosticsTab'
import { systemDiagnosticsService } from '@/services/domain/SystemDiagnosticsService'
import type { DiagnosticResult, SystemMetric } from '@/services/domain/SystemDiagnosticsService'

vi.mock('@/services/domain/SystemDiagnosticsService', () => ({
  systemDiagnosticsService: {
    subscribeToMetrics: vi.fn(),
    subscribeToDiagnostics: vi.fn(),
    startMetricsSync: vi.fn(),
    stopMetricsSync: vi.fn(),
    loadMetrics: vi.fn().mockResolvedValue(undefined),
    runDiagnostics: vi.fn(),
  },
}))

const metrics: SystemMetric[] = [
  { name: 'CPU Usage', value: 45.2, unit: 'percent', status: 'healthy', threshold: 80, trend: 'stable' },
  { name: 'Disk Usage', value: 91.4, unit: 'percent', status: 'warning', threshold: 90, trend: 'stable' },
]

const results: DiagnosticResult[] = [
  { id: 'cpu-check', name: 'CPU Health Check', status: 'pass', message: 'CPU usage is 45.2%', timestamp: '0' },
  { id: 'disk-check', name: 'Disk Health Check', status: 'warning', message: 'Disk usage is 91.4%', timestamp: '0' },
]

/** The subscriber the tab registers; the real service calls it after a run and on every poll. */
let pushDiagnostics: (rows: DiagnosticResult[]) => void = () => {}

describe('DiagnosticsTab', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    pushDiagnostics = () => {}
    vi.mocked(systemDiagnosticsService.subscribeToMetrics).mockImplementation((cb) => {
      cb(metrics)
      return () => {}
    })
    vi.mocked(systemDiagnosticsService.subscribeToDiagnostics).mockImplementation((cb) => {
      pushDiagnostics = cb
      cb([])
      return () => {}
    })
    vi.mocked(systemDiagnosticsService.loadMetrics).mockResolvedValue(undefined)
  })

  afterEach(() => {
    cleanup()
  })

  it('renders the metrics the poll pushes, with each metric status', () => {
    render(<DiagnosticsTab />)

    expect(screen.getByText('CPU Usage')).toBeTruthy()
    expect(screen.getByText('45.2')).toBeTruthy()
    expect(screen.getByText('Disk Usage')).toBeTruthy()
    expect(screen.getByText('warning')).toBeTruthy()
  })

  it('starts the poll on mount and stops it on unmount', () => {
    const { unmount } = render(<DiagnosticsTab />)

    expect(systemDiagnosticsService.startMetricsSync).toHaveBeenCalledTimes(1)
    expect(systemDiagnosticsService.loadMetrics).toHaveBeenCalledTimes(1)
    expect(systemDiagnosticsService.stopMetricsSync).not.toHaveBeenCalled()

    unmount()

    expect(systemDiagnosticsService.stopMetricsSync).toHaveBeenCalledTimes(1)
  })

  it('runs the checks on demand and renders the results the service pushes', async () => {
    vi.mocked(systemDiagnosticsService.runDiagnostics).mockResolvedValue(results)

    render(<DiagnosticsTab />)
    fireEvent.click(screen.getByText('Run diagnostics'))

    await waitFor(() => {
      expect(systemDiagnosticsService.runDiagnostics).toHaveBeenCalledTimes(1)
    })

    pushDiagnostics(results)

    await waitFor(() => {
      expect(screen.getByText('CPU Health Check')).toBeTruthy()
      expect(screen.getByText('Disk Health Check')).toBeTruthy()
      expect(screen.getByText('CPU usage is 45.2%')).toBeTruthy()
    })
  })

  it('shows the empty-run sentence before anything has run', () => {
    render(<DiagnosticsTab />)

    expect(screen.getByText(/Nothing run in this tab yet/)).toBeTruthy()
    expect(screen.getByText('no run yet')).toBeTruthy()
  })
})
