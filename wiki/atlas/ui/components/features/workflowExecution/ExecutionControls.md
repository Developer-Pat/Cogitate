---
title: ExecutionControls
type: atlas-component
path: frontend/src/components/features/workflowExecution/ExecutionControls.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# ExecutionControls

**Path**: `frontend/src/components/features/workflowExecution/ExecutionControls.tsx`
**Last Updated**: 2026-12-01

## Purpose

The workflow-run status card and its four buttons. Enablement is derived from `execution.status` plus two local flags:

| Button | Enabled when |
|---|---|
| Start | no execution, or status `completed` / `failed` / `cancelled`; further disabled while `isExecuting` |
| Pause | status `running` and not paused locally |
| Resume | status `running` and paused locally |
| Stop | status `running` or `paused` and no stop requested |

Start shows a spinner while `isExecuting`; Stop shows "Stopping..." after it is pressed, and the flag clears when the execution status becomes `cancelled`. Pause and Resume only flip the local flags and call `onPause` / `onResume` — the parent decides what those do. The card also shows status icon and colour, the start time when present, and an execution-details grid (execution id, template id, duration).

## Props Interface

```typescript
interface ExecutionControlsProps {
  execution?: WorkflowExecution | null
  isExecuting: boolean
  onStart: () => void
  onPause: () => void
  onStop: () => void
  onResume: () => void
  className?: string
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `WorkflowExecution` (`frontend/src/types/workflows.ts`) | Type | Execution status and details |

## Usage Example

```tsx
<ExecutionControls
  execution={selectedExecution}
  isExecuting={isExecuting || loading}
  onStart={handleStart}
  onPause={handlePause}
  onStop={handleStop}
  onResume={handleResume}
/>
```

## State Used

| State | Type | Purpose |
|---|---|---|
| `isPaused` | `boolean` | Local pause display state; drives Pause/Resume enablement |
| `stopRequested` | `boolean` | Marks a stop in flight; resets when the status becomes `cancelled` |

## Related Components

- `frontend/src/components/features/workflowExecution/WorkflowRunner.tsx` — owner; wires the handlers and `isExecuting`.
- `frontend/src/components/features/workflowExecution/ProgressTracker.tsx` — progress display for the same execution.
- `frontend/src/components/features/workflowExecution/ResultViewer.tsx` — results display.
