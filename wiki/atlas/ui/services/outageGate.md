---
title: outageGate
type: atlas-service
path: frontend/src/services/outageGate.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# outageGate

**Path**: `frontend/src/services/outageGate.ts`
**Type**: service — a leaf module holding one piece of module-level state; imports nothing

## Purpose

A shared episode latch, so one backend outage produces one announcement. Several independent detectors notice
the same outage — the apiClient's third-failure gate, `BackendStatusIndicator`'s health-poll transitions, and the
`useSystemHealth` hook. Without a latch, one outage lands three or four near-identical entries in the message
center (measured: 3 × "Backend Unavailable" plus 1 × "Health Check Failed").

The message center is the record and every firing lands there; the collapse happens **here, at the notifier
edge**: the first down-detector of an episode announces, the first recovery-detector announces the recovery, and
every other notifier stays silent until the next episode.

## Exported API

```typescript
export const outageGate = {
  markDown(): boolean   // true = YOU announce the down; false = someone already did
  markUp(): boolean     // true = YOU announce the recovery; false = nothing was announced, or it already was
  reset(): void         // the test seam — back to 'idle'
}
```

## Data Flow / Notes

- **The state machine is three values:** `idle` → (`markDown`) `down` → (`markUp`) `up`. There is no path from
  `idle` straight to `up`, so a recovery with no preceding down is silent.
- **`markUp()` requires a `down` first.** A service that failed once and recovered without ever tripping the
  down gate announces nothing.
- **Callers must check the return value.** A detector that calls `markDown()` and announces regardless has
  re-broken the dedupe; the gate only arbitrates, it cannot suppress a toast the caller shows anyway.
- **`reset()` exists for tests only** — nothing in the app calls it.
- **No imports** — any module may import it, which is what lets the client and the health pollers share a latch
  without knowing about each other.

## Consumers

Three runtime importers: `services/apiClient.ts` (the failure/recovery gate), `components/ui/BackendStatusIndicator.tsx`
and `hooks/useSystemHealth.ts` (the health-poll transitions).

## Related

- [[atlas/ui/services/apiClient|apiClient]] — wraps both marks in its own failure tracker, then toasts through
  [[atlas/ui/services/notifyBus|notifyBus]]
- `frontend/src/hooks/useSystemHealth.ts`, `frontend/src/components/ui/BackendStatusIndicator.tsx` — the other
  detectors of the same episode

## Deprecation / Obsolete Notes

Active — the dedupe that keeps one outage to one message-center entry.
