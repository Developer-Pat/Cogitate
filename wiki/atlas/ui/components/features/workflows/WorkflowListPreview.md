---
title: WorkflowListPreview
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowListPreview.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---
# WorkflowListPreview

**Path**: `frontend/src/components/features/workflows/WorkflowListPreview.tsx`
**Last Updated**: 2026-12-01

## Purpose

Read-only modal for a workflow list. The header shows the name and description; a List Information grid gives the workflow count, a Default or Custom badge and the created and updated dates; tags render as badges; then the member workflows, numbered, each with its version, description, tags and a remove button (native `confirm()` first). An empty list offers "Add Your First Workflow". The footer repeats the count and opens the editor through "Edit List".

"Add Workflow" opens `WorkflowSelectionModal`; adding and removing are optional async callbacks owned by the parent — the component itself performs no API calls. It renders `null` when `isOpen` is false. The backdrop closes the modal.

## Props Interface

```typescript
interface WorkflowListPreviewProps {
  isOpen: boolean
  list: WorkflowList
  workflows: WorkflowInList[]
  onClose: () => void
  onEdit: (list: WorkflowList) => void
  onAddWorkflows?: (workflowIds: string[]) => Promise<void>
  onRemoveWorkflow?: (workflowId: string) => Promise<void>
  className?: string
}
```

`className` is declared but not consumed — the modal shell is fixed.

## Dependencies

| Dependency | Type | Purpose |
|------------|------|---------|
| `WorkflowList`, `WorkflowInList` | Types | Data shapes |
| `WorkflowSelectionModal` | Component | Add-workflows picker |
| `useState` | Hook | `showAddModal` |

## Usage Example

```tsx
<WorkflowListPreview
  isOpen={previewOpen}
  list={selected}
  workflows={members}
  onClose={close}
  onEdit={openEditor}
  onAddWorkflows={addIds}
  onRemoveWorkflow={removeOne}
/>
```

## State Used

- `showAddModal` (local, default false).
- Visibility comes from `isOpen`; the member list and callbacks come from props.

## Shell

The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-xl` — a list read-out. Escape, the backdrop click, focus containment and the `dialog` role come from the native `<dialog>`; the panel is the plain token-width box, never `modal-box`. Mounted is open: the parent renders it only while the surface should be up.

## Related Components

- `frontend/src/components/features/workflows/WorkflowSelectionModal.tsx` — the picker it opens.
- `frontend/src/components/features/workflows/WorkflowListEditor.tsx` — the editor reached through "Edit List".
- `frontend/src/components/features/workflows/WorkflowListCard.tsx` — the card that can open this preview.
