---
title: ProgressTracker
type: atlas-component
path: frontend/src/components/features/workflowExecution/ProgressTracker.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# ProgressTracker

**Path**: `frontend/src/components/features/workflowExecution/ProgressTracker.tsx`
**Last Updated**: 2026-12-01

## Purpose

Live view of one workflow execution: the overall percentage, the run-time estimate, the per-step list, the stream-connection badge, the execution log panel and a status-count grid. It renders from the execution snapshot prop plus an optional progress event the parent forwards.

- **Percentage** — with step executions, completed / total x 100. With none, it falls back to status: `completed` 100, `running` 50, anything else 0.
- **Run-time estimate** — `useRunEstimator(execution.id)` subscribes to the event bus (`batch:*` and `workflow:<id>:*`) and turns the backend's `batch:done` events into done / total, elapsed and remaining time. It renders under the bar (`2/10 batches • ~20s remaining`) and as a completion line (`Completed N batches in Ns`) when the run finishes.
- **Logs** — parsed `progressData` messages append to a rolling buffer of the last 100. With no messages the panel falls back to `execution.executionResult` (result, completed_at, agent_name), then `execution.logs`, then a status placeholder.
- **Step list and count grid** — render only when the execution has more than one step; the list shows status icon/colour, duration, the error and the step output.

## Props Interface

```typescript
interface ProgressTrackerProps {
  execution: WorkflowExecution;
  progressData?: SSEEvent | null;
  progressStatus: 'idle' | 'connecting' | 'connected' | 'error' | 'closed';
  className?: string;
}
```

`SSEEvent` comes from `frontend/src/services/sseClient.ts`; `WorkflowExecution` and `StepExecution` from `frontend/src/types/workflows.ts`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useEffect`) | Hook | `currentStep` + the rolling log buffer; the effect parses an incoming event |
| `useRunEstimator` (`frontend/src/hooks/useRunEstimator.ts`) | Hook | done/total + remaining-time estimate from the bus's `batch:done` events |
| `frontendLoggingService` | Service | Logs an event-parse failure |
| `WorkflowExecution`, `StepExecution` | Types | Execution snapshot and step statuses |
| `SSEEvent` | Type | Payload shape forwarded by the parent |
| daisyUI / theme vars | Styling | `progress`, `badge`, `card` and the card CSS variables |

The component does not open a connection. The parent owns the stream; `useWorkflowProgress` currently pins SSE off (`sseEnabled = false` in `frontend/src/hooks/useSSE.ts`), so in practice `progressStatus` reads Disconnected and the snapshot updates arrive from the 2-second polling in `useWorkflowExecution`.

## Usage Example

```tsx
<ProgressTracker
  execution={selectedExecution}
  progressData={progressData}
  progressStatus={progressStatus}
  className="mb-6"
/>
```

## State Used

| State | Type | Purpose |
|---|---|---|
| `currentStep` | `string \| null` | `stepId` from the latest event; marks the "Currently executing..." row |
| `progressLogs` | `string[]` | Rolling buffer (last 100) of event messages |
| `estimate` | `RunEstimate \| null` | Hook state: done, total, elapsed, remaining, finished |

## Related Components

- `frontend/src/components/features/workflowExecution/WorkflowRunner.tsx` — parent; owns the stream and the execution snapshot.
- `frontend/src/components/features/workflowExecution/ExecutionControls.tsx` — start/pause/stop controls for the same execution.
- `frontend/src/components/features/workflowExecution/ResultViewer.tsx` — results panel below the tracker.
- `frontend/src/hooks/useRunEstimator.ts` — the estimate's event-bus consumer.
