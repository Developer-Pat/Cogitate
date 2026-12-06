---
title: WorkflowTemplateTableRow
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowTemplateTableRow.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowTemplateTableRow

**Path**: `frontend/src/components/features/workflows/WorkflowTemplateTableRow.tsx`
**Last Updated**: 2026-12-01

## Purpose

One template row. The name is a **button** and is the selection target — `onSelect` — so the row is
reachable from the keyboard; a selected row takes the primary tint. Cells: name with the description
beneath it, category, a type badge, version, up to three tag badges plus a `+N` overflow, and the updated
date (falling back to the created date, `—` when neither exists).

The actions cell holds:

- **Run** (▶) — `onExecute`.
- **Edit** (✏️) — rendered disabled with the tooltip "Edit"; workflow-step editing is not implemented.
- **Reset** (↺) — only when the parent passes `onReset`, which `WorkflowTemplateTable` does for monitor templates; `aria-label` reads "Reset the dedup checkpoint".

`onDelete` is accepted but unused — the row renders no delete action.

## Type badge colours

| `workflowType` | Class |
|---|---|
| `multi_agent` | secondary, outline |
| `advanced` | accent |
| `monitor`, `workflow` | primary |
| `file-processing`, `file-clerk` | warning |
| `batch-orchestration`, `boss-agent` | info |
| anything else (including the `simple` default) | ghost |

## Props Interface

```typescript
interface Props {
  template: WorkflowTemplate
  isSelected: boolean
  onSelect: () => void
  onEdit: () => void
  onExecute: () => void
  onReset?: () => void
  onDelete?: () => void
  isLoading: boolean
}
```

`onEdit` and `onDelete` are destructured but unused.

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `WorkflowTemplate` | Type | Row data |

## Usage Example

```tsx
<WorkflowTemplateTableRow
  template={tpl}
  isSelected={selectedTemplateId === tpl.id}
  onSelect={() => onSelect(tpl)}
  onEdit={() => onEdit(tpl)}
  onExecute={() => onExecute(tpl.id)}
  onReset={isMonitor ? () => onReset(tpl.id) : undefined}
  isLoading={loading}
/>
```

## State Used

None — the row is fully controlled.

## Related Components

- `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx` — owner.
- `frontend/src/components/features/workflows/WorkflowTemplateTableFilters.tsx` — sibling filter bar.
