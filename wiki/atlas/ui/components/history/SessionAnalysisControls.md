---
title: SessionAnalysisControls
type: atlas-component
path: frontend/src/components/history/SessionAnalysisControls.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# SessionAnalysisControls

**Path**: `frontend/src/components/history/SessionAnalysisControls.tsx`
**Last Updated**: 2026-12-06

## Purpose

The bar that drives the system-history analysis: an **Analyze Last:** segmented group of
`5 / 10 / 20 / 50` sessions, and one action button whose label and icon follow state.

- The picked limit is `btn-active btn-primary`; the others are `btn-ghost`.
- Button text: **Analyzing...** (ASCII dots) with a spinner while `isLoading`; **Regenerate Analysis**
  (refresh glyph) when `hasData`; otherwise **Generate Analysis** (clipboard glyph).
- Both the buttons and the action are disabled while `isLoading`, so a run cannot be restarted
  mid-flight and the limit cannot change under a run in progress.

Fully controlled and pure JSX — no hooks, no services; the parent owns the limit, the run and the
result.

## Props Interface

```typescript
interface SessionAnalysisControlsProps {
  limit: number                      // one of the LIMIT_OPTIONS values
  onLimitChange: (limit: number) => void
  onGenerate: () => void
  isLoading?: boolean                // default false
  hasData?: boolean                  // default false — flips the label to "Regenerate"
}
```

`LIMIT_OPTIONS = [5, 10, 20, 50]` is a module constant; a `limit` outside it renders with no
button active rather than an error.

## Usage

```tsx
<SessionAnalysisControls limit={limit} onLimitChange={setLimit} onGenerate={analyze} isLoading={busy} hasData={!!analysis} />
```

## Related Components

- `frontend/src/pages/SystemHistory.tsx` — owner; owns the limit and the analysis call
- `frontend/src/components/history/SessionCards.tsx` — renders the analysis returned for those sessions
