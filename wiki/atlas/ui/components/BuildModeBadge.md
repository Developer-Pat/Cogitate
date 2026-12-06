---
title: BuildModeBadge
type: atlas-component
path: frontend/src/components/BuildModeBadge.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# BuildModeBadge

**Path**: `frontend/src/components/BuildModeBadge.tsx`

## Purpose

A one-word badge in the Dashboard header naming which build is being served — `DEV` or `PROD`.
The two builds are otherwise nearly behaviourally identical — `import.meta.env.DEV` gates five Zustand
`devtools` bridges (user, agent-profiles, system, cognitive-hub, settings), the React Query devtools
panel, the ErrorBoundary's DEV-only error block, and the two build-mode components themselves — yet
production is dramatically faster — measured during a stream at ~6× less non-idle main-thread work,
41 long tasks down to 2. The badge is what tells a reader which one they are looking at.

**It reports the BUILD, not the host.** `import.meta.env.DEV` is substituted by Vite at build time,
so the badge cannot drift from what was compiled. `DEV` is `badge-warning` and `PROD` is
`badge-success`: the slower build reads as the anomaly, a deployment as the quiet default.

## Props

None — the component reads the build flag itself.

## Exports

| Export | Type | Purpose |
|---|---|---|
| `BuildModeBadge` | Component | The badge; also the default export |

The label and tooltip text come from `buildModeInfo(isDev)` in `frontend/src/utils/buildMode.ts`,
split out so both branches are testable without stubbing `import.meta.env`.

## What it renders

A `Tooltip` (position `bottom`) around `<span className="badge badge-xs badge-outline font-mono">`
carrying `DEV` or `PROD`.

## Usage

```tsx
import BuildModeBadge from '../components/BuildModeBadge'

<BuildModeBadge />
```

## Related

- [[atlas/ui/components/BuildModeSwitch|BuildModeSwitch]] — the control that changes the mode the
  badge reports.
- `pages/Dashboard.tsx` — the only consumer.
