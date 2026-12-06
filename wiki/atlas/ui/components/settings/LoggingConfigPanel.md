---
title: LoggingConfigPanel
type: atlas-component
path: frontend/src/components/settings/LoggingConfigPanel.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# LoggingConfigPanel

**Path**: `frontend/src/components/settings/LoggingConfigPanel.tsx`

## Purpose

The LogViewer's **Logging Configuration** card: four toggles and a sampling slider over
`loggingConfigService`'s in-memory config, plus a Reset. It changes runtime logging behaviour for
the session only — the service persists nothing and calls no endpoint.

## The controls

| Control | Field | Default |
|---|---|---|
| Enable Tracing | `enableTracing` | off |
| Enable Flow Traces | `enableFlowTraces` | off |
| Enable Deduplication | `enableDeduplication` | on |
| Backend Logging | `backendLoggingEnabled` | on |
| Trace Sampling Rate | `traceSamplingRate` | 1.0 |

The sampling control is a `range range-primary range-sm`, `0`–`1` step `0.1`, with the percentage in
its label and the raw value (`toFixed(1)`) beside it; the scale is labelled 0% / 10% / 50% / 100%.
**Reset to Defaults** (a ghost button in the card header) restores the five defaults above.

## The summary block

A `bg-base-300` panel repeating the current state as monospace lines — Tracing, Flow Traces,
Deduplication, Backend Logging (✅/❌) and the sampling percentage — so the whole config reads in one
place without scanning the toggles.

## The 1 s poll

An interval re-reads `loggingConfigService.getConfig()` every second and calls
`onConfigChange?.(config)` on **every tick**, not only when the values change. It is how the panel
picks up changes made elsewhere; a caller that treats the callback as "config changed" therefore
fires once a second.

## Props

```typescript
interface LoggingConfigPanelProps {
  onConfigChange?: (config: LoggingConfig) => void
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `loggingConfigService` | service (`@/services/domain/LoggingConfigService`) | `getConfig` / `updateConfig` / `reset` — synchronous, in-memory |
| `LoggingConfig` | type | The five fields above |
| `ToggleSwitch` | component (`components/ui/ToggleSwitch`) | The four switches, `size="md"` |

## Where it renders

`components/features/debugging/LogViewer.tsx` renders it without props (the Settings tab), so the
poll's `onConfigChange` is unused there.

## Related

- [[atlas/ui/components/features/debugging/TraceControls|TraceControls]] — the tracing controls on
  the debugging page.
- `services/domain/LoggingConfigService.ts` — owns `shouldLog()`, which the app's logging paths
  consult for sampling and deduplication.
