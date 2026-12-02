---
title: BackendStatusIndicator
type: atlas-component
path: frontend/src/components/ui/BackendStatusIndicator.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# BackendStatusIndicator

**Path**: `frontend/src/components/ui/BackendStatusIndicator.tsx`
**Last Updated**: 2026-12-02

## Purpose

The backend's state as one dot: 🟢 Backend Online, 🟡 Backend Degraded, 🔴 Backend Offline,
⏳ Checking…, ❓ Unknown — read from `useSystemHealth` (React Query polling `/api/v1/health` every
30s). The compact variant is the dot alone in a 6×6 circle; the full variant adds the label and, while
unhealthy or degraded, a **Retry** button that calls `refetch()` and posts an info toast.

Accessibility: both variants carry `role="status"`, `aria-live="polite"` and
`aria-label="Backend status: <label>"`, with the glyph `aria-hidden` — the house rule that the state
lives in the label. The tooltip is DaisyUI's inline `tooltip` + `data-tip` (the label in compact mode,
the sentence in full mode), not the `ui/Tooltip` wrapper.

## The two gates on notifying

Notifications are the delicate part, and both gates exist because of a real incident:

1. **Transition-only.** The effect fires only when `status` CHANGES — the counters live in refs
   (`consecutiveFailuresRef`, `lastNotificationTimeRef`, `wasUnhealthyRef`, `lastStatusRef`) precisely
   so a tick cannot re-trigger the effect. The earlier useState version re-ran itself on every
   unhealthy poll and produced an unbounded notification loop.
2. **A confirmed outage only.** The FIRST unhealthy transition does not toast — it arms a **40 s**
   timer (two health polls). The toast fires only if the status is still `unhealthy` when the timer
   elapses, so a single dropped poll never claims "Backend Unavailable". Any healthy transition
   clears the timer. Recurring reminders go out every 3rd consecutive failure, rate-limited to one
   per 10 s.

Both paths also pass through **`outageGate`** (`services/outageGate`): `markDown()` decides which
surface announces an outage going down and `markUp()` which announces the recovery, so several
mounted indicators — or other outage-aware surfaces — do not each raise the same toast.

Recovery: on the healthy transition after an unhealthy episode, a success toast
("Backend Connection Restored") is raised, again through the gate and the 10 s rate limit.

## Props Interface

```typescript
interface BackendStatusIndicatorProps {
  showLabel?: boolean                                     // default true — full variant only
  className?: string
  compact?: boolean                                       // default false — dot only
  tooltipPosition?: 'top' | 'bottom' | 'left' | 'right'   // default 'top'
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useSystemHealth` (`hooks/useSystemHealth`) | hook | `isHealthy` / `isDegraded` / `isUnhealthy` / `isLoading` / `error` / `refetch` from the `system-health` query |
| `useNotificationStore` (`stores/notificationStore`) | store | `addError` for the outage toast; `getState().addSuccess` / `addInfo` for recovery and retry |
| `outageGate` (`services/outageGate`) | service | Decides which surface announces a down/up transition |

## Related

- `frontend/src/pages/Dashboard.tsx` — renders the compact form in the page header
- `frontend/src/hooks/useSystemHealth.ts` — the poll behind every state
- `frontend/src/services/outageGate.ts` — the announce-once gate
