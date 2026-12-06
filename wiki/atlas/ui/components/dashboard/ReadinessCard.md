---
title: ReadinessCard
type: atlas-component
path: frontend/src/components/dashboard/ReadinessCard.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---

# ReadinessCard

**Path**: `frontend/src/components/dashboard/ReadinessCard.tsx`

## Purpose

The Dashboard's one verdict: whether this install can answer yet, and what it still owes. It reads
`GET /api/v1/setup/readiness` through `readinessService.get()` and states the answer on the card
itself — the house rule that state sits on the element, not in a headline above a grid.

No props: the card owns its fetch and takes no width or copy from the page.

## What it shows

| Report state | Rendering |
|---|---|
| ready | green line — "Ready — a model answers and agents are installed" |
| not ready | red line — "Not configured — N things left" (`thing`/`things` by count), then the owed items |
| read failure | "Readiness unknown" in warning tone, with the sentence that the backend did not answer the setup check and this says nothing about whether the install works |
| not yet loaded | "Checking…" |

The owed list is `report.items.filter(i => i.counted && i.state !== 'ok')`. Each row is an icon, a
router `Link` to the item's `href`, and the item's `detail` beneath — the card points at the fixing
page, it never asks the reader to perform a step where the step cannot yet be done.

Item icons and tones follow the four states: `unmet` → `AlertTriangle` in `text-error`, `blocked` →
`Hourglass` in `text-warning`, `ok` → `CheckCircle2` in `text-success`, anything else → `Hourglass`
in `text-readout`.

## Controls

- **Header info tip** — "Whether this install can answer yet, and what is still owed".
- **Re-check** (`RefreshCw`, `btn-ghost btn-xs`, `aria-label="Re-check system readiness"`) — calls the
  same loader again. The header tip for it is "Measure the checks again".
- **Footer action** — `Open Setup` (`btn-primary`) while something is owed, `Review setup`
  (`btn-ghost`) once the report is ready or unread; the tip reads "The Setup page takes these in order".

All three tips are `PortalTooltip` (`side="top"`): the card sits in the shell's scroll column, where a
DaisyUI bubble is clipped and widens the column into a scrollbar.

## Failure behaviour

A read failure sets `failed` and keeps `report` unset — the card must never present "ready" because it
could not read the verdict. That is the failure this card exists to make impossible.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `readinessService` | service (`@/services/readinessService`) | `get()` returns the `ReadinessReport`; its `ReadinessItem`/`ReadinessReport` types are imported with it |
| `PortalTooltip` | component (`@/components/ui/PortalTooltip`) | The three tips, portal-escaped from the scroll column |
| `Link` | react-router-dom | Item rows and the footer door |
| `lucide-react` | icons | `AlertTriangle`, `CheckCircle2`, `Hourglass`, `RefreshCw` |

## Consumers

- [[atlas/ui/pages/Dashboard|Dashboard]] — rendered first, above the Quick Navigation grid.
- `SetupNavCard` reads the same endpoint for its one badge, so the tile and this card cannot disagree.

## Related

- [[atlas/ui/components/dashboard/SetupNavCard|SetupNavCard]] — the door plus one badge.
- [[atlas/ui/components/dashboard/Dashboard Index|Components — dashboard]] — the area index.
