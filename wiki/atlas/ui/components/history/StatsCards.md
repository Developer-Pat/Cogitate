---
title: StatsCards
type: atlas-component
path: frontend/src/components/history/StatsCards.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# StatsCards

**Path**: `frontend/src/components/history/StatsCards.tsx`
**Last Updated**: 2026-12-06

## Purpose

Four summary cards for the log histogram: **Total Logs**, **Unique Messages**, **Errors**,
**Warnings** — one row of `grid-cols-1 md:grid-cols-4` DaisyUI cards.

Two of the four are computed here rather than passed in:

- **Unique Messages** is `histogram.length` — the number of histogram rows, i.e. distinct
  message groupings, not a count of occurrences.
- **Errors** and **Warnings** sum `count` over the rows whose `levels` array contains
  `error`/`critical` and `warning` respectively.

A passed `errorCount`/`warningCount` wins over the computed value via `errorCount ?? calculated`,
so an explicit **0** is honoured — the caller can state "there are none".

`totalLogs` renders as the string `'N/A'` only when it is absent (`??`), so a genuine 0 reads "0".
Colour: Errors `text-error` when > 0 else `text-success`; Warnings `text-warning` when > 0 else
`text-success`.

## Props Interface

```typescript
interface StatsCardsProps {
  histogram: LogHistogram[]          // from @/services/domain/HistoryService
  totalLogs?: number
  errorCount?: number                // absent → the histogram's count; 0 is honoured
  warningCount?: number              // absent → the histogram's count
}
```

## Usage

```tsx
<StatsCards histogram={hist} totalLogs={total} errorCount={errs} warningCount={warns} />
```

Rendered by `frontend/src/pages/SystemHistory.tsx`. No state, no hooks, no service calls.

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — owner
- `frontend/src/components/history/HistogramTable.tsx` — the table of the same histogram
