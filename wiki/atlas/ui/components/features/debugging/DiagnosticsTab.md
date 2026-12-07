---
title: DiagnosticsTab
type: atlas-component
path: frontend/src/components/features/debugging/DiagnosticsTab.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---

# DiagnosticsTab

**Path**: `frontend/src/components/features/debugging/DiagnosticsTab.tsx`
**Last Updated**: 2026-12-07

## Purpose

The MANUAL system-diagnostics panel behind the Debugging page's **Diagnostics** tab: the live
CPU/memory/disk metrics (a 10-second poll) and a button that runs the backend's three health checks. It is
the surface a user reaches when the app misbehaves — Exa's automatic sweep on application
initialisation is a separate mechanism, not this panel.

It is also the only consumer of [[atlas/ui/services/domain/SystemDiagnosticsService|SystemDiagnosticsService]].
The poll's lifecycle is the component's: `startMetricsSync()` on mount, `stopMetricsSync()` on unmount, so
no import of the service can leave a timer running.

## Props Interface

The component takes **no props**.

## Structure

- **Header card** — the panel's name, one sentence on what it shows (and that Exa's sweep is separate),
  and the **Run diagnostics** button (`btn-primary`, disabled while a run is in flight, tooltip left).
- **Metric cards** — one per metric from the poll: name, status badge (`healthy` / `warning` /
  `critical`), the value with its unit (`percent` renders as `%`), a bar whose colour turns `bg-error`
  past the metric's threshold, and the threshold itself. The bar's `aria-label` carries the full reading.
- **Check results** — a three-column table (Status badge, Check, Detail) fed by the service's
  diagnostics cache. Before anything has run it renders *"Nothing run in this tab yet — press Run
  diagnostics for the server's CPU, memory and disk checks."*, and the card's badge reads `no run yet`.
- **Empty metrics state** — before the first poll returns: *"No metrics yet — the first poll lands
  within 10 seconds."*

## Data

| Call | Source | Purpose |
|---|---|---|
| `systemDiagnosticsService.subscribeToMetrics(setMetrics)` | `@/services/domain/SystemDiagnosticsService` | the metric cards; the callback fires immediately with the cache, then on every poll |
| `systemDiagnosticsService.subscribeToDiagnostics(setResults)` | same | the results table; the service pushes after every run |
| `systemDiagnosticsService.startMetricsSync()` / `stopMetricsSync()` | same | mounts/stops the 10 s poll |
| `systemDiagnosticsService.loadMetrics()` | same | the immediate read on mount (a refusal is toasted) |
| `systemDiagnosticsService.runDiagnostics()` | same | the Run button; a refusal is toasted with the server's message |
| `useNotificationStore` (`addSuccess`, `addError`) | `@/stores/notificationStore` | the run summary and every failure |

## State Used

Local: `metrics` (the pushed cache), `results` (the pushed cache), `running` (the button's in-flight
guard). No store besides the notification toasts.

## Related Components

- `frontend/src/pages/Debugging.tsx` — the host; renders this tab for `activeTab === 'diagnostics'`
- `frontend/src/services/domain/SystemDiagnosticsService.ts` — the client it drives
- `frontend/src/components/features/debugging/LiveMonitoring.tsx` — the sibling tab (mock sessions + the
  monitoring WebSocket; this tab is the real system numbers)
