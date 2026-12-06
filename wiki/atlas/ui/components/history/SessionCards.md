---
title: SessionCards
type: atlas-component
path: frontend/src/components/history/SessionCards.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# SessionCards

**Path**: `frontend/src/components/history/SessionCards.tsx`
**Last Updated**: 2026-12-06

## Purpose

One card per analysed session in a `grid-cols-1 md:grid-cols-2 lg:grid-cols-3` — the per-session
counterpart to `SessionSummaryCards`.

Each card carries: the title (truncated, with the full title on `title`; "New Session" when absent),
the first eight characters of the session id in mono, the agent id (`N/A` when empty), a 2×2 metric
grid (**Messages**, **Tokens**, **Avg Time**, **Speed**), a session-duration line rendered only when
`duration > 0`, and Created/Updated stamps.

Formatting worth knowing: Avg Time is a raw `Nms` below a second and `N.NNs` above (`N/A` at 0);
Speed is a raw `N t/s` (`N/A` at 0); Tokens is `toLocaleString()` (`0` at zero); duration steps
`Ns → Nm Ss → Nh Nm`; both timestamps go through a local `formatDate` (`toLocaleString('en-US',
{ month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })`).

Three render states: `isLoading` → three skeleton cards; no sessions → the 💬 empty card ("No
sessions found" / "Start chatting to create sessions"); otherwise the grid.

## Props Interface

```typescript
interface SessionCardsProps {
  sessions?: SessionAnalysisSummary[]   // from @/services/domain/HistoryService
  isLoading?: boolean
}
```

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — owner; renders it under the aggregate cards
- `frontend/src/components/history/SessionSummaryCards.tsx` — the aggregate variant
- `frontend/src/services/domain/HistoryService.ts` — `SessionAnalysisSummary`
