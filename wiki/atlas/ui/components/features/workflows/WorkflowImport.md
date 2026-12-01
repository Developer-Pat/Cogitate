---
title: WorkflowImport
type: atlas-component
path: frontend/src/components/features/workflows/WorkflowImport.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---

# WorkflowImport

**Path**: `frontend/src/components/features/workflows/WorkflowImport.tsx`
**Last Updated**: 2026-12-01

## Purpose

Modal for importing a template file. The dashed dropzone opens the hidden file input; the chosen file is read and parsed, a preview shows name, description, category, step count and author, and two option checkboxes decide the payload. Submit builds `WorkflowImportData` and awaits the `onImport` prop — the component makes no API call. Import is file upload only; there is no paste box.

## Props Interface

```typescript
export interface WorkflowImportProps {
  onImport: (data: WorkflowImportData) => Promise<void>;
  onCancel: () => void;
  className?: string;
}
```

## Import behaviour

- **Accepted names** — `.json`, `.yaml`, `.yml` pass the extension check; anything else shows "Please select a JSON or YAML file".
- **JSON** — parsed with `JSON.parse` after `FileReader.readAsText`. A parse failure shows "Failed to parse file. Please check the file format."
- **YAML** — rejected with "YAML import is not yet supported. Please use JSON format." No YAML parser is wired, so the dropzone's "Supported formats: JSON, YAML" line promises more than the code delivers.
- **Structure check** — a `name` and an array `steps` are required; otherwise "Invalid workflow template format. Missing required fields."
- **Submit** — imports `overwriteExisting` and `includeExecutions` from the form (both default false) beside the parsed template. Errors thrown by `onImport` land in the error line; the button reads "Importing..." while pending and is disabled until a file parses.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useRef`) | Hooks | Import state and the hidden input ref |
| `react-hook-form` + `zodResolver` | Library | The two option checkboxes |
| `workflowImportFormSchema` | Zod schema | `file: any`, `overwriteExisting`, `includeExecutions` (both boolean, default false) |
| `WorkflowImportProps`, `WorkflowImportFormData`, `WorkflowImportData`, `WorkflowTemplate` | Types | Props, form, payload, template |

The backend call is `workflowService.importTemplate()` (`POST /api/v1/workflows/templates/import`), invoked by the `onImport` owner.

## Usage Example

```tsx
<WorkflowImport
  onCancel={() => setShowImport(false)}
  onImport={async (data) => {
    await importTemplate(data)
    setShowImport(false)
  }}
/>
```

## State Used

| State | Type | Purpose |
|---|---|---|
| `isImporting` | `boolean` | Disables submit, shows "Importing..." |
| `importError` | `string \| null` | Extension, parse, structure or import failure |
| `importedTemplate` | `ParsedTemplate \| null` | The preview data; also gates submit |
| `fileInputRef` | ref | Programmatic click from the dropzone |

## Related Components

- `frontend/src/pages/WorkflowTemplates.tsx` — parent; owns `onImport` / `onCancel`.
- `frontend/src/components/features/workflows/WorkflowEditor.tsx` — sibling template editor.
- `frontend/src/components/features/workflows/WorkflowPreview.tsx` — sibling preview modal.
- `frontend/src/services/domains/llm/workflowService.ts` — `importTemplate()`.
