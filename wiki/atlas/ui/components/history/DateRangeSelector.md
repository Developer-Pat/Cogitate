---
title: DateRangeSelector
type: atlas-component
path: frontend/src/components/history/DateRangeSelector.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# DateRangeSelector

**Path**: `frontend/src/components/history/DateRangeSelector.tsx`
**Last Updated**: 2026-12-06

## Purpose

The time window for everything the history page reads: six quick buttons — **Last 1h / 6h / 12h /
24h / 7d / 30d** — plus a **From** / **To** pair of `datetime-local` inputs for an explicit window.

Each quick button computes `to = now` and `from = now − N hours|days` and calls `onChange`
immediately; a date input change keeps the other end of the window.

Two presentation facts to know before reading the page:

- **The active quick range is highlighted.** The button whose `from` matches the current window
  (recomputed from `value.to`, within a minute's tolerance) carries `btn-active btn-selected` and
  `aria-pressed="true"`; the rest stay `btn-ghost`.
- **The inputs and the buttons share LOCAL time.** `formatDate` builds `YYYY-MM-DDTHH:mm` from the
  date's local fields — `datetime-local` reads and writes local time — and `handleQuickRange` uses
  local `setHours`/`setDate`.

Exports the `TimeRange` type (`{ from: Date; to: Date }`), which the page imports for its own state.
`HistoryService` declares a structurally identical `TimeRange` of its own rather than importing this one.

## Props Interface

```typescript
interface TimeRange { from: Date; to: Date }

interface DateRangeSelectorProps {
  value: TimeRange
  onChange: (range: TimeRange) => void
}
```

No internal state — fully controlled; no service calls.

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — its only consumer; owns the range and re-queries on change. Rendered on the Log Analysis and Message Analysis tabs, not on Session Analysis.
- `frontend/src/components/history/SessionAnalysisControls.tsx` — the sibling control bar
- `frontend/src/services/domain/HistoryService.ts` — consumes the range (as its own `TimeRange`)
