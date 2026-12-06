---
title: IssueAlerts
type: atlas-component
path: frontend/src/components/history/IssueAlerts.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# IssueAlerts

**Path**: `frontend/src/components/history/IssueAlerts.tsx`
**Last Updated**: 2026-12-06

## Purpose

One `alert alert-warning` strip summarising the **IssueReport** the node wrote: a headline of
"N frequent error(s) detected" / "M message spike(s) detected", and a **Show Details / Show Less**
button that expands the first five of each into lists (`message (countx)`, mono, `text-xs` for
errors).

Renders **nothing** when `issueReport` is absent, and the page does not mount it at all until the
issue query settles (`!issuesLoading`), so a loading range shows no strip either; a present report with
no frequent errors and no spikes renders the `alert alert-success` "No issues detected in the selected
time range" strip, so a clean range is visible rather than silent. The warning strip carries the counts,
an expandable first-five list, and a **Show Details / Show Less** button.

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
