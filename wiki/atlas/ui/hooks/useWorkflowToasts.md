---
title: useWorkflowToasts
type: atlas-hook
path: frontend/src/hooks/useWorkflowToasts.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---

# useWorkflowToasts

**Path**: `frontend/src/hooks/useWorkflowToasts.ts`
**Mounted in**: `frontend/src/App.tsx` (the app shell — toasts appear on every page)

## Purpose

Drains the ToastDistributor queue. Polls `GET /api/v1/workflows/toasts?since=<cursor>` and shows
each new workflow product as an app-wide toast (notificationStore `addInfo`) — the toast channel of
the workflow product distribution layer.

## Exported API

```typescript
export function useWorkflowToasts(enabled = true, intervalMs = 15000): void
```

## Behaviour

- **Polls on mount and then every `intervalMs`** (15s default); the interval is cleared on unmount.
- **Cursor dedup**: the newest `created_at` seen is stored in `localStorage` (`workflow_toast_cursor`),
  so a product toasts once — a refresh does not repeat it.
- **The cursor advances even when toasts are off.** `workflowToastPreference.toastsEnabled` gates the
  TOAST only, never the read: turning toasts back on does not replay the backlog.
- **Backlog batch, single arrivals individually.** The first poll (no cursor yet) returns the whole
  unread history; more than three entries become ONE summary toast ("N new reports since your last
  visit" → `/products`). Three or fewer keep their per-item toast.
- **A toast carries the product's link** — `/products/<file basename>` — when the entry names a path.
- Toasts play oldest-first (the queue arrives newest-first and is reversed).
- **Silent failures**: a failed poll is a `console.warn`, never a toast — polling must not spam errors.

## Related

- [[dev-notes/workflows/product-distribution|Workflow Product Distribution]] — the toast channel
- [[atlas/api/routers/workflows|Workflows API]] — the toasts endpoint
- [[atlas/ui/pages/WorkflowProducts|Workflow Products]] — the display channel sibling
- `stores/workflowToastPreference.ts` — the on/off preference
