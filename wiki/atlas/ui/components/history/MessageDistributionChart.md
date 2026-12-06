---
title: MessageDistributionChart
type: atlas-component
path: frontend/src/components/history/MessageDistributionChart.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# MessageDistributionChart

**Path**: `frontend/src/components/history/MessageDistributionChart.tsx`
**Last Updated**: 2026-12-06

## Purpose

"How long are the messages" as four `<progress>` bars in one card — **Short** (< 100 chars),
**Medium** (100–500), **Long** (500–1000), **Very Long** (> 1000) — each with a colour dot
(`bg-info` / `bg-success` / `bg-warning` / `bg-error`), the bucket's character range, its raw count
and its share, then a divider and the **Total Messages**.

- Percentages are `Math.round(value / total * 100)`; the bar is the percentage, so the four bars are
  shares of one whole rather than absolute counts.
- `total === 0` renders the empty state — a 📊 glyph and "No message data available" — instead of
  four zero bars.
- `isLoading` renders a four-row skeleton under the same title; no distribution and not loading →
  nothing.
- The bucket boundaries are the labels' own; this component does not compute them (the service does).

## Props Interface

```typescript
interface MessageDistributionChartProps {
  distribution?: MessageLengthDistribution   // { short, medium, long, veryLong } — from HistoryService
  isLoading?: boolean
}
```

Presentational only — no state, hooks or service calls.

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — owner; renders it in the Message Analysis tab
- `frontend/src/components/history/MessagePerformanceCards.tsx` — the metric cards directly above it
- `frontend/src/hooks/useHistory.ts` — `useMessagePerformance` supplies both
