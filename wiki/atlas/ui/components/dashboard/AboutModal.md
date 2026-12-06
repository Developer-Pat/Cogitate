---
title: AboutModal
type: atlas-component
path: frontend/src/components/dashboard/AboutModal.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---

# AboutModal

**Path**: `frontend/src/components/dashboard/AboutModal.tsx`

## Purpose

The app's about box, opened by the Dashboard's logo: the mark, the name and tagline, the build's
version and licence, and the four wallpapers that ship with the app.

## Props

```typescript
interface AboutModalProps {
  version: string      // the build's version, read by the page (the header shows the same string)
  onClose: () => void  // Escape, the ✕, the backdrop, or the shared shell's close routing
}
```

## What it renders

- **Identity row** — `/cogito-logo.svg` at `h-12 w-12`, "Cogitate™", the tagline "Training the AI
  mind by narrowing it.", and `v{version} · GPL-2.0` in mono readout, with the ✕ (`aria-label="Close"`)
  at the row's end.
- **Wallpapers** — four 2560×1600 renders served from `frontend/public/wallpapers/`
  (`emblem-slate`, `emblem-glow`, `emblem-pendant`, `emblem-night`), in a two-column grid. Each is an
  `<a target="_blank" rel="noreferrer">` around the image and its name, so a wallpaper opens full size
  in a new tab; images load lazily.
- A file dropped into `frontend/public/wallpapers/` needs no build step, but it does need an entry in
  the `WALLPAPERS` constant to appear.

## Shell and tips

The box renders through the shared [[atlas/ui/components/ui/Modal|Modal]] shell at
`--dialog-width-lg` (800px), so Escape, focus containment, the backdrop and the dialog role are the
shell's. Every tip — the ✕ and all four wallpapers — is a `PortalTooltip`: the shell's panel is a
scroll container, where a DaisyUI bubble is either clipped or widens the panel's `scrollWidth`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `Modal` | component (`@/components/ui/Modal`) | The house modal shell, `lg` |
| `PortalTooltip` | component (`@/components/ui/PortalTooltip`) | The five tips |
| `/wallpapers/*.webp`, `/cogito-logo.svg` | static assets | Images served from `frontend/public/` |

## Consumers

- [[atlas/ui/pages/Dashboard|Dashboard]] — mounted while the page's About state is open, its only door
  being the Dashboard logo.

## Related

- [[atlas/ui/components/dashboard/Dashboard Index|Components — dashboard]] — the area index.
