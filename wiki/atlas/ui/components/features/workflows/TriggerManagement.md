---
title: TriggerManagement
type: atlas-component
path: frontend/src/components/features/workflows/TriggerManagement.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/component, domain/atlas-ui]
---

# TriggerManagement

**Path**: `frontend/src/components/features/workflows/TriggerManagement.tsx`
**Used by**: [[atlas/ui/pages/WorkflowAutomation|Workflow Automation]] page

## Purpose

The workflow-trigger control panel. It lists every trigger, active or not, so an inactive one can be switched back on, and gives each row its schedule and next run. Columns: Name, Workflow, Type (Scheduled / Webhook / Database), Schedule (cron), Next Run, Status (Active / Inactive) and Action.

## Behaviour

- **Load** — `triggerService.getTriggers()` (which asks for `include_inactive=true`) and `getSchedules()` run in parallel; each schedule is merged onto its trigger by `trigger_id`, and the cron falls back to the trigger's `config.cron`. Rows sort active-first. A load failure shows an error toast.
- **Refresh** — the header button reloads. A `refreshKey` prop change reloads too (the page uses it when another panel writes a schedule), and the panel calls its optional `onRefresh`.
- **Toggle** — the round button deactivates an active trigger (`POST /api/v1/triggers/{id}/deactivate`) or activates an inactive one (`/activate`), with a per-row spinner and a success toast; then the list reloads and `onRefresh` fires.
- **Schedule** — a calendar button on `schedule` rows opens `SchedulerModal` for that trigger. A saved cron shows a success toast, reloads and fires `onRefresh`.

## Props Interface

```typescript
interface TriggerManagementProps {
  refreshKey?: number;
  onRefresh?: () => void;
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `triggerService` | Service | `getTriggers`, `getSchedules`, `activateTrigger`, `deactivateTrigger` |
| `useNotificationStore` | Store | Success and error toasts |
| `SchedulerModal` | Component (sibling) | Edits a schedule trigger's cron |
| `TriggerInfoResponse`, `ScheduleListResponse` | Types | API shapes |

## Related

- [[atlas/ui/pages/WorkflowAutomation|Workflow Automation]] — host page.
- [[atlas/api/routers/triggers|Triggers API]].
- [[atlas/ui/services/domains/llm/triggerService|triggerService]].
