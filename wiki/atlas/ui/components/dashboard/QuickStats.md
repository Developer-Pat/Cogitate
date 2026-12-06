---
title: QuickStats
type: atlas-component
path: frontend/src/components/dashboard/QuickStats.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# QuickStats

**Path**: `frontend/src/components/dashboard/QuickStats.tsx`

## Purpose

Four DaisyUI `stat` tiles at a glance: **System Status**, **CPU Usage**, **Memory Usage**, **Recent
Logs**. No props — it fetches its own data through three hooks. The tiles are summary only; none of
them is a link.

## Mounted by no page

The Dashboard does not render this component — its at-a-glance surfaces are `ReadinessCard` above
the Quick Navigation grid, then `LifecycleCard`, `VisualCheckCard` and `MessagePreviewCard`. The
only renderer left is its own test, `components/dashboard/__tests__/QuickStats.test.tsx`.

## The tiles

| Tile | Source | Value | Colour |
|---|---|---|---|
| System Status | `useSystemHealth` | `Loading...` / `Healthy` / `Unhealthy` | neutral while loading, success, error |
| CPU Usage | `useSystemMetrics` (`data.cpu.usage`) | `Loading...`, `N%` rounded, or `N/A` | neutral while loading; >80 error, >60 warning, else success |
| Memory Usage | `useSystemMetrics` (`data.memory.usage`) | `Loading...`, `N%` rounded, or `N/A` | same thresholds as CPU |
| Recent Logs | `useLogStats` (`data.recentActivity`) | `Loading...`, the count, or `N/A` | always info |

The `N/A` branch for CPU and Memory keeps the success colour, because the threshold test falls back
to `0` when the metric is absent — an unmeasured tile reads green.

## Layout

`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8`; each tile is
`stat bg-base-100 shadow-lg rounded-box` with a `stat-title` label and a `stat-value text-2xl` value.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useSystemHealth` | hook (`@/hooks`) | Health verdict for the status tile |
| `useSystemMetrics` | hook (`@/hooks`) | CPU and memory percentages |
| `useLogStats` | hook (`@/hooks`) | Count of recent log activity |

## Usage

```tsx
<QuickStats />
```

## Related

- [[atlas/ui/components/dashboard/NavigationCards|NavigationCards]] — the section the Dashboard
  renders in its place.
- [[atlas/ui/components/dashboard/ReadinessCard|ReadinessCard]] — the system-verdict card the
  Dashboard renders instead.
