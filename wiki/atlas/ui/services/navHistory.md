---
title: navHistory
type: atlas-service
path: frontend/src/services/navHistory.ts
confidence: high
updated: 2026-12-14
verified: 2026-12-06
tags: [type/service, domain/navigation, status/active]
---

# navHistory

**Path**: `frontend/src/services/navHistory.ts`
**Type**: service — three exported functions over `localStorage['cog-nav-history']`; no class, no instance

The shortcut list behind the Ask-Exa box: where you actually go, so the **mouse path needs no typing**. Entries
are aggregated BY destination (a repeat raises `count` instead of adding a row), most-used first with recency
as the tie-break, bounded to 40.

## Exports

| Export | What it does |
|---|---|
| `recordNav(to, label, now?)` | one open = one count; an empty `to` is ignored (a tab app has no path to store). A later non-empty `label` replaces the stored one |
| `navHistory(limit = 6)` | the shortcuts, most-used first |
| `clearNavHistory()` | wipe the store — the box's `Clear` control, confirmed through the toaster |

```typescript
interface NavHistoryEntry {
  to: string
  label: string
  count: number    // opens of this destination
  lastAt: number   // unix ms of the most recent open — the tie-break
}
```

## Data Flow / Notes

- **Sort is `count` desc, then `lastAt` desc**, applied on write, so a place you live in stays at the top and a
  one-off drifts down.
- **Bounded to 40** (`MAX_KEPT`, sliced on write); `navHistory()`'s default list is the top 6.
- **A convenience, never a source of truth**: a corrupt or absent store degrades to "no history" rather than
  throwing, and a write that hits a private-mode quota error is swallowed — this runs in the header of every
  page in the app.
- Reading filters to entries carrying a string `to`; a non-array or unparseable payload reads as empty.

## Consumers

`components/features/agentInteraction/useCommandBox.ts` — the only runtime consumer, which uses all three
exports plus the type.

## Related

- [[atlas/ui/services/navVisitStack|navVisitStack]] — the ordered visit stack beside it (the box's Back / Next arrows)
- [[atlas/ui/services/appNavigation|appNavigation]] — the route table the `to` values come from
- [[dev-notes/frontend/command-box]] — the box that renders the list

## Deprecation / Obsolete Notes

Active.
