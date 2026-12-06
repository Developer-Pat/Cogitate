---
title: PageLoader
type: atlas-component
path: frontend/src/components/Loading/PageLoader.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# PageLoader

**Path**: `frontend/src/components/Loading/PageLoader.tsx`

## Purpose

The page-level loading state: three pulsing primary dots and the line "Loading page...". It is the
app's route-level `<Suspense fallback>` in `App.tsx`, so it is what a lazy page chunk shows while it
downloads.

## What it renders

`flex flex-col items-center justify-center min-h-64 p-8` holding a row of three
`w-4 h-4 rounded-full bg-primary animate-pulse` dots with `animationDelay` `0.2s` and `0.4s`, then a
`mt-4 text-readout` caption.

## Props

None — a fixed indicator, default export, no state.

## Related

- [[atlas/ui/components/Loading/SkeletonLoader|SkeletonLoader]] — the shape-matching variant.
- [[atlas/ui/components/LoadingSkeleton|LoadingSkeleton]] — the top-level page skeleton.
