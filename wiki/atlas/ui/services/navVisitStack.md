---
title: navVisitStack
type: atlas-service
path: frontend/src/services/navVisitStack.ts
confidence: high
updated: 2026-12-14
verified: 2026-12-14
tags: [type/service, domain/navigation, status/active]
---

# navVisitStack

**Path**: `frontend/src/services/navVisitStack.ts`
**Type**: service — exported functions over `sessionStorage['cog-nav-visits']`; no class, no instance

The **ordered visit stack** behind the command box's Back / Next arrows: the pages this tab has
visited in visit order, plus a cursor that walks them like a browser's history control. The other
shape from [[atlas/ui/services/navHistory|navHistory]] (a most-used-first frequency aggregate) —
that one cannot answer "where was I just now".

## Exports

| Export | What it does |
|---|---|
| `visitStack()` | snapshot: `entries`, `cursor`, `canBack`, `canNext`, `backTo`, `nextTo` |
| `recordVisit(to, label?)` | an ordinary navigation: appends a visit (a no-op when `to` is already on the cursor), dropping anything ahead of the cursor; bounded to 100 |
| `recordHistoryMove(to, label?)` | a browser back/forward (`POP`): moves the cursor over an adjacent entry; a non-adjacent destination is recorded as a fresh visit |
| `recordReplacedVisit(to, label?)` | a `REPLACE` navigation: overwrites the entry on the cursor, adding no back step |
| `stepVisitBack()` / `stepVisitNext()` | move the cursor one entry and return the entry to navigate to, or `null` at the end |
| `clearVisitStack()` | wipe the store |
| `subscribeVisitStack(fn)` | notified on every change; returns the unsubscribe |

```typescript
interface VisitEntry { to: string; label?: string }
interface VisitStackState {
  entries: VisitEntry[]
  cursor: number            // index of the page on screen; -1 when empty
  canBack: boolean
  canNext: boolean
  backTo: VisitEntry | null // what the Back arrow would land on
  nextTo: VisitEntry | null // what the Next arrow would land on
}
```

## Data Flow / Notes

- **Per-tab (`sessionStorage`)**: a history belongs to the tab — a second tab walks its own
  visits, and the store survives a reload of the tab.
- **Bounded to 100** (`MAX_KEPT`, oldest dropped on append); a corrupt or absent store degrades
  to "no history" rather than throwing, and a quota error on write is swallowed.
- **The cursor moves before the navigation**: an arrow calls `stepVisitBack`/`stepVisitNext`, then
  navigates in place, and the arrival's `recordVisit` matches the entry already on the cursor and
  appends nothing. A new visit after stepping back discards the forward branch.
- **Queries are part of the destination** (`/settings?tab=appearance` and `/settings?tab=general`
  are two entries).

## Consumers

- `components/features/agentInteraction/NavVisitRecorder.tsx` — the shell-mounted location watcher
  that fills the stack (`useNavigationType()`: `POP` → `recordHistoryMove`, `REPLACE` →
  `recordReplacedVisit`, else `recordVisit`) and labels entries from `appNavigation`.
- `components/features/agentInteraction/useCommandBox.ts` — subscribes for the arrow state and
  exposes `visitBack` / `visitNext`; `CommandBoxPanel` draws the arrows and the Alt+← / Alt+→ keys.

## Related

- [[atlas/ui/services/navHistory|navHistory]] — the frequency aggregate beside it
- [[atlas/ui/components/features/agentInteraction/NavVisitRecorder|NavVisitRecorder]] — the recorder
- [[dev-notes/frontend/command-box|The Command Box]] — the header arrows and their keys

## Deprecation / Obsolete Notes

Active.
