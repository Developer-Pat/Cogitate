---
title: LoadingSkeleton
type: atlas-component
path: frontend/src/components/LoadingSkeleton.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# LoadingSkeleton

**Path**: `frontend/src/components/LoadingSkeleton.tsx`

## Purpose

Four `animate-pulse` placeholder exports for a pending region: a full-page composition, a table, a
card, and a stat grid. All are stateless and propless (except the two counts below).

## Exports

```typescript
LoadingSkeleton()               // the composite: card + 4 stat tiles + a 5-row table card
TableSkeleton({ rows = 5 }: { rows?: number })
CardSkeleton()                  // title bar, an action block, three body lines
StatsSkeleton({ count = 4 }: { count?: number })   // a 1/2/4-column stat grid
```

`LoadingSkeleton` renders the same `--card-shadow` / `--card-radius` / `--card-padding` card classes
the real cards use, so the swap does not shift the layout.

## Mounted by no page

No page or component renders these; the only consumers are
`components/LoadingSkeleton.stories.tsx` and the unit tests. Pages that need a pending shape use
`Loading/PageLoader` as the route fallback or their own spinner.

## Related

- [[atlas/ui/components/Loading/PageLoader|PageLoader]] — the route-level Suspense fallback.
- [[atlas/ui/components/Loading/SkeletonLoader|SkeletonLoader]] — also unmounted; a second, typed
  skeleton (`card` / `table` / `text` / `stat`).
