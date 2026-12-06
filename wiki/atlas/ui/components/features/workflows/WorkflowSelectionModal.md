---
title: Workflow Selection Modal
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowSelectionModal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# Workflow Selection Modal

**Path**: `frontend/src/components/features/workflows/WorkflowSelectionModal.tsx`
**Last Updated**: 2026-12-06

## Purpose

Picker for adding templates to a workflow list. It loads every template on mount, excludes the ones already in the list, and offers search, a category filter, checkbox multi-select, Select All over the visible rows and Deselect All. Save reports the selected ids through `onWorkflowsAdded`; the modal does not persist anything itself and does not close itself — the parent closes it after its own call resolves. `listId` is accepted but unused (`_listId`).

## Props Interface

```typescript
interface WorkflowSelectionModalProps {
  listId: string
  listName: string
  existingWorkflowIds: string[]
  onClose: () => void
  onWorkflowsAdded: (workflowIds: string[]) => void
}
```

## Data source

`workflowService.getTemplates()` loads the simple and multi-agent template endpoints in parallel (`GET /api/v1/workflows/templates` and `GET /api/v1/multi-agent/templates`) and concatenates the two lists — no dedupe by id. Multi-agent rows are synthesized rather than returned whole: `category` is `'Multi-Agent'`, `version` `'1.0.0'`, `author` `'System'`, `steps` empty. A load failure shows an error toast and leaves the picker empty.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `workflowService` | Service | `getTemplates()` on mount |
| `useNotificationStore` | Store | Success / warning / error toasts |
| `WorkflowTemplate` | Type | Row shape |
| `useState` / `useEffect` / `useMemo` | Hooks | Local state, mount load, filtered derivation |
| `lucide-react` `ClipboardList` | Icon | Empty-state glyph |

## Behaviour

- **Exclusion** — templates whose id is in `existingWorkflowIds` never render; the header line reads "Showing N workflow(s) (M already in list)".
- **Search** — case-insensitive substring over name, description and tags.
- **Category** — exact match; the dropdown appears only when categories were found.
- **Select All** — selects the currently visible rows; **Deselect All** clears the selection.
- **Empty states** — "All workflows are already in this list" when the exclusion count equals the loaded count, otherwise "No workflows match your search criteria", with Clear Filters when a filter is set.
- **Save** — with nothing selected, a warning toast ("Please select at least one workflow") and no callback; the footer's Add button reads "Add Workflows" until a row is checked, then "Add N Workflow(s)". Otherwise a success toast and `onWorkflowsAdded(ids)`. The surrounding try/catch cannot catch the parent's async work — the callback is invoked, not awaited.

## State Used

`workflows`, `isLoading`, `searchQuery`, `categoryFilter`, `selectedWorkflowIds`, `categories` — all local. The filtered list is a memo over the workflow set, the query, the category and the exclusions.

## Layout

Rows show name, description, version, category badge and up to three tags with a `+N` overflow; selected rows take the primary tint and the checkbox mirrors the selection. The header carries "Add Workflows to List" and the list name; the footer carries Cancel and the Add button — "Add Workflows" at zero selection, "Add N Workflow(s)" once rows are checked. The search box and the category select are named through `<label htmlFor>` against `useId` ids — the visible labels are the names. While loading, the modal body is a centred `loading-lg` spinner.

## Shell

The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-md` — a template picker. Escape, the backdrop click, focus containment and the `dialog` role come from the native `<dialog>`; the panel is the plain token-width box, never `modal-box`. Mounted is open: the parent renders it only while the surface should be up.

## Related Components

- `frontend/src/components/features/workflows/WorkflowListEditor.tsx` — composes it in edit mode.
- `frontend/src/components/features/workflows/WorkflowListPreview.tsx` — composes it from the preview's Add Workflow.
- `frontend/src/services/domains/llm/workflowService.ts` — `getTemplates()`.
- `frontend/src/stores/notificationStore.ts` — toasts.
