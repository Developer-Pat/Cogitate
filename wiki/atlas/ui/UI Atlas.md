---
title: UI Atlas
type: atlas-index
path: frontend/src + backend/app
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/index, domain/atlas-ui]
---

# UI Atlas — Developer Documentation

The UI Atlas is the developer-facing documentation for the Cogitate
frontend: the pages, components, hooks, services, and stores that
make up the application, plus architecture notes on how they fit
together. The section links below show each area and its pages.

## Sections

- **[[atlas/ui/pages|Pages]]** (46) — top-level page components (Agent Interaction, ExaChat, Dashboard, Logs, ...)
- **[[atlas/ui/components|Components]]** (175) — reusable components by feature area
- **[[atlas/ui/hooks|Hooks]]** (33) — custom React hooks
- **[[atlas/ui/services|Services]]** (59) — API and domain services
- **[[atlas/ui/stores|Stores]]** (14) — Zustand stores
- **[[atlas/ui/architecture|Architecture]]** (8) — deep-dive architecture docs with Mermaid diagrams

Counts are atlas documents, measured from this tree; the source tree itself holds
46 pages, 44 hooks, 84 service modules and 16 Zustand modules.

## How to read this atlas

1. **Start with the architecture docs** — [[atlas/ui/architecture/frontend-overview|Frontend Overview]]
   gives the component tree and data flow; [[atlas/ui/architecture/api-layers|Backend API Layers]]
   maps the 64 aggregated routers and the 518 `/api/v1` routes.
2. **Drill into pages** — each page doc shows what the page composes.
3. **Follow the layers** — page → component → hook → service → store →
   apiClient → backend. Each doc links its consumers/dependencies.
4. **Check the index pages** — every atlas directory with more than a handful of
   docs has one (drill down, don't wade).

## Conventions

- Frontmatter: `title`, `type` (`atlas-page` / `atlas-component` /
  `atlas-hook` / `atlas-service` / `atlas-store` / `atlas-architecture` /
  `atlas-index`), `path` (real **code** path — never a `wiki/` path),
  `confidence`, `updated`, and `verified` once the page has been walked against
  the code
- All docs reference **real files and endpoints** — verified by the
  gate checks (no references to removed features)
- Wikilinks are wiki-root-relative: `[[atlas/ui/pages/Dashboard]]`
- Mermaid diagrams render in the wiki viewer
- Removed/obsolete code is documented as **removal records** (title
  marked REMOVED, path notes deletion)

## Maintenance

- **Gate check**: `scripts/core/check_atlas_validation.py` verifies frontmatter, stale names
  (removal records exempt), wikilink resolution, codebase sync, `path:` kind and subject,
  mermaid fence balance, and `verified:`. It runs in the sweep and in the flat-tree gates.
- **The corpus contract**: [[dev-notes/wiki-corpus|the wiki corpus]] — five readers, the
  field table, the `path:` rule, gate vs census, the batch flow.
- Rebuild on demand (periodic/on-demand, not per-session)

## Coverage

The atlas is complete for pages (46 of 46 page components) and covers the component
tree by feature area. Two sections are thinner than their source trees, and that is
the remaining index work:

- **Hooks** — 33 docs for 44 hook modules.
- **Services** — 59 docs for 84 modules; the root services added by the cross-tab,
  bus and navigation work (`notifyBus`, `eventBus`, `messagingFeed`, `crossTab/`,
  `outageGate`, `exaSocketPolicy`, `focusContract`, `readinessService`,
  `skillAssetService`, `sttService`, `ttsService`, `workflowKindsService`) have no
  page yet.

Stores: the 14 section docs cover the 14 stores; the two preference modules
(`testingSavePreference`, `workflowToastPreference`) are not documented as stores.
