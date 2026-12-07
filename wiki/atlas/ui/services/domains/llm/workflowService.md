---
title: Workflow Service
type: atlas-service
path: frontend/src/services/domains/llm/workflowService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# Workflow Service

**Path**: `frontend/src/services/domains/llm/workflowService.ts`
**Type**: service

## Purpose

Service abstraction layer for workflow management with proper domain boundaries. Wraps the `/api/v1/workflows` (and `/api/v1/multi-agent/*`) backend endpoints behind a typed `IWorkflowService` interface, exposing template CRUD, template discovery & filtering (categories, tags, search), execution management (execute, status, list, cancel, retry), run retention, the delivered-products / toast reads, monitor checkpoints, import/export, and validation. It also normalizes backend response shapes into the frontend `WorkflowTemplate` / `WorkflowExecution` formats (multi-agent template mapping, status `'started'` → `'running'` and `'error'` → `'failed'`, category/tag object → string normalization).

## Exported API

Multi-export file — exports three symbols:

- `interface IWorkflowService` — the service contract (all method signatures below)
- `export const workflowService: IWorkflowService` — singleton instance (`new WorkflowService()`)
- `export default workflowService` — same singleton, exported for dependency injection

Exact method signatures (from `IWorkflowService`, implemented by `class WorkflowService implements IWorkflowService`):

```ts
// Template Management
getTemplates(): Promise<ApiResponse<WorkflowTemplate[]>>
getTemplateById(id: string): Promise<ApiResponse<WorkflowTemplate>>
createTemplate(template: Omit<WorkflowTemplate, 'id' | 'createdAt' | 'updatedAt'>): Promise<ApiResponse<WorkflowTemplate>>
updateTemplate(id: string, template: Partial<WorkflowTemplate>): Promise<ApiResponse<WorkflowTemplate>>
deleteTemplate(id: string): Promise<ApiResponse<{ message: string }>>

// Template Discovery & Filtering
getTemplateCategories(): Promise<ApiResponse<WorkflowCategoriesResponse>>
searchTemplates(query: string, filters?: Record<string, unknown>): Promise<ApiResponse<WorkflowTemplatesResponse>>

// Execution Management
executeTemplate(id: string, inputs: Record<string, unknown>, workflowType?: 'simple' | 'multi_agent'): Promise<ApiResponse<WorkflowExecution>>
getExecution(executionId: string): Promise<ApiResponse<WorkflowExecution>>
getExecutions(templateId?: string, triggerId?: string): Promise<ApiResponse<WorkflowExecutionsResponse>>
cancelExecution(executionId: string): Promise<ApiResponse<{ message: string }>>
retryExecution(executionId: string): Promise<ApiResponse<WorkflowExecution>>

// Run retention — the windows are config, so this surface reads and writes them
getRetention(): Promise<ApiResponse<RetentionState>>
updateRetention(policy: Partial<RetentionPolicy>): Promise<ApiResponse<{ policy: RetentionPolicy }>>
pruneRetention(dryRun = true): Promise<ApiResponse<RetentionReport>>

// Run products, toasts and monitor checkpoints
getWorkflowToasts(since?: string): Promise<ApiResponse<{ toasts: unknown[]; total: number }>>
getWorkflowProducts(limit?: number): Promise<ApiResponse<WorkflowProductsResponse>>
clearWorkflowProducts(): Promise<ApiResponse<{ cleared: number }>>
deleteWorkflowProduct(productId: string): Promise<ApiResponse<{ deleted: string }>>
resetMonitorCheckpoint(templateId: string): Promise<ApiResponse<{ reset: string; cleared_feeds: string[]; cleared_count: number }>>

// Import/Export
importTemplate(data: WorkflowImportData): Promise<ApiResponse<WorkflowImportResponse>>
exportTemplate(id: string, format: 'json' | 'yaml', includeExecutions?: boolean): Promise<ApiResponse<WorkflowExportResponse>>

// Validation
validateTemplate(template: WorkflowTemplate): Promise<ApiResponse<{ isValid: boolean; errors: string[]; warnings: string[] }>>
validateExecution(templateId: string, inputs: Record<string, unknown>): Promise<ApiResponse<{ isValid: boolean; errors: string[]; warnings: string[] }>>
```

## Endpoints

`basePath = '/api/v1/workflows'`; multi-agent endpoints live under `/api/v1/multi-agent`.

| Method | Endpoint | Used by |
|---|---|---|
| GET | `/api/v1/workflows/templates` | `getTemplates()` (simple templates) |
| GET | `/api/v1/multi-agent/templates` | `getTemplates()` (merged, deduped by id) |
| GET | `/api/v1/workflows/templates/{id}` | `getTemplateById()` (tried first) |
| GET | `/api/v1/multi-agent/templates/{id}` | `getTemplateById()` (fallback) |
| POST | `/api/v1/workflows/templates` | `createTemplate()` |
| PUT | `/api/v1/workflows/templates/{id}` | `updateTemplate()` |
| DELETE | `/api/v1/workflows/templates/{id}` | `deleteTemplate()` |
| GET | `/api/v1/workflows/templates/categories` | `getTemplateCategories()` |
| GET | `/api/v1/workflows/templates/search?q=...&<filter>=...` | `searchTemplates()` (query + filters as query params) |
| POST | `/api/v1/workflows/execute` (simple) / `/api/v1/multi-agent/execute` (multi_agent) | `executeTemplate()` — 120000 ms timeout |
| GET | `/api/v1/workflows/{executionId}/status` | `getExecution()` |
| GET | `/api/v1/workflows/executions` (`template_id` / `trigger_id` / `limit`) | `getExecutions(templateId?, triggerId?)` — reads `workflow_execution_history`; `trigger_id` filters scheduled runs (Automation page per-trigger history) |
| GET | `/api/v1/workflows/products?limit=` | `getWorkflowProducts()` — the display index of delivered products |
| DELETE | `/api/v1/workflows/products` | `clearWorkflowProducts()` — every product file + the index |
| DELETE | `/api/v1/workflows/products/{productId}` | `deleteWorkflowProduct()` — one product, by its `created_at` id |
| GET | `/api/v1/workflows/toasts[?since=]` | `getWorkflowToasts()` — the unread toast queue since a cursor |
| POST | `/api/v1/workflows/monitors/reset` `{ template_id }` | `resetMonitorCheckpoint()` — the next run treats every item as new |
| GET / PUT | `/api/v1/workflows/retention` | `getRetention()` / `updateRetention()` |
| POST | `/api/v1/workflows/retention/prune?dry_run=&confirm=true` | `pruneRetention()` — see Retention below |
| POST | `/api/v1/workflows/executions/{executionId}/cancel` | `cancelExecution()` |
| POST | `/api/v1/workflows/executions/{executionId}/retry` | `retryExecution()` |
| POST | `/api/v1/workflows/templates/import` | `importTemplate()` |
| GET | `/api/v1/workflows/templates/{id}/export?format=...&includeExecutions=true` | `exportTemplate()` |
| POST | `/api/v1/workflows/templates/validate` | `validateTemplate()` |
| POST | `/api/v1/workflows/templates/{templateId}/validate-execution` | `validateExecution()` |

## Template rows

Both list endpoints serve the database row itself: camelCase for `createdAt`, `updatedAt`,
`executionCount`, `successRate` and `averageExecutionTime`; snake_case for `is_public`,
`is_customizable` and `workflow_type`. `mapTemplateRow` is the single door a row comes through —
`getTemplates()` for both endpoints and `getTemplateById()`'s multi-agent fallback — and it reads
either spelling, so `isCustomizable`, `isPublic` and `workflowType` survive the fetch. A raw push
leaves those three undefined, and every consumer reads the defaults instead: the list's Edit button
would be disabled on every template, the Type column would say "simple" for every row, and the runner
would post multi-agent work to the simple execute endpoint. A flag the row does not carry keeps the
database's own default (`is_customizable` is `server_default 1`, so true; `is_public` false).

`getTemplates()` merges the two lists and dedupes by id, keeping the first — the simple endpoint's row
for any id both endpoints serve, so a multi-agent template is represented by its own database row.
The multi-agent mapping only adds what that endpoint's row lacks: category `Multi-Agent` and
complexity `complex`. Rows are mapped before the dedupe, so the identity of the winner never changes
what the row says.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | HTTP client (the ONE client) used for all GET/POST/PUT/DELETE calls; base URL from `VITE_API_URL` or `http://localhost:8000`; supports timeout, retries, auth token |
| `../../../types/index` (`ApiResponse`) | type | Generic `ApiResponse<T>` envelope (`data`, `status`, `timestamp`, `error`) returned by every method |
| `../../../types/workflows` | types | `WorkflowTemplate`, `WorkflowExecution`, `WorkflowTemplatesResponse`, `WorkflowExecutionsResponse`, `WorkflowCategoriesResponse`, `WorkflowImportResponse`, `WorkflowExportResponse`, `WorkflowImportData` |

## Usage Example

```ts
import { workflowService } from '../services/domains/llm/workflowService';

// Load templates + categories/tags in parallel
const [templates, categories] = await Promise.all([
  workflowService.getTemplates(),
  workflowService.getTemplateCategories()
]);

// Execute a template as multi-agent (routes to /api/v1/multi-agent/execute)
const exec = await workflowService.executeTemplate(
  templateId,
  { initial_message: 'Hello' },
  'multi_agent'
);
```

## Data Flow / Notes

- **`getTemplates()`** fetches simple (`/api/v1/workflows/templates`) and multi-agent (`/api/v1/multi-agent/templates`) templates in parallel, maps multi-agent records into the frontend `WorkflowTemplate` shape (category `'Multi-Agent'`, version `'1.0.0'`, author `'System'`, empty steps/inputs/outputs, synthetic timestamps), then deduplicates by `id` — multi-agent templates appear in both endpoints.
- **`getTemplateById()`** tries the simple endpoint first; if no data, falls back to the multi-agent endpoint with the same shape mapping.
- **`getTemplateCategories()` normalization**: the backend returns `{ categories: [{id, name, description, template_count}], tags: [{name, count}] }` objects, but `WorkflowCategoriesResponse` expects `string[]`. The service maps objects to name strings (`c.name ?? c.id ?? ''` / `t.name ?? ''`) and filters empties, so the raw objects never reach a React child or a list key. A legacy array-shaped response yields empty arrays.
- **`executeTemplate()`** posts `{ template_id, initial_message, inputs }` with a 120 s timeout, then transforms the backend response: status `'started'` → `'running'`, id taken from `workflow_id`, execution time computed from `started_at`/`completed_at` (seconds), plus a synthetic single-element `stepExecutions` array and initial `logs` entry. `degraded` is carried straight off the run's own record.
- **`getExecution()`** hits `/{executionId}/status` and normalizes status the same way — `'started'` → `'running'` and **`'error'` → `'failed'`**, which is the word every `=== 'failed'` branch in the UI keys on (the runner's completion effect, `ResultViewer`, the list badge). It extracts the error from `error` / `execution_result.error_details.message` / `execution_result.error`, carries `failure_statement` through as `failureStatement` (the panel's single wording; the raw exception stays in `error`), maps `execution_result` into `stepExecutions`/`logs`, and uses the dedicated `outputs` field (not `execution_result`) for outputs.
- **`degraded` is a SECOND AXIS, not a status.** `status` is the execution outcome; `degraded` says whether the run was worse for it. It is never derived from the status word.
- **Products and toasts** are two different reads of the distribution layer: `getWorkflowProducts()` lists what was delivered (digests, alerts, reports — the display index, `limit` default 50), while `getWorkflowToasts()` reads the unread toast queue since a cursor. `clearWorkflowProducts()` drops every product file plus the index; `deleteWorkflowProduct()` removes one, keyed by its `created_at` id.
- **`resetMonitorCheckpoint(templateId)`** clears a monitor's dedup checkpoint so the next run treats every item as new — a full run on demand.
- The service is instantiated once (`new WorkflowService()`) and exported both as a named const (`workflowService`) and as default (dependency injection). It is also re-exported from `frontend/src/services/index.ts`.

## Related

- `frontend/src/hooks/useWorkflowTemplates.ts` — consumer: `getTemplates`, `getTemplateCategories`, `createTemplate`, `updateTemplate`, `deleteTemplate` with filter/selection state, react-hook-form, and zod validation (`workflowTemplateFormSchema`)
- `frontend/src/hooks/useWorkflowExecution.ts` — execution lifecycle
- `frontend/src/hooks/useWorkflowValidation.ts` — `validateTemplate` / `validateExecution`
- `frontend/src/hooks/useWorkflowRetention.ts` — `getRetention`, `updateRetention`, `pruneRetention`
- `frontend/src/hooks/useWorkflowToasts.ts` — `getWorkflowToasts`
- `frontend/src/hooks/useWorkflowAutomation.ts` — the automation page's execution + product reads
- `frontend/src/components/features/workflows/WorkflowSelectionModal.tsx` — imports `workflowService`
- `frontend/src/pages/WorkflowProducts.tsx` — the products page: list, delete one, clear
- `frontend/src/pages/ProductViewer.tsx` — a single product's viewer
- `frontend/src/pages/WorkflowTemplates.tsx` — template management page, driven by `useWorkflowTemplates`
- `frontend/src/pages/WorkflowExecution.tsx` — execution page, also uses `useWorkflowTemplates`
- `frontend/src/services/index.ts` — services barrel; imports and re-exports `workflowService` and type `IWorkflowService`

## Deprecation / Obsolete Notes

- **Not deprecated.** No `@deprecated`, "deprecated", "legacy", or "unused" markers in the source. The only
  "Legacy" occurrence is a code comment about an old array-shaped categories response inside
  `getTemplateCategories()` — it describes a response format the service still tolerates, not a deprecation.
- **Actively consumed**: the six hooks above, `WorkflowSelectionModal`, two pages directly (`WorkflowProducts`,
  `ProductViewer`) and two through hooks (`WorkflowTemplates`, `WorkflowExecution`), plus the services barrel.

## Retention (the run windows)

`getRetention()` / `updateRetention(partial)` / `pruneRetention(dryRun = true)` wrap
`GET` / `PUT /api/v1/workflows/retention` and `POST /api/v1/workflows/retention/prune`. The policy
lives in the app settings, so these read and write CONFIG rather than restating it: a **preview**
returns the same counts and bytes an apply would and changes nothing, and an apply sends
`confirm=true` — the endpoint refuses to act without it. Consumed by
[[atlas/ui/hooks/useWorkflowRetention|useWorkflowRetention]] via
[[atlas/ui/components/features/workflows/RetentionCard|RetentionCard]].
