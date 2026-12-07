---
title: LoggingConfigService
type: atlas-service
path: frontend/src/services/domain/LoggingConfigService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# LoggingConfigService

**Path**: `frontend/src/services/domain/LoggingConfigService.ts`
**Type**: service — `class LoggingConfigService` (not exported) behind the singleton `loggingConfigService`

## Purpose

The runtime switches for the logging pipeline: flow traces on/off, the trace sampling rate,
deduplication, backend logging and tracing. In memory only — no request, no persistence, no
subscribers.

## Exported API

```typescript
interface LoggingConfig {
  enableFlowTraces: boolean      // default false
  enableDeduplication: boolean   // default true
  traceSamplingRate: number      // 0..1, default 1.0
  backendLoggingEnabled: boolean // default true
  enableTracing: boolean         // default false
}

loggingConfigService.getConfig(): LoggingConfig            // a copy
loggingConfigService.updateConfig(updates: Partial<LoggingConfig>): void
loggingConfigService.reset(): void                          // back to the defaults
loggingConfigService.shouldLog(source: string, level: string): boolean
loggingConfigService.isDeduplicationEnabled(): boolean
loggingConfigService.isBackendLoggingEnabled(): boolean
loggingConfigService.isTracingEnabled(): boolean
```

## Data Flow / Notes

- **`shouldLog(source, level)` — source first.** Errors and criticals always pass. A `FlowTrace`
  source is refused unless `enableFlowTraces`, then sampled against `traceSamplingRate` with
  `Math.random()`. Every other source/level passes.
- **Nothing is persisted.** `reset()` restores the module's defaults and a page reload does the same;
  a change lives for the session that made it.
- **No subscription exists.** Consumers read `getConfig()` when they need it; the settings panel polls
  it on a timer rather than being notified. A component that renders a switch keeps its own state and
  re-reads the service to stay in step.
- The gates are two separate flags: `enableTracing` decides whether `TraceService` writes at all, and
  `enableFlowTraces` decides whether flow traces pass `shouldLog`.

## Dependencies

None — the module is self-contained.

## Consumers

Four files (measured across `frontend/src`, `__tests__` excluded):

- `components/settings/LoggingConfigPanel.tsx` — `getConfig` (polled on an interval) and
  `updateConfig` for every switch.
- `components/features/debugging/TraceControls.tsx` — `getConfig`, `updateConfig` and `reset`.
- `services/frontendLoggingService.ts` — the deduplication and backend-logging flags.
- `services/domain/TraceService.ts` — the two trace gates.

## Usage Example

```ts
loggingConfigService.updateConfig({ enableFlowTraces: true, traceSamplingRate: 0.25 })
traceService.trace('ChatFlow', 'sendMessage')     // now one row per four, on average
```

## Related

- [[atlas/ui/services/domain/TraceService|TraceService]] — the tracer this service gates
- [[atlas/ui/services/frontendLoggingService|frontendLoggingService]] — the pipeline that reads the
  deduplication and backend flags

## Deprecation / Obsolete Notes

Active — four consumers, no deprecation markers. In-memory by design: no endpoint exists for it.
