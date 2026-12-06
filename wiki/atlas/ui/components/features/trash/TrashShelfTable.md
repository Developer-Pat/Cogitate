---
title: TrashShelfTable
type: atlas-component
path: frontend/src/components/features/trash/TrashShelfTable.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# TrashShelfTable

**Path**: `frontend/src/components/features/trash/TrashShelfTable.tsx`

## Purpose

One shelf's entries, and the two verbs that are true of them: what the entry is, what it holds, how
big and how old it is, and **Restore** / **Delete forever**.

## The columns, as rendered

| Column | Cell |
|---|---|
| Entry | `entry.name`, `font-mono text-xs` |
| Holds | `holds()` — the names when there are 1–3 files, `N files` beyond that (names on the title), `empty` for a bare directory, `—` for a file |
| What it is | `entry.note` — rendered ONLY when the note is not shared down the column |
| Size (`w-24`) | `sizeLabel()` — `N B`, `N KB` (rounded), `N.N MB` |
| Retired (`w-52`) | `entry.retired_at` as a local date-time |
| (actions, `w-56`) | Restore, where the shelf offers one; Delete forever on every row |

**The column-variance rule is applied here rather than assumed.** A column that reads one value on
every live row carries nothing, so the shelf's own sentence about its entries (`note`) is MEASURED
at render by `shelfShape()`: when every entry says the same thing, the column is dropped and the
sentence is hoisted into the page's blurb; when it differs (a trashed agent beside residue on the
agents shelf), it stays a column. `shelfShape()` returns `{sharedNote, mixedStates}` so the blurb
and this table cannot disagree about what is shared, and the same sentence is on screen once.

**Two levels of Restore refusal, both stated rather than shown as a dead button:**

- a shelf that never restores (`listing.restorable === false`) gets **no Restore control at all** —
  a column of disabled buttons reads as a broken app, and the blurb already says why this shelf has
  no way back;
- on a shelf that does restore, an entry with no record keeps the button **disabled**, with the
  shelf's own sentence as its tooltip.

**Delete forever is on every row** and never disabled: the irreversible act is always reachable by
a person who asks for it.

## States

- `isLoading` → a centred `loading-spinner loading-lg`, no table.
- No entries → "Nothing on this shelf.", plus the line that nothing arrives here on its own: there
  is no retention rule and nothing is pruned automatically.
- `busyName` → that row's Restore control reads `Restoring…`; the other rows are untouched.

## Props

```typescript
interface TrashShelfTableProps {
  listing: TrashListing | null
  isLoading: boolean
  /** The entry whose Restore is in flight — that row says so, the others do not. */
  busyName: string | null
  onRestore: (entry: TrashEntry) => void
  onPurge: (entry: TrashEntry) => void
}
```

## Related

- [[atlas/ui/pages/Trash|Trash page]] — the page that owns the calls and the blurb.
- [[atlas/ui/components/features/trash/PurgeEntryModal|PurgeEntryModal]] — where Delete forever
  leads.
