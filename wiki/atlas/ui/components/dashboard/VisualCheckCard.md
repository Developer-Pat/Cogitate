---
title: VisualCheckCard
type: atlas-component
path: frontend/src/components/dashboard/VisualCheckCard.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---

# VisualCheckCard

**Path**: `frontend/src/components/dashboard/VisualCheckCard.tsx`

## Purpose

A static spot-check list for the human eye: the pages whose look the token-vocabulary work changed,
each a link plus a one-line note saying what to look at there. No props, no fetch, no state — the
`CHECK_PAGES` constant is the whole card.

## What it renders

The header is "Visual Check Links" with an info tip (inline `tooltip tooltip-top` + `data-tip`). The
eight rows are `name → to → note`:

| Page | Route | What to check |
|---|---|---|
| Component Gallery | `/components` | the whole vocabulary — controls, badges, text roles, theme palette |
| Agent Profiles | `/agent-profiles` | the depth chip as the info-blue outline for every depth value |
| Workflow Automation | `/workflow-automation` | the Inactive pill at the dimmest disabled tier; row metadata as readout |
| Provider Dashboard | `/provider-dashboard` | status dots and pills on the semantic tokens; readout stats |
| Image Management | `/images` | metadata readouts (counts, sizes) on the readout tier |
| Collections | `/collections` | selection rings and the icon-picker's selected state |
| Sounds | `/sounds` | size readouts on the readout tier |
| Workflow Templates | `/workflow-templates` | focus rings on `ring-primary`, tokenized card chrome |

Each row is a `Link` (`link link-primary link-hover`, `shrink-0`) followed by the note
(`text-xs text-readout truncate`), so a long note clips rather than wrapping the row.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `Link` | react-router-dom | The eight destinations |

## Consumers

- [[atlas/ui/pages/Dashboard|Dashboard]] — rendered in the page's lower grid.

## Related

- [[atlas/ui/pages/ComponentGallery|Component Gallery]] — the first check page, and the reference for
  the token vocabulary.
- [[atlas/ui/components/dashboard/Dashboard Index|Components — dashboard]] — the area index.
