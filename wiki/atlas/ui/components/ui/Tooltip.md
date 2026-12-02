---
title: Tooltip
type: atlas-component
path: frontend/src/components/ui/Tooltip.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# Tooltip

**Path**: `frontend/src/components/ui/Tooltip.tsx`
**Last Updated**: 2026-12-02

## Purpose

The house wrapper for a DaisyUI tooltip — and nothing more. It is a `<div className="tooltip
tooltip-<side>" data-tip={content}>` around its children, which is the whole implementation: DaisyUI's
CSS does the showing, so there is no state, no timer, no portal, no `role`.

It replaced a hand-rolled JS tooltip (state + show timer + absolutely-positioned bubble) on
2026-09-06; the API survived the swap, the machinery did not. Consequence worth knowing: there is
**no delay** and no way to pass one — a `delay` prop does not exist, and adding it would do nothing.

Most controls in the app do not use this wrapper at all; they put `tooltip tooltip-<side>` +
`data-tip` on the element directly. The wrapper exists for the cases where the trigger is a custom
component rather than a plain element.

## Props Interface

```typescript
interface TooltipProps {
  content: string                                        // becomes data-tip
  children: React.ReactNode
  position?: 'top' | 'bottom' | 'left' | 'right'         // default 'top' → tooltip-top
}
```

## Dependencies

DaisyUI's `tooltip` / `tooltip-top|bottom|left|right` classes and `data-tip` attribute. No React
hooks, no services, no stores.

## Usage

```tsx
import Tooltip from '@/components/ui/Tooltip'

<Tooltip content="Refresh the dashboard" position="top">
  <button onClick={handleRefresh} className="btn btn-sm">↻</button>
</Tooltip>
```

## Consumers

Seven modules import it directly:

`components/BuildModeBadge.tsx`, `components/BuildModeSwitch.tsx`, `components/CacheBuster.tsx`,
`components/features/providers/UsageDashboard.tsx`, `pages/LocalProviders.tsx`,
`pages/ProviderDashboard.tsx`, `pages/WikiViewer.tsx`.

Everything else that shows a tip is using the classes inline — a `data-tip` without the `tooltip`
class renders no tip at all (see `todo/banks/atlas-components-walk.md`, entry 17).

## Related

- `frontend/src/components/ui/PortalTooltip.tsx` — the one that DOES need a portal (it must escape
  clipping ancestors), and therefore does carry state
