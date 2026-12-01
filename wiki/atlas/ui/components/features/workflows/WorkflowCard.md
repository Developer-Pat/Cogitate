---
title: WorkflowCard
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowCard.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# WorkflowCard

**Path**: `frontend/src/components/features/workflows/WorkflowCard.tsx`
**Last Updated**: 2026-12-01

## Purpose

A compact, selectable card for a workflow **template**. The header carries the name, a complexity badge (simple / medium / complex) and a Public or Private badge, then the two-line description. The body shows category, version, step count and author; up to three tag badges with a `+N more` overflow; and three stats — executions, success rate as a rounded percentage, and average execution time (minutes when over 60 seconds). The footer prints the updated and created dates.

Clicking anywhere selects the template through `onSelect`. Execute and Export are active; Edit is rendered disabled with the tooltip "Edit workflow steps — not yet implemented". The card holds no state.

## Props Interface

Defined in `frontend/src/types/workflows.ts`:

```typescript
export interface WorkflowCardProps {
  template: WorkflowTemplate;
  onSelect: (template: WorkflowTemplate) => void;
  onExecute: (templateId: string, inputs?: Record<string, unknown>) => void;
  onEdit: (template: WorkflowTemplate) => void;
  onExport: (template: WorkflowTemplate) => void;
  isSelected?: boolean;
  className?: string;
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` | Library | `React.FC` typing and the click handlers |
| `WorkflowCardProps`, `WorkflowTemplate` | Types | Props and the rendered shape |

No hooks, stores, services or context — presentational only.

## Usage Example

```tsx
<WorkflowCard
  template={template}
  onSelect={setSelected}
  onExecute={runWorkflow}
  onEdit={openEditor}
  onExport={exportTemplate}
  isSelected={selectedId === template.id}
/>
```

## State Used

None. Selection styling (`border-primary ring-2 ring-primary/30`) and layout overrides come from props.

## Related Components

- `frontend/src/components/features/workflows/WorkflowEditor.tsx` — editing surface reached through `onEdit`.
- `frontend/src/components/features/workflows/WorkflowPreview.tsx` — the read-only detail modal for a template.
- `frontend/src/components/features/workflows/WorkflowTemplateTable.tsx` — table-based listing of the same templates.
- `frontend/src/components/features/workflows/WorkflowSelectionModal.tsx` — the picker that lists templates for selection.
- `frontend/src/components/features/workflows/WorkflowListCard.tsx` — the card for a workflow *list*, a different subject.
