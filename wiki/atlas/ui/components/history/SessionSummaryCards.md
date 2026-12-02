---
title: SessionSummaryCards
type: atlas-component
path: frontend/src/components/history/SessionSummaryCards.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# SessionSummaryCards

**Path**: `frontend/src/components/history/SessionSummaryCards.tsx`
**Last Updated**: 2026-12-02

## Purpose

The aggregate block under an analysis run — **six** cards, not four: a first row of four
(`Total Sessions`, `Total Messages`, `Total Tokens`, `Avg Messages/Session`) and two `md:col-span-2`
half-width cards beneath (`Avg Tokens/Session`, `Avg Session Duration`).

- Numbers are `toLocaleString()`-formatted; durations render `Ns` under a minute and `Nm Ss` above,
  with `'N/A'` at zero.
- The "estimated" subtitle on Total Tokens is honest: tokens are estimated upstream, not counted by
  a tokenizer at read time.
- `isLoading` renders four skeleton cards (the two wide ones are absent while loading, so the block
  changes height).
- No result and not loading → renders nothing.

## Props Interface

```typescript
interface SessionSummaryCardsProps {
  result?: SessionAnalysisResult   // from @/services/domain/HistoryService
  isLoading?: boolean
}
```

Presentational only — no state, no service calls.

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — owner; holds the analysis result
- `frontend/src/components/history/SessionCards.tsx` — the per-session cards below this block
