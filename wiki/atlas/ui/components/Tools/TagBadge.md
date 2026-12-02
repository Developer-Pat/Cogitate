---
title: TagBadge
type: atlas-component
path: frontend/src/components/Tools/TagBadge.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# TagBadge

**Path**: `frontend/src/components/Tools/TagBadge.tsx`
**Last Updated**: 2026-12-02

## Purpose

A tool tag as a chip. The visible text, the colour class and the tooltip text all come from
`@/types/toolTags` — `getTagLabel`, `getTagBadgeClass`, `getTagDescription` — so an unknown tag still
renders (with the helpers' fallback styling) rather than vanishing.

Two behaviours to know:

- **`clickable` wins over `showTooltip`.** The tooltip is skipped when `clickable` is true regardless
  of `showTooltip`, so a filter chip — the one place a reader might want to know what the tag means —
  is the one place the description is not shown. Clicking is also the only affordance: the chip is a
  `div` with `onClick`, not a button, so it carries no keyboard path.
- `onClick` only fires when BOTH `clickable` and `onClick` are supplied.

## Props Interface

```typescript
interface TagBadgeProps {
  tag: string
  showTooltip?: boolean        // default true — ignored when clickable
  size?: 'sm' | 'md' | 'lg'    // default 'sm'
  clickable?: boolean          // default false — adds cursor-pointer + hover:opacity-80
  onClick?: (tag: string) => void
  className?: string
}
```

## Usage

```tsx
<TagBadge tag={t} clickable onClick={filterByTag} />
```

Stateless; the tooltip, when present, is DaisyUI's inline `tooltip tooltip-top` + `data-tip`.

## Related

- `frontend/src/components/Tools/ToolsTableFilters.tsx` — the clickable chips
- `frontend/src/components/Tools/ToolsTableRow.tsx` — a tool's tags in a row
- `frontend/src/types/toolTags.ts` — label/colour/description helpers
