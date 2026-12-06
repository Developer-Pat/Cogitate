---
title: RunFailurePanel
type: atlas-component
path: frontend/src/components/features/workflowExecution/RunFailurePanel.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# RunFailurePanel

**Path**: `frontend/src/components/features/workflowExecution/RunFailurePanel.tsx`
**Last Updated**: 2026-12-06

## Purpose

The run-level failure alert. A failed run's other surfaces are per-step text and a log line; this panel
is what the run *as a whole* says. It renders nothing unless `execution.status === 'failed'`, so it is
safe to mount unconditionally.

Its shape is two facts and a rule:

- **The one statement** — `execution.failureStatement`, trimmed, is the single wording the run's log and
  toast also carry (the provider and model the run resolved). It leads.
- **The raw exception** — `execution.error`, trimmed, is shown *instead* when no statement exists: a
  non-LLM failure has no offender to finger, so no name is invented. With neither, the fallback line is
  `The run failed and recorded no error detail.`
- **Technical detail** — when both exist, the raw exception stays reachable inside a `<details>` whose
  summary is `Technical detail`, tipped `The raw exception the run recorded`. The statement is never
  replaced by the exception, and the exception is never dropped.

The alert is `role="alert"`, so a run that fails while the view is open is announced.

## Props Interface

```typescript
interface RunFailurePanelProps {
  execution: WorkflowExecution
  className?: string
}
```

`failureStatement` is optional on `WorkflowExecution` (`frontend/src/types/workflows.ts`).

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `WorkflowExecution` | Type | `status`, `failureStatement`, `error` |

No hooks, no state, no service. It is a pure render of the execution record, and the only component in
this directory with no local state.

## Usage Example

```tsx
{selectedExecution && <RunFailurePanel execution={selectedExecution} className="mb-6" />}
```

## State Used

None.

## Test hooks

`data-testid="run-failure-panel"` on the alert; `run-failure-statement` on the statement line;
`run-failure-raw` on the raw exception — used by the fallback line and the `<details>` body alike.

## Related Components

- `frontend/src/components/features/workflowExecution/WorkflowRunner.tsx` — the only consumer; mounts it
  whenever an execution is selected, between `ExecutionControls` and `ProgressTracker`.
- `frontend/src/components/features/workflowExecution/__tests__/RunFailurePanel.test.tsx` — pins the
  three branches: silent while not failed, statement over exception, exception without an invented name.
