---
title: TagBadge
type: atlas-component
path: frontend/src/components/Tools/TagBadge.tsx
confidence: high
updated: 2026-12-03
verified: 2026-12-05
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

- **The tooltip applies whether or not the chip is clickable.** `showTooltip` (default true) governs
  it alone, so a filter chip carries the tag's description. A `clickable` chip is a
  `<button type="button">` (keyboard-activatable); a non-clickable one is a `<span>`.
- `onClick` only fires when BOTH `clickable` and `onClick` are supplied.

## Props Interface

```typescript
interface TagBadgeProps {
  tag: string
  showTooltip?: boolean        // default true — independent of clickable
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
