---
title: SetupNavCard
type: atlas-component
path: frontend/src/components/dashboard/SetupNavCard.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---

# SetupNavCard

The **Setup** tile in the Dashboard's Quick Navigation: the door to `/setup` plus the one measured
state, so a reader can see whether the install still needs them without opening the page.

## What it shows

- **`ready`** (badge-success) when `remaining` is 0, **`N left`** (badge-warning) otherwise — both
  read from `GET /api/v1/setup/readiness` via `readinessService.get()`, the same verdict
  `ReadinessCard` above the grid renders.
- **Nothing** when the verdict cannot be read — the `catch` sets `remaining` to `null`, and a null
  state renders no badge. A page that cannot measure says nothing rather than inventing a pass.

The fetch runs once on mount; nothing polls or refetches it.

It is composed as a plain `NavigationCard` with the optional `badge`, so the tile keeps the grid's
shape rather than introducing a second card style on the page. Title `Setup`, description
"Providers, keys, chat model and the system agent — what the install still needs.", icon `Settings2`.

The badge carries the DaisyUI `tooltip tooltip-top` classes with its `data-tip` copy ("Every setup
step is done." / "N setup step(s) still need you."), so the hint renders.

## Related

- [[atlas/ui/components/dashboard/NavigationCards|NavigationCards]] — the grid it joins.
- [[atlas/ui/components/dashboard/NavigationCard|NavigationCard]] — the shell, with `badge?`.
- [[atlas/ui/components/dashboard/ReadinessCard|ReadinessCard]] — the fuller verdict above the grid,
  reading the same endpoint.
