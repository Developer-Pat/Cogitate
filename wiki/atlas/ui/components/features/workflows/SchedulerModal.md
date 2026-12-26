---
title: SchedulerModal
type: atlas-component
path: frontend/src/components/features/workflows/SchedulerModal.tsx
confidence: high
updated: 2026-12-20
verified: 2026-12-20
tags: [type/component, domain/atlas-ui]
---

# SchedulerModal

**Path**: `frontend/src/components/features/workflows/SchedulerModal.tsx`
**Used by**: [[atlas/ui/components/features/workflows/TriggerManagement|TriggerManagement]] — the calendar button on a `schedule` row

## Purpose

The trigger's schedule editor: three preset cadences and a free-text five-part cron, with a plain-English readout of whatever the field holds. Saving writes the cron onto the trigger; the parent reloads its list and toasts.

## Controls

| Control | Verb |
|---|---|
| **Hourly (at :00)** · **Daily at 9 AM** · **Weekly (Mon 9 AM)** | Puts that expression in the field. A preset button shows selected only while the field matches it exactly, so editing a preset by hand deselects it. Nothing is saved by a preset. |
| **Cron expression** (text field) | The schedule itself. Valid when the trimmed value splits into five whitespace-separated parts — the only rule the modal applies; `*`/numeric field semantics are not checked here. |
| **Save Schedule** | Sends the cron and reports success upward. Disabled while the field is invalid or a save is in flight; reads `Saving…` during the write. |
| **Cancel** | Closes without writing. Disabled mid-save, and the shell is likewise not dismissible then. |

Two lines sit under the field: the readout when the value is valid, and `Cron must have 5 parts (minute hour day month weekday).` when it is invalid and non-empty.

## The readout

`cronToHuman` recognises, in this order: `* * * * *` → "Every minute"; minute `0`, a numeric hour and `*` for day/month/weekday → "Every day at 9:00" (`midnight` and `noon` for 0 and 12); numeric minute, day and hour with `*` for month and weekday → "Every day at 9:00 past 30 minutes"; a numeric weekday in the same shape → "Every Monday at 9:00 past 0". Anything else falls back to the expression itself with the field legend (`0 * * * * — minute hour day month weekday`), which is what the hourly preset reads as.

## Save path

`save()` imports `triggerService` dynamically, then `updateTrigger(id, { config: { cron } })` → `PUT /api/v1/triggers/{id}`. On success it calls `onSaved(cron.trim())` and leaves the closing to the parent (`TriggerManagement` reloads its rows, fires `onRefresh` and raises the toast `Schedule saved` with `<name> → <cron>`).

**The body carries only the cron; the store merges it.** `TriggerService.update_trigger` merges the
received dict onto the trigger's stored `config`, so a save changes the cron and leaves `timezone`,
`enabled` and any other key as they were. The one thing a `PUT` cannot do is erase a key by omitting it.

**The save takes effect immediately.** The `PUT` re-arms the scheduler for the edited trigger with
its stored config, so the new cron is the armed one without a restart or a deactivate/activate.

**A refused save is reported.** `triggerService.updateTrigger` refuses on the response envelope, and the modal's catch toasts the server's message (`addError('Schedule', …)`) while Save re-enables — the failure used to land in a state nothing rendered, so a refused save and a saved one looked the same.

## Props Interface

```typescript
export interface SchedulerModalProps {
  trigger: { id: string; name: string; cron?: string; timezone?: string };
  onClose: () => void;
  onSaved: (cron: string) => void;
}
```

`timezone` is declared and passed as `undefined` by the one consumer; the modal never reads it.

## Shell

The house shell ([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-md`, labelled `Schedule — {name}`, `dismissible={!saving}`. Mounted is open: `TriggerManagement` renders it only while a row is being scheduled.

## State

`cron` (seeded from `trigger.cron`, else `0 * * * *`), `saving`, and the write-only `setError` slot described above. No store, no query cache.

## Related

- [[atlas/ui/components/features/workflows/TriggerManagement|TriggerManagement]] — the only consumer.
- [[atlas/api/routers/triggers|Triggers API]] — `PUT /api/v1/triggers/{id}`.
- [[atlas/ui/services/domains/llm/triggerService|triggerService]] — `updateTrigger`.
