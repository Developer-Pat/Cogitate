---
title: WorkflowListEditor
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowListEditor.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# WorkflowListEditor

**Path**: `frontend/src/components/features/workflows/WorkflowListEditor.tsx`
**Last Updated**: 2026-12-01

## Purpose

Modal form for creating or editing a workflow list. Create mode (`list === null`) collects a name, a description and tag toggles. Edit mode adds the member-workflow section: a numbered list of the list's workflows with a remove button (native `confirm()` first) and an "Add Workflow" button that opens `WorkflowSelectionModal`. The component makes no API calls; persistence is delegated through `onSave`, `onAddWorkflows` and `onRemoveWorkflow`. It renders `null` when `isOpen` is false.

## Props Interface

```typescript
interface WorkflowListEditorProps {
  isOpen: boolean;
  list: WorkflowList | null;
  workflows: WorkflowInList[];
  availableTags: string[];
  onClose: () => void;
  onSave: (data: { name: string; description?: string; tags?: string[] }) => void;
  onAddWorkflows?: (workflowIds: string[]) => Promise<void>;
  onRemoveWorkflow?: (workflowId: string) => Promise<void>;
}
```

## Dependencies

| Dependency | Type | Purpose |
| --- | --- | --- |
| `useState` | Hook | `selectedTags` and `showAddModal` |
| `WorkflowList`, `WorkflowInList` | Types | The list being edited and its member rows |
| `WorkflowSelectionModal` | Component | Workflow picker in edit mode; receives the list's existing `template_id`s so they are excluded |

## Usage Example

```tsx
<WorkflowListEditor
  isOpen={editorOpen}
  list={editingList}
  workflows={listWorkflows}
  availableTags={['favorite', 'automation']}
  onClose={() => setEditorOpen(false)}
  onSave={(data) => saveList(data)}
  onAddWorkflows={async (ids) => addToSelectedList(ids)}
  onRemoveWorkflow={async (id) => removeFromSelectedList(id)}
/>
```

## State Used

| State | Type | Initial value | Purpose |
| --- | --- | --- | --- |
| `selectedTags` | `string[]` | `list?.tags ?? []` | Tags sent with the save payload |
| `showAddModal` | `boolean` | `false` | Opens the selection modal (edit mode only) |

`selectedTags` is seeded once, from the list present at mount; a parent that keeps the editor mounted while switching lists must remount it (or key it) so the tag selection follows the list.

## Save behaviour

- Name and description are uncontrolled inputs seeded with `defaultValue`; values are read from `FormData` at submit. Name is required; an empty description becomes `undefined`.
- Tags render as toggle badges from `availableTags`, with "No tags available" when the prop is empty.
- Submit calls `onSave({ name, description, tags })` and then `onClose()`. The button reads "Create List" or "Save Changes".
- Add: `onAddWorkflows` is awaited, then the modal closes. Remove: the native confirm must pass before `onRemoveWorkflow` is awaited.
- The shell is the shared `Modal` (see above); the add-workflows picker it opens is a second shell, so a real Escape closes one dialog at a time.

## Shell

The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-xl` — a list editor with an embedded picker. Escape, the backdrop click, focus containment and the `dialog` role come from the native `<dialog>`; the panel is the plain token-width box, never `modal-box`. Mounted is open: the parent renders it only while the surface should be up.

## Related Components

- `frontend/src/components/features/workflows/WorkflowSelectionModal.tsx` — the picker opened from edit mode.
- `frontend/src/components/features/workflows/WorkflowListPreview.tsx` — read-only sibling that also opens the picker.
- `frontend/src/components/features/workflows/WorkflowListCard.tsx` — card display of a list.
