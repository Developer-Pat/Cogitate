/**
 * DiagnosticsTab — the manual system-diagnostics surface, on the Debugging page.
 *
 * Two things, both from the backend: the live metrics (a 10-second poll) and one run of the three
 * server-side checks. The MANUAL path a user reaches when the app is misbehaving — Exa's automatic
 * sweep on initialisation is a separate mechanism and lives elsewhere.
 *
 * THE POLL IS OURS (comp 135): `startMetricsSync()` on mount, `stopMetricsSync()` on unmount. The
 * service no longer starts a timer when its module is imported.
 */

import { useCallback, useEffect, useState } from 'react'
import {
  systemDiagnosticsService,
  type DiagnosticResult,
  type SystemMetric,
} from '@/services/domain/SystemDiagnosticsService'
import { useNotificationStore } from '@/stores/notificationStore'

const STATUS_BADGE: Record<string, string> = {
  healthy: 'badge-success',
  pass: 'badge-success',
  warning: 'badge-warning',
  critical: 'badge-error',
  fail: 'badge-error',
}

function MetricCard({ metric }: { metric: SystemMetric }) {
  const pct = Math.max(0, Math.min(100, metric.value))
  return (
    <div className="card bg-base-100 border border-base-300 rounded-lg p-4">
      <div className="flex items-center justify-between">
        <h4 className="font-semibold text-sm">{metric.name}</h4>
        <span className={`badge badge-sm ${STATUS_BADGE[metric.status] ?? 'badge-ghost'}`}>
          {metric.status}
        </span>
      </div>
      <div className="mt-1 text-2xl font-bold">
        {metric.value.toFixed(1)}
        <span className="text-sm font-normal text-readout ml-1">{metric.unit === 'percent' ? '%' : metric.unit}</span>
      </div>
      <div
        className={`mt-2 h-1.5 rounded-full ${pct >= metric.threshold ? 'bg-error' : 'bg-success'}`}
        style={{ width: `${pct}%` }}
        role="img"
        aria-label={`${metric.name}: ${metric.value.toFixed(1)} ${metric.unit}, threshold ${metric.threshold}`}
      />
      <div className="mt-1 text-xs text-readout">threshold {metric.threshold}</div>
    </div>
  )
}

function ResultRow({ result }: { result: DiagnosticResult }) {
  return (
    <tr>
      <td>
        <span className={`badge badge-sm ${STATUS_BADGE[result.status] ?? 'badge-ghost'}`}>
          {result.status}
        </span>
      </td>
      <td className="font-medium">{result.name}</td>
      <td className="text-sm text-readout">{result.message}</td>
    </tr>
  )
}

export function DiagnosticsTab() {
  const { addSuccess, addError } = useNotificationStore()
  const [metrics, setMetrics] = useState<SystemMetric[]>([])
  const [results, setResults] = useState<DiagnosticResult[]>([])
  const [running, setRunning] = useState(false)

  useEffect(() => {
    const unsubscribeMetrics = systemDiagnosticsService.subscribeToMetrics(setMetrics)
    const unsubscribeDiagnostics = systemDiagnosticsService.subscribeToDiagnostics(setResults)
    systemDiagnosticsService.startMetricsSync()
    systemDiagnosticsService.loadMetrics().catch((err: unknown) => {
      addError('Diagnostics', `Metrics unavailable: ${err instanceof Error ? err.message : String(err)}`)
    })
    return () => {
      systemDiagnosticsService.stopMetricsSync()
      unsubscribeMetrics()
      unsubscribeDiagnostics()
    }
  }, [addError])

  const handleRun = useCallback(async () => {
    setRunning(true)
    try {
      const ran = await systemDiagnosticsService.runDiagnostics()
      const failed = ran.filter((r) => r.status === 'fail').length
      const warned = ran.filter((r) => r.status === 'warning').length
      addSuccess(
        'Diagnostics',
        `${ran.length} checks ran — ${failed} failed, ${warned} warning${warned === 1 ? '' : 's'}.`,
      )
    } catch (err: unknown) {
      addError('Diagnostics', `The diagnostic run failed: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setRunning(false)
    }
  }, [addSuccess, addError])

  return (
    <div className="space-y-4">
      <div className="card bg-base-100 border border-base-300 rounded-lg p-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-sm">System diagnostics</h3>
            <p className="text-xs text-readout mt-0.5">
              Live metrics from the backend, refreshed every 10 seconds, and a manual run of its three
              health checks. The automatic sweep Exa runs on start-up is a separate mechanism.
            </p>
          </div>
          <button
            className="btn btn-sm btn-primary tooltip tooltip-left"
            data-tip="Run the backend's three system health checks now"
            onClick={handleRun}
            disabled={running}
          >
            {running ? 'Running…' : 'Run diagnostics'}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {metrics.length === 0 ? (
          <div className="card bg-base-100 border border-base-300 rounded-lg p-4 col-span-full text-sm text-readout">
            No metrics yet — the first poll lands within 10 seconds.
          </div>
        ) : (
          metrics.map((metric) => <MetricCard key={metric.name} metric={metric} />)
        )}
      </div>

      <div className="card bg-base-100 border border-base-300 rounded-lg overflow-hidden">
        <div className="px-4 py-2 border-b border-base-300 flex items-center justify-between">
          <h4 className="font-semibold text-sm">Check results</h4>
          <span className="text-xs text-readout">{results.length > 0 ? `${results.length} result(s)` : 'no run yet'}</span>
        </div>
        {results.length === 0 ? (
          <div className="p-4 text-sm text-readout">
            Nothing run in this tab yet — press Run diagnostics for the server's CPU, memory and disk checks.
          </div>
        ) : (
          <table className="table table-sm">
            <thead>
              <tr>
                <th>Status</th>
                <th>Check</th>
                <th>Detail</th>
              </tr>
            </thead>
            <tbody>
              {results.map((result) => (
                <ResultRow key={result.id} result={result} />
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

export default DiagnosticsTab
