---
title: NavigationCard
type: atlas-component
path: frontend/src/components/dashboard/NavigationCard.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# NavigationCard

**Path**: `frontend/src/components/dashboard/NavigationCard.tsx`

## Purpose

The tile shell of the Dashboard's **Quick Navigation**: a circular icon badge, a title, a
description line and an "Open" affordance. The whole card is one react-router `Link`, so the tile
and the affordance are a single hit target — "Open" is a styled `span`, not a second link.

## Props

```typescript
interface NavigationCardProps {
  icon: React.ReactNode
  title: string
  description: string
  to: string
  /** Optional state on the card itself — the tile that reports something carries its own badge. */
  badge?: React.ReactNode
}
```

`badge` renders inside the `card-title` heading, after the title — the tile that reports a state
carries its badge on the tile, not in a separate row. `SetupNavCard` is the one caller that passes it.

## What it renders

- Icon badge: 14×14 (`w-14 h-14`) circle, `bg-primary/10` → `bg-primary/20` on hover.
- Title: `card-title text-lg`, with `badge` beside it.
- Description: `text-sm text-readout`.
- "Open" chip: `btn btn-ghost btn-sm`, primary text, its chevron gap widens on hover.
- Card hover: `shadow-xl` and a 1-step lift (`hover:-translate-y-1`), at the shared
  `--button-transition` duration.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `Link` | react-router-dom | The entire card is the navigation target |

## Usage

```tsx
<NavigationCard
  icon={<ChatBubbleIcon />}
  title="Agent Chat"
  description="Interact with AI agents in real-time conversations"
  to="/agent-interaction"
/>
```

## State

None — stateless; the caller owns any data behind `badge`.

## Related

- [[atlas/ui/components/dashboard/NavigationCards|NavigationCards]] — the grid of these tiles.
- [[atlas/ui/components/dashboard/SetupNavCard|SetupNavCard]] — the tile that uses `badge`.
