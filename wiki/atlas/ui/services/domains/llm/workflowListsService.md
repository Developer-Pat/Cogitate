---
title: workflowListsService
type: atlas-service
path: frontend/src/services/domains/llm/workflowListsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# workflowListsService

**Path**: `frontend/src/services/domains/llm/workflowListsService.ts`
**Type**: service — `class WorkflowListsService implements IWorkflowListsService`, exported as the singleton `workflowListsService` (no default export)
**Last Updated**: 2026-12-06

## Purpose

Workflow lists — named collections of workflows with tag filtering — and the membership of workflows inside
them. Every call goes to `/api/v1/workflow-lists`.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getLists(params?)` | `GET /api/v1/workflow-lists?user_key=&tags=` | `WorkflowList[]` |
| `getListById(id)` | `GET /api/v1/workflow-lists/{id}` | `WorkflowList` |
| `createList(data)` | `POST /api/v1/workflow-lists` | `WorkflowList` |
| `updateList(id, data)` | `PUT /api/v1/workflow-lists/{id}` | `WorkflowList` |
| `deleteList(id)` | `DELETE /api/v1/workflow-lists/{id}` | `{ message }` |
| `getWorkflowsInList(id)` | `GET /api/v1/workflow-lists/{id}/workflows` | `WorkflowInList[]` |
| `addWorkflowToList(listId, workflowId)` | `POST /api/v1/workflow-lists/{listId}/workflows/{workflowId}` | `WorkflowList` |
| `removeWorkflowFromList(listId, workflowId)` | `DELETE /api/v1/workflow-lists/{listId}/workflows/{workflowId}` | `WorkflowList` |

## Data Flow / Notes — the response unwrapping

The backend wraps its payloads, and this service unwraps them so callers get the array or object directly:

- `getLists()` reads `workflow_lists` out of the response; a body without that key returns `[]`.
- `getListById()`, `createList()`, `updateList()`, `addWorkflowToList()` and `removeWorkflowFromList()` read
  `workflow_list`; a body without that key is returned as-is, cast to the entity type.
- `getWorkflowsInList()` reads `workflows`; a body without that key returns `[]`.

So an empty list is indistinguishable from a malformed response at the call site — the service never throws for a
missing wrapper.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `ApiResponse` | `@/types/index` | return envelope |
| `WorkflowList`, `WorkflowListCreate`, `WorkflowListUpdate`, `WorkflowInList`, and the response wrappers | `@/types/workflows` | types |

## Usage Example

```tsx
await workflowListsService.createList({ name, tags })
```

## Related

- `frontend/src/hooks/useWorkflowLists.ts` — the main consumer (seven of the eight methods)
- `frontend/src/pages/WorkflowExecution.tsx` — consumer: `getWorkflowsInList` for the selected list
- [[atlas/ui/services/domains/llm/workflowService|workflowService]] — the templates a list holds

## Deprecation / Obsolete Notes

Active — two consumers, no deprecation markers.
