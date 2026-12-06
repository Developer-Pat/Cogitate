---
title: RetentionCard
type: atlas-component
path: frontend/src/components/features/workflows/RetentionCard.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# RetentionCard

**Path**: `frontend/src/components/features/workflows/RetentionCard.tsx`
**Used by**: [[atlas/ui/pages/Settings|Settings]] page (the **Data** tab)

## Purpose

The surface for the workflow-run retention windows. A run leaves its row, its debug snapshots and its checkpoint journal; every window that decides what is kept is config, read from and written to the app settings through the backend. The card shows what the store holds beside the windows that decide it: runs kept, debug-snapshot megabytes, and the oldest and newest run dates.

Each window field shows the shipped default beside it when the current value differs.

## Controls

| Control | Verb |
|---|---|
| Four number fields — Debug snapshots (days), Runs (days), Abandoned after (hours), Prune at (hour, UTC) — plus **Save the windows** | Writes the policy; Save is disabled until the draft differs from the server's policy. Values are validated server-side — a nonsense window is refused, not stored. |
| **Prune automatically** toggle | Saves immediately; it is a switch, not a form field. |
| **Preview** | Dry run: counts what a prune would remove, changes nothing. |
| **Prune now** | Runs a fresh preview, then opens the confirm dialog. |

The preview's report renders below the actions: rows, checkpoint journals, snapshot blobs and freed megabytes for a dry run, or what was removed after an apply, plus any errors from the run.

## The destructive verb

A native `<dialog className="modal">` with the plain panel (not DaisyUI's `modal-box`), a confirm with buttons and no typed phrase, and a dialog that names what dies and what cannot come back. A refusal keeps the dialog open with the server's own sentence. The panel takes the caret one frame after `showModal()`; clicking the backdrop or Cancel closes it. Escape closes it too, and the card listens for the dialog's `close` event to drop its own state — so Prune now reopens a fresh confirmation rather than finding a dialog already shut. The apply request always carries `confirm=true`, and the endpoint refuses an apply without it.

## Data flow

`useWorkflowRetention` → `workflowService.getRetention / updateRetention / pruneRetention` → `GET/PUT /api/v1/workflows/retention`, `POST /api/v1/workflows/retention/prune?dry_run=…&confirm=true` (the confirm flag only on an apply).

## Props Interface

```typescript
interface RetentionCardProps {
  /** A `--dialog-width-*` value; defaults to `var(--dialog-width-md)`. */
  dialogWidth?: string
}
```

## Related

- [[atlas/ui/hooks/useWorkflowRetention|useWorkflowRetention]]
- [[atlas/api/routers/workflows|Workflows API]] — the retention endpoints
- [[dev-notes/workflows/workflow-architecture|Workflow architecture]] — the policy's meaning
