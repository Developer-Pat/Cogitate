---
title: SkeletonLoader
type: atlas-component
path: frontend/src/components/Loading/SkeletonLoader.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# SkeletonLoader

**Path**: `frontend/src/components/Loading/SkeletonLoader.tsx`

## Purpose

A configurable loading placeholder: `count` copies of one skeleton shape, each animated with
`animate-pulse`, so a pending region keeps the layout it will have when its data arrives.

## Props

```typescript
interface SkeletonLoaderProps {
  type?: 'card' | 'table' | 'text' | 'stat'  // default 'card'
  count?: number                             // default 1
  className?: string                         // default '' — applied to the outer wrapper
}
```

## The four shapes

| `type` | Renders |
|---|---|
| `card` | A house card: title bar, three body lines, one action block |
| `table` | A `table table-zebra w-full` header plus **five rows × five columns**, fixed — `count` only repeats the whole table |
| `stat` | A DaisyUI `stat` with figure, title, value and description bars |
| `text` (and any unknown value) | Four body lines, the last two shorter |

The switch's `default` shares the `text` branch, so a value outside the union degrades to the text
skeleton rather than throwing.

## Composition

The wrapper carries `className`; each copy after the first is wrapped in a `mt-4` div, so `count`
stacks with the same spacing the house uses between cards.

## Mounted by no page

Only `components/Loading/__tests__/SkeletonLoader.test.tsx` renders it. Pages that need a pending
shape use `LoadingSkeleton` or their own spinner.

## Related

- [[atlas/ui/components/Loading/PageLoader|PageLoader]] — the dot-pulse route fallback.
- [[atlas/ui/components/LoadingSkeleton|LoadingSkeleton]] — the top-level page skeleton in use.
