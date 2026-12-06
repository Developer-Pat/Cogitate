---
title: CatalogTable
type: atlas-component
path: frontend/src/components/features/testing/CatalogTable.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# CatalogTable

**Path**: `frontend/src/components/features/testing/CatalogTable.tsx`

## Purpose

The test catalog as a selectable table — one row per test MODULE, with its derived
description, its cluster, its time class and its tab. Presentational only: it keeps no
state and fetches nothing. Selection, the view action and the run
action are all lifted to the parent page through callbacks, which is what lets the page
own the run lock and the modal.

Three lookup maps carry the columns' vocabulary: `TIER_BADGE` (colour), `TIER_SHORT`
(the word) and `TAB_BADGE` (colour, or `null`).

| time class | badge | word | meaning |
| --- | --- | --- | --- |
| `short` | `badge-success` | `short` | no I/O, pure logic |
| `medium` | `badge-info` | `medium` | local I/O — database, filesystem, the app itself |
| `variable` | `badge-warning` | `variable` | depends on an external service |

| tab | badge | word |
| --- | --- | --- |
| `runnable` | none (the default state needs no decoration) | — |
| `conditional` | `badge-warning` | `cond` |
| `quarantine` | `badge-ghost` | `quar` |
| `selftest` | `badge-info` | `self` |

The word comes from `TAB_WORD`, one arm per tab that wears a badge, so a badge can never name
another tab (`selftest` rows read `quar` until it was split out).

Columns: a select-all checkbox (`w-10`), **Test** (`w-full` — the module path with its derived
description beneath), **Tier** (`w-28`, the time-class badge), **Tests** (`w-24`, right-aligned count)
and a `w-20` actions column holding **Run**, then **View**.

A row shows the filename in `font-medium` over its derived description (an italic
"no docstring" when the module has none), and — for a test that carries one — its
`condition` in `text-warning` beneath: the missing dependency ("needs local Ollama") is
the most actionable thing about the row, so it is not left to the modal.

## Props Interface

```typescript
interface CatalogTableProps {
  entries: CatalogEntry[]
  selected: Set<string>
  onToggle: (path: string) => void
  onToggleAll: () => void
  onView: (entry: CatalogEntry) => void
  onRun: (entry: CatalogEntry) => void
  runBlocked?: string | null
  isLoading?: boolean
}
```

`runBlocked` is why a Run cannot start right now — the LOCK's own sentence when a run
holds it, or the profile's answer when the view is empty. Each row's Run is DISABLED
while it is set and carries the reason as its `data-tip` instead of failing on click;
the tip is attached to the disabled button itself rather than to a wrapping span, so it
is not reachable by hover — the `aria-label` is.

`isLoading` renders a centred spinner; an empty `entries` renders "Nothing here." Both
replace the table entirely.

## Dependencies

| Dependency | Type | Purpose |
| --- | --- | --- |
| `CatalogEntry`, `TimeClass`, `TestTab` | Types | The derived row shape and its two closed vocabularies, from the testing service |
| CSS `tooltip` class + `data-tip` | Markup convention | Every control carries one; the checkboxes are wrapped in a `span` so their tips survive being disabled |

## Related Components

- [[atlas/ui/components/features/testing/TestDetailsModal|TestDetailsModal]] — opened by `onView`
- [[atlas/ui/pages/TestingDashboard|TestingDashboard]] — the parent; owns selection, the run lock and the modal
