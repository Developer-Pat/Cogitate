---
title: IssueAlerts
type: atlas-component
path: frontend/src/components/history/IssueAlerts.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# IssueAlerts

**Path**: `frontend/src/components/history/IssueAlerts.tsx`
**Last Updated**: 2026-12-02

## Purpose

One `alert alert-warning` strip summarising the **IssueReport** the node wrote: a headline of
"N frequent error(s) detected" / "M message spike(s) detected", and a **Show Details / Show Less**
button that expands the first five of each into lists (`message (countx)`, mono, `text-xs` for
errors).

Renders **nothing** when `issueReport` is absent or holds no frequent errors and no spikes — the
page shows no strip rather than a clean bill of health.

**Dead branch, kept for the record:** the `alert alert-success` "No issues detected in the selected
time range" path is unreachable — the early return above it already covers the empty case, so
`hasIssues` is always true by the time it is tested.

## Props Interface

```typescript
interface IssueAlertsProps {
  issueReport?: IssueReport | null   // from @/services/domain/HistoryService
}
```

## State Used

- `expanded: boolean` — the details toggle, default `false`; resets when the component remounts.
  A new report does not collapse it.

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — owner; supplies the report from `HistoryService`
- `frontend/src/components/history/StatsCards.tsx` — the counts the strip sits beneath
