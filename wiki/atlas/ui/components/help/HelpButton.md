---
title: HelpButton
type: atlas-component
path: frontend/src/components/help/HelpButton.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# HelpButton

**Path**: `frontend/src/components/help/HelpButton.tsx`
**Last Updated**: 2026-12-02

## Purpose
Context-aware help trigger — dispatches an `open-help-modal` CustomEvent that `HelpModal`'s right-drawer listens for. The `context` prop names the `wiki/help/` page (matched by the page's frontmatter category). The button carries the HelpCircle icon and, from the `sm` breakpoint up, its label (default "Help"); the tip carries `label`, while the accessible name is always the literal `Help`.

## Props Interface
```typescript
export interface HelpButtonProps {
  context?: string      // wiki help context id; default 'help_page'
  className?: string
  tooltipPosition?: 'top' | 'bottom' | 'left' | 'right'   // default 'top'
  size?: 'sm' | 'md' | 'lg'   // default 'md'
  showIcon?: boolean          // default true
  showLabel?: boolean         // default true
  label?: string              // default 'Help' — the visible text AND the tip
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `HelpCircle` (`lucide-react`) | Icon | The trigger glyph (16/20/24 px by size) |
| `window.dispatchEvent` | DOM | `open-help-modal` with `detail: { context, documentTitle: 'Help', timestamp }`; the click's propagation is stopped first |

## Usage Example
```tsx
<HelpButton context="agent-profiles" size="sm" />
```

## State Used
None — the click is an event dispatch.

## Related Components
- `frontend/src/components/help/HelpModal.tsx` — listens for `open-help-modal`, renders the wiki help in a right drawer
- Pages mount it directly — ~25 call sites beside each page's own header or banner; `PageBanner` does not
  carry it (it mounts `ExaPromptFlyout` only).