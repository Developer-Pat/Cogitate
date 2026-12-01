---
title: ResultViewer (workflowExecution)
type: atlas-component
path: frontend/src/components/features/workflowExecution/ResultViewer.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# ResultViewer (workflowExecution)

**Path**: `frontend/src/components/features/workflowExecution/ResultViewer.tsx`
**Last Updated**: 2026-12-01

## Purpose

The execution-results card: three tabs, an Export action, per-item copy, and a summary row.

- **Outputs** — one block per output key, pretty-printed (strings verbatim, objects as indented JSON), each with a Copy button.
- **Logs (n)** — level icon and colour, optional step id, timestamp and message; a log that carries `data` gets a Show data / Hide data toggle over a JSON block.
- **Steps (n)** — status colour, duration, retry count, the error and the step output inside a `<details>`.
- **Export** — downloads the whole execution as `workflow-execution-<id>.json`; disabled when there are no outputs and no logs.
- **Summary** — status, duration and completion time.

Copy writes to the clipboard through `navigator.clipboard` and records a line via `frontendLoggingService`.

## Props Interface

```typescript
interface ResultViewerProps {
  execution: WorkflowExecution
  className?: string
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `WorkflowExecution` | Type | Execution data |
| `frontendLoggingService` | Service | Logs the copy action |
| `react` (`useState`) | Hook | Active tab and expanded log rows |

## Usage Example

```tsx
<ResultViewer execution={selectedExecution} className="mb-6" />
```

## State Used

- `activeTab`: `'outputs' | 'logs' | 'steps'` (default `outputs`).
- `expandedLogs`: `Set<number>` of log indexes whose `data` is open.

## Related Components

- `frontend/src/components/features/workflowExecution/WorkflowRunner.tsx` — owner.
- `frontend/src/components/features/testing/ResultViewer.tsx` — testing-area namesake, a different data shape.
