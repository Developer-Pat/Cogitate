---
title: WorkflowRunner
type: atlas-component
path: frontend/src/components/features/workflowExecution/WorkflowRunner.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# WorkflowRunner

**Path**: `frontend/src/components/features/workflowExecution/WorkflowRunner.tsx`
**Last Updated**: 2026-12-01

## Purpose

Runs one workflow template from the UI. It renders the template's configuration card, the execution controls, the run-level failure panel, the progress tracker and the result viewer, and surfaces the hook's error in an inline alert. It is the container a page drops in to run a `WorkflowTemplate`.

## Props Interface

```ts
interface WorkflowRunnerProps {
  template: WorkflowTemplate;
  onExecutionComplete?: (execution: WorkflowExecution) => void;
  onExecutionError?: (error: string) => void;
  className?: string;
}
```

`onExecutionComplete` fires when the selected execution reaches `completed`; `onExecutionError` fires on `failed` (or when starting throws), with the execution's error text.

## Template inputs — two shapes

- **Array** (`{name, type, defaultValue}` entries): the effect seeds the input values, and the card renders one text input per entry, with `*` for required and min / max / enum hints from `validation`.
- **Keyed config object** (`{key: {type, default | defaultValue}}`, the monitoring templates): the effect seeds the defaults from `default` or `defaultValue`, but the card renders no input fields — such a template runs on its defaults. The normalization exists because calling `forEach` on the object shape crashed the runner.

## Run orchestration

- **Start** — `template.workflowType === 'multi_agent'` selects the multi-agent endpoint, anything else the simple one. Inputs come from the configuration card. The inline `useState` flag shows the spinner and blocks a second press.
- **Stop** — cancels the selected execution through the hook.
- **Pause / Resume** — the handlers only log a warning; the controls flip their local flags but no execution call is made.
- **Completion monitor** — on `completed`, `failed` or `cancelled` the effect logs and calls the matching prop callback (`cancelled` is logged only).

## Progress

`useWorkflowProgress(selectedExecution?.id, ...)` is wired, but the hook pins SSE off today (`sseEnabled = false` in `frontend/src/hooks/useSSE.ts`), so progress comes from the 2-second polling inside `useWorkflowExecution`. The hook's `disconnect` is still registered through `setSSEDisconnect` so cancelling can tear the stream down.

## Dependencies

| Dependency | Type | Purpose |
| --- | --- | --- |
| `useWorkflowExecution` (`frontend/src/hooks/useWorkflowExecution.ts`) | Hook | Start / cancel, the selected execution, polling, error |
| `useWorkflowProgress` (`frontend/src/hooks/useSSE.ts`) | Hook | Progress stream handle (disabled today) |
| `ExecutionControls` | Component | Start / pause / resume / stop buttons |
| `RunFailurePanel` | Component | The failed-run alert: the one statement naming the failing service, the raw error beneath it; renders nothing unless the run failed |
| `ProgressTracker` | Component | Live percentage, estimate, steps and logs |
| `ResultViewer` | Component | Outputs, logs and steps |
| `frontendLoggingService` | Service | Lifecycle logging |
| `WorkflowTemplate`, `WorkflowExecution` | Types | Prop typing |

## API Calls

All requests go through `useWorkflowExecution` -> `workflowService`:

| Operation | Call | Endpoint |
| --- | --- | --- |
| Start (simple) | `executeTemplate` | `POST /api/v1/workflows/execute` (120 s timeout) |
| Start (multi-agent) | `executeTemplate` | `POST /api/v1/multi-agent/execute` |
| Stop | `cancelExecution` | `POST /api/v1/workflows/executions/{id}/cancel` |
| Status poll (every 2 s) | `getExecution` | `GET /api/v1/workflows/{id}/status` |

## Usage Example

```tsx
<WorkflowRunner
  template={template}
  onExecutionComplete={(execution) => setLastResult(execution)}
  onExecutionError={(error) => setLastError(error)}
  className="max-w-4xl mx-auto"
/>
```

## State Used

- `executionInputs` — the current field values, seeded from the template effect.
- `isExecuting` — start in flight; feeds `ExecutionControls`.
- Hook state: `selectedExecution`, `loading`, `error`.

## Related Components

- `frontend/src/components/features/workflowExecution/ExecutionControls.tsx`
- `frontend/src/components/features/workflowExecution/RunFailurePanel.tsx`
- `frontend/src/components/features/workflowExecution/ProgressTracker.tsx`
- `frontend/src/components/features/workflowExecution/ResultViewer.tsx`
- `frontend/src/hooks/useWorkflowExecution.ts`
- `frontend/src/services/domains/llm/workflowService.ts`
