---
title: TraceService
type: atlas-service
path: frontend/src/services/domain/TraceService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# TraceService

**Path**: `frontend/src/services/domain/TraceService.ts`
**Type**: service — `class TraceService` (not exported) behind the singleton `traceService`

## Purpose

Flow tracing with sequence numbers, per-flow counters and tags: one call site per step of a flow,
each emitting one log row through `frontendLoggingService` with a `[FLOW TRACE #N]` prefix so the
whole flow filters out of the general log stream.

## Exported API

```typescript
traceService.trace(flow: string, step: string, context?: TraceContext, tags?: TraceTag[]): void
traceService.reset(): void            // counters and the timer origin (testing)
```

`TraceTag` is a closed union: `lifecycle`, `data`, `api-call`, `streaming`, `error`, `performance`,
`user-action`, `state-change`, `validation`, `cache`, `sync`.

## Data Flow / Notes

- **Two gates, checked before anything is built**: `loggingConfigService.isTracingEnabled()` (off by
  default — tracing writes nothing until a person enables it) and
  `loggingConfigService.shouldLog('FlowTrace', 'info')` (the flow-trace flag and the sampling rate).
  Both return early, so a disabled trace costs two booleans.
- **Each call emits one `info` row** on source `FlowTrace`, carrying `traceId` (`<flow>-<n>`), the
  global `sequence`, both timestamps (`timestamp` absolute ms, `perfTime` relative to the service's
  construction), the tags, and the merged context.
- **There is no in-memory buffer.** The trace goes straight into the logging pipeline; the rows are
  read wherever the Logs page and the trace analysis read any other log.
- `reset()` zeroes the sequence, clears the per-flow counters and re-origins the relative clock.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `frontendLoggingService` | `../frontendLoggingService` | the row every trace emits |
| `loggingConfigService` | `./LoggingConfigService` | the two gates (enabled, sampling) |

## Consumers

17 files (measured across `frontend/src`, `__tests__` excluded) with **206** `traceService.trace(`
call sites — hooks (`useAgentInteraction`, `useAgentSelection`, `useSessionManagement`),
`providers/CognitiveHubProvider`, the debugging components (`TraceAnalysis`, `DatabaseTools`), the
stores (`agentStore`), and ten sibling services including `StreamingService`, `SessionService`,
`HistoryService`, `DebugActionsService` and `ProfileService`.

## Usage Example

```ts
traceService.trace('ChatFlow', 'sendMessage', { contentLength: 100 }, ['lifecycle', 'user-action'])
```

## Related

- [[atlas/ui/services/domain/LoggingConfigService|LoggingConfigService]] — the switch and sampling rate
- [[atlas/ui/services/frontendLoggingService|frontendLoggingService]] — where a trace row lands

## Deprecation / Obsolete Notes

Active — the widest-used tracer in the app, no deprecation markers. Because tracing is off by default,
most of those 206 call sites emit nothing until it is enabled.
