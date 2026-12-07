---
title: WorkflowPreview
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowPreview.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---
# WorkflowPreview

**Path**: `frontend/src/components/features/workflows/WorkflowPreview.tsx`
**Last Updated**: 2026-12-01

## Purpose

Read-only modal that renders a workflow template in full: the header name and description; a Template Information grid (category, version, author, Public/Private, complexity, step count); tags; the ordered steps with type badges, agent id and next-step names; inputs with type, required marker and default; outputs with type and source step; and an Additional Information grid (estimated duration in seconds or minutes, required capabilities, execution count, success rate). The footer prints created and updated dates and carries "Edit Template" and "Execute Workflow" (always enabled). Mutations are delegated to the parent through `onEdit` and `onExecute`.

**The Edit refusal.** "Edit Template" is disabled when `template.isCustomizable` is false, and the disabled state explains itself: the button sits inside a `tooltip` span carrying `Read-only template — editing is turned off`, and its accessible name becomes `Edit template (read-only)`. The flag is the template's own — read from the served `is_customizable` in the list — so a template is read-only only when its row says so (the editor's "Allow customization by other users" box saves that value). On an editable template the span, the tip and the refusal name are all absent, so nothing changes there.

## Props Interface

```typescript
export interface WorkflowPreviewProps {
  template: WorkflowTemplate;
  onClose: () => void;
  onExecute: (templateId: string, inputs?: Record<string, unknown>) => void;
  onEdit: (template: WorkflowTemplate) => void;
  className?: string;
}
```

`className` is destructured as `_className` and unused.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` | Library | `React.FC` typing |
| `WorkflowPreviewProps`, `WorkflowTemplate`, `WorkflowStep`, `WorkflowInput`, `WorkflowOutput` | Types | Props and the rendered shapes |

No hooks, stores, services or API calls.

## Usage Example

```tsx
{showPreview && selectedTemplate && (
  <WorkflowPreview
    template={selectedTemplate}
    onClose={handleClosePreview}
    onExecute={handleTemplateExecute}
    onEdit={handleTemplateEdit}
  />
)}
```

## State Used

None. Badge colours, the duration format and the other derived values are computed inline.

## Shell

The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-xl` — a template preview is a data panel. Escape, the backdrop click, focus containment and the `dialog` role come from the native `<dialog>`; the panel is the plain token-width box, never `modal-box`. Mounted is open: the parent renders it only while the surface should be up.

## Related Components

- `frontend/src/pages/WorkflowTemplates.tsx` — the page that owns the selection and renders the modal.
- `frontend/src/components/features/workflows/WorkflowEditor.tsx` — the editing counterpart opened through `onEdit`.
- `frontend/src/components/features/workflows/WorkflowImport.tsx` — the import modal on the same page.
- `frontend/src/components/features/workflows/WorkflowCard.tsx` — the card listing that surfaces this preview.
