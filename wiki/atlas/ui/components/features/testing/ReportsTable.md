---
title: ReportsTable
type: atlas-component
path: frontend/src/components/features/testing/ReportsTable.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# ReportsTable

**Path**: `frontend/src/components/features/testing/ReportsTable.tsx`

## Purpose

The test runs that exist **on disk**, newest first, with an expandable detail panel per
report. It lists what actually ran — not what was requested — so a report whose counts
are missing shows as unparsed rather than as zero, and a skip keeps its REASON.

**The skip reasons are the point.** "12 tests are not running because Ollama is down" is
something a person can act on; a bare count is not.

Counts are coloured by meaning: `failed`/`error` in `text-error`, `skipped` in
`text-warning`, `passed` in `text-success`, `warning`/`warnings` dimmed. Any count pytest
emits outside that vocabulary is still printed.

The table owns one piece of state: `expanded`, the single row whose detail panel
is open (View toggles to Hide). Everything else is the page's.

## Columns

A select checkbox (`w-10`, for a BATCH retire), **Run** (the folder name, a `self-test`
badge for a deliberately red run, and "took Ns on this machine"), **Group** (`w-24`, a
`badge-ghost`, `—` when absent), **Result** (the counts, or "no summary — truncated, in
flight, or crashed early" when the report did not parse), **Verdict** (`w-32`, the words
rather than the exit code, which stays on the tip), and a `w-20` actions column holding
**View**/**Hide**, **Save** and **Delete**.

Save and Delete are always visible and are disabled with their reason when they cannot
run — Save while the run is being written or when no handler is wired; Delete while
`runningRunId` names the row. Both tips say whether the action is wired at all.

## Props Interface

```typescript
interface ReportsTableProps {
  reports: RunSummary[]
  isLoading?: boolean
  onDelete?: (run: RunSummary) => void      // retire ONE run — the page owns the call and the confirmation
  onSave?: (run: RunSummary) => void        // keep a COPY of one run — the page owns the dialog and the destination
  runningRunId?: string | null
  selected?: Set<string>                    // the runs ticked for a batch retire — the page owns the set
  onToggle?: (name: string) => void
  onToggleAll?: () => void
}
```

`runningRunId` is the run the LOCK names: that row's Delete is disabled with its reason
("it cannot be deleted while it is writing") rather than failing on click. Delete is the
page's action — this table only asks for it. The selection is likewise the page's: a table
that kept its own set would disagree with the count in the action bar.

`isLoading` renders a centred spinner; an empty `reports` renders "No test runs yet."

## Detail Panel

`DetailPanel` is local to the file and fetches ONE report when its row is opened — the
detail and the diff together, in parallel, because "why did this fail?" is answered
mostly by "what changed". It reads the client's `{error}` return rather than expecting a
throw, and shows "Could not read this report." when the read fails.

It renders, in order: the run's own note; failures and errors with the pytest kind badge,
the location and the message cleaned of pytest's console markers (`readableProse` — the
`E `/`> ` prefixes and section rules stay in the API); skips with their reason; and
**What changed**, against `diff.baseline` — the last green run of the same selection.
The diff's four lists (newly failing, fixed, added, gone) each print at most 12 names and
say how many more are in `report.xml`; a diff that could not be made shows its
`reason` instead, because an empty diff would read as "nothing changed", a different
fact.

## Dependencies

| Dependency | Type | Purpose |
| --- | --- | --- |
| `DetailPanel` | Local component | Fetches and renders ONE report, plus its diff, when a row is expanded |
| `RunSummary`, `RunDetail`, `RunDiff` | Types | The on-disk run's summary, full report and diff, from the testing service |
| `testingService` | Service | `getRun` and `getDiff` — the only two calls the table makes |
| `verdictOf`, `VERDICT_BADGE` | Util | The words for how a run ended, from its counts and exit code |
| `readableProse` | Util | Strips pytest's console markers from a failure message for display |

## Related Components

- [[atlas/ui/components/features/testing/CatalogTable|CatalogTable]] — what COULD run; this is what DID
- [[atlas/ui/components/features/testing/DeleteRunModal|DeleteRunModal]] — the confirmation `onDelete` opens
- [[atlas/ui/pages/TestingDashboard|TestingDashboard]] — the parent
