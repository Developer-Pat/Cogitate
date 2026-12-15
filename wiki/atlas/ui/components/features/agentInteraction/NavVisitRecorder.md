---
title: NavVisitRecorder
type: atlas-component
path: frontend/src/components/features/agentInteraction/NavVisitRecorder.tsx
confidence: high
updated: 2026-12-14
verified: 2026-12-14
tags: [type/component, domain/atlas-ui, domain/navigation]
---
# NavVisitRecorder

**Path**: `frontend/src/components/features/agentInteraction/NavVisitRecorder.tsx`
**Last Updated**: 2026-12-14

## Purpose

The **shell's visit-stack recorder** — feeds the command box's Back / Next arrows
([[atlas/ui/services/navVisitStack|navVisitStack]]) from every in-place navigation. Mounted once
by `App.tsx` beside `NavSearchHotkey`; renders nothing (`return null`).

## Responsibilities

- **Reads the router's own action** (`useNavigationType()`): `POP` (browser back/forward) →
  `recordHistoryMove`, `REPLACE` → `recordReplacedVisit`, anything else (`PUSH`, the initial
  arrival) → `recordVisit`. A `popstate` listener's flag was tried and missed — the router
  re-renders the shell before the listener runs, so a browser back looked like a fresh visit.
- **Labels an entry at record time**: `visitLabel(to)` looks the path up in `appNavigation`'s
  destination map — an exact match (with query, so an alias like `/settings?tab=appearance` has
  its own label) first, then the bare pathname, else nothing (the path stays the tooltip's
  fallback).
- **Mounted once, never unmounted**: an arrival must be recorded wherever the navigation came
  from, including while the sidebar (and the box) is collapsed.
