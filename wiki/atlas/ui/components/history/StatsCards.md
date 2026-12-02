---
title: StatsCards
type: atlas-component
path: frontend/src/components/history/StatsCards.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# StatsCards

**Path**: `frontend/src/components/history/StatsCards.tsx`
**Last Updated**: 2026-12-02

## Purpose

Four summary cards for the log histogram: **Total Logs**, **Unique Messages**, **Errors**,
**Warnings** — one row of `grid-cols-1 md:grid-cols-4` DaisyUI cards.

Two of the four are computed here rather than passed in:

- **Unique Messages** is `histogram.length` — the number of histogram rows, i.e. distinct
  message groupings, not a count of occurrences.
- **Errors** and **Warnings** sum `count` over the rows whose `levels` array contains
  `error`/`critical` and `warning` respectively.

A passed `errorCount`/`warningCount` wins over the computed value via `errorCount || calculated`,
so an explicit **0** falls back to the histogram's count — a caller cannot force zero.

`totalLogs` renders as the string `'N/A'` when falsy, so an unloaded page reads "N/A" rather than 0.
Colour: Errors `text-error` when > 0 else `text-success`; Warnings `text-warning` when > 0 else
`text-success`.

## Props Interface

```typescript
interface StatsCardsProps {
  histogram: LogHistogram[]          // from @/services/domain/HistoryService
  totalLogs?: number
  errorCount?: number                // default 0 — but 0 is treated as "not supplied"
  warningCount?: number              // default 0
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
