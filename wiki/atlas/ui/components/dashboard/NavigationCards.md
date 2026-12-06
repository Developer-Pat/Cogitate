---
title: NavigationCards
type: atlas-component
path: frontend/src/components/dashboard/NavigationCards.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# NavigationCards

**Path**: `frontend/src/components/dashboard/NavigationCards.tsx`

## Purpose

The Dashboard's **Quick Navigation** section: four static destination tiles plus the `SetupNavCard`
tile, under one `section` heading. No props — the card list is a module-level constant.

## The five tiles

| Tile | Destination | Icon |
|---|---|---|
| Agent Chat | `/agent-interaction` | chat bubble |
| Sessions | `/sessions` | stacked panels |
| Logs | `/logs` | document |
| Wiki | `/wiki` | open book |
| Setup | `/setup` | `Settings2` — rendered by `SetupNavCard`, not this file |

The four static tiles are inline SVG icons (`h-7 w-7`); Setup is composed from the
`SetupNavCard` component because it reads a measured state.

## Layout

`grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3` — one column on a phone, two on a tablet, three
across on a desktop. The comment in the source records the measurement behind three rather than
five: at five across each card was ~179px and the description collapsed into a narrow column.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `NavigationCard` | local component | The tile shell |
| `SetupNavCard` | local component | The fifth tile, with its readiness badge |

## Usage

```tsx
<NavigationCards />
```

Rendered by `pages/Dashboard.tsx`, directly after `ReadinessCard`.

## State

None — the static list is a constant; `SetupNavCard` owns its own fetch.

## Related

- [[atlas/ui/components/dashboard/NavigationCard|NavigationCard]] — the tile shell.
- [[atlas/ui/components/dashboard/SetupNavCard|SetupNavCard]] — the fifth tile.
