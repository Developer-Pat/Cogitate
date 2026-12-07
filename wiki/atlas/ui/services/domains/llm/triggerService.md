---
title: Trigger Service
type: atlas-service
path: frontend/src/services/domains/llm/triggerService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# Trigger Service

**Path**: `frontend/src/services/domains/llm/triggerService.ts`
**Type**: service — `class TriggerService implements ITriggerService`, exported as the singleton `triggerService` (no default export)
**Last Updated**: 2026-12-07

## Purpose

The control surface for workflow triggers: list them (inactive included), activate / deactivate, read the
schedule list, and write a trigger's config. It is the data layer behind the
[[atlas/ui/components/features/workflows/TriggerManagement|TriggerManagement]] panel and the
[[atlas/ui/pages/WorkflowAutomation|Workflow Automation]] page.

## Exported API

| Method | Request | Purpose |
|---|---|---|
| `getTriggers()` | `GET /api/v1/triggers?include_inactive=true` | list ALL triggers — a control panel must show inactive ones so they can be re-activated |
| `activateTrigger(id)` | `POST /api/v1/triggers/{id}/activate` | activate |
| `deactivateTrigger(id)` | `POST /api/v1/triggers/{id}/deactivate` | deactivate |
| `getSchedules()` | `GET /api/v1/triggers/schedules/list` | schedule info incl. next run time |
| `updateTrigger(id, body)` | `PUT /api/v1/triggers/{id}` | write `config` / `name` / `is_active` |

`updateTrigger` is the scheduler modal's write path: `SchedulerModal` sends the trigger's whole `config`
(`cron`, `timezone`, `enabled`) for the trigger being edited. The body is `{ config?, name?, is_active? }`;
the method reads the response envelope and **rejects** with the server's message on a refused PUT, so a
caller cannot mistake a refusal for a save. The backend validates the schedule config (a cron must have
five parts) on both create and update.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `ApiResponse` | `@/types` | return envelope |
| `TriggerInfoResponse`, `ScheduleListResponse` | `@/types/workflows` | response types |

## Usage Example

```tsx
import { triggerService } from '@/services/domains/llm/triggerService'
const triggers = await triggerService.getTriggers()
```

## Data Flow / Notes

- `SchedulerModal` imports the service **dynamically** (`await import(...)`) at save time rather than at module
  load, so a grep for a static import will not find that consumer.
- Every method returns `ApiResponse<TriggerInfoResponse>` (or the schedule array) — the service does no
  normalization; the panel reads the component's own fields.

## Related

- [[atlas/ui/components/features/workflows/TriggerManagement|TriggerManagement]] — list / activate / deactivate
- `frontend/src/components/features/workflows/SchedulerModal.tsx` — `updateTrigger` (dynamic import)
- `frontend/src/hooks/useWorkflowAutomation.ts` — consumer through the automation page
- [[atlas/api/routers/triggers|Triggers API]] — the backend
- [[atlas/ui/services/domains/llm/workflowService|workflowService]] — the executions the triggers run

## Deprecation / Obsolete Notes

Active — three consumers, no deprecation markers.
