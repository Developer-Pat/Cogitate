---
title: WorkflowEditor
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowEditor.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowEditor

**Path**: `frontend/src/components/features/workflows/WorkflowEditor.tsx`
**Last Updated**: 2026-12-06

## Purpose

Modal form for a template's **metadata**: name, description, category, tags, public visibility and customizability. Steps, inputs, outputs and metadata are carried through untouched — the submit only overlays the form fields on the template.

Submit merges the form data, stamps `updatedAt`, calls `onValidate(updatedTemplate)` and calls `onSave` only when validation resolves true; otherwise it renders "Template validation failed". Thrown validation errors are shown in the same error panel. `validationWarnings` is reset on submit but nothing populates it, so the warning panel never renders.

Cancel asks for confirmation through `window.confirm` when the form is dirty, and the shell is mounted with `dismissible={!isDirty}` — while the form is dirty, Escape and a backdrop click are consumed and the dialog stays up, so the only exits are Cancel (which confirms) and Save.

## Props Interface

```typescript
export interface WorkflowEditorProps {
  template: WorkflowTemplate;
  onSave: (template: WorkflowTemplate) => void;
  onCancel: () => void;
  onValidate: (template: WorkflowTemplate) => Promise<boolean>;
  className?: string;
}
```

`className` is accepted and unused. The form values are `WorkflowTemplateFormData`, inferred from `workflowTemplateFormSchema` in `frontend/src/types/workflows.ts`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react-hook-form` (`useForm`) | Library | Form state, `isDirty`, `watch`/`setValue` for tags |
| `@hookform/resolvers` (`zodResolver`) | Library | Zod validation (typed through a `@ts-expect-error` for the resolver/RHF version mismatch) |
| `workflowTemplateFormSchema` | Zod schema | Name 1–100, description 1–500, category required, optional tags, `isPublic`, `isCustomizable` |
| `WorkflowEditorProps`, `WorkflowTemplateFormData` | Types | Props and form typing |

No stores or API calls — persistence and validation belong to the parent.

## Usage Example

```tsx
<WorkflowEditor
  template={editingTemplate}
  onCancel={handleCloseEditor}
  onSave={(template) => updateTemplate(editingTemplate.id, template)}
  onValidate={handleTemplateValidate}
/>
```

## State Used

| State | Source | Purpose |
|---|---|---|
| `isValidating` | `useState` | Disables Save and shows "Validating..." |
| `validationErrors` | `useState` | Red panel on a failed or thrown validation |
| `validationWarnings` | `useState` | Reset on submit, never populated |
| `errors`, `isDirty` | react-hook-form | Field errors; `isDirty` gates Save and the cancel confirmation |
| `currentTags` | `watch('tags')` | The removable tag chips |

Tags are added with Enter in the tag input (duplicates ignored) and removed from their chips; both mark the form dirty.

## Shell

The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-lg` — a metadata form. Escape, the backdrop click, focus containment and the `dialog` role come from the native `<dialog>`; the panel is the plain token-width box, never `modal-box`. Mounted is open: the parent renders it only while the surface should be up.

## Related Components

- `frontend/src/pages/WorkflowTemplates.tsx` — the page that renders it and wires `onSave` / `onValidate`.
- `frontend/src/components/features/workflows/WorkflowPreview.tsx` — the read-only view of the same template.
- `frontend/src/components/features/workflows/WorkflowImport.tsx` — the sibling import modal.
- `frontend/src/types/workflows.ts` — `WorkflowTemplate`, `WorkflowEditorProps`, the Zod schema.
