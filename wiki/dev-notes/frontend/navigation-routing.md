---
title: Navigation & Routing
type: atlas-devnote
category: frontend
order: 5
confidence: high
updated: 2026-12-04
verified: 2026-12-04
tags: [type/dev-notes, domain/frontend]
---

# Navigation & Routing

React Router over a **data-driven** table: `frontend/src/config/routes.ts` declares 52 `RouteConfig`
entries (`path`, lazy `component`, `title`, `description`, `requiresAuth`, `icon`, `breadcrumb`) and
`App.tsx` maps the array straight into `<Route>` elements. The same array feeds breadcrumbs, the
navigation search and the permission check — there is no second route list to keep in step.

## Route groups

- **Core** — `/` (Dashboard), `/setup`, `/logs`, `/history`, `/debugging`, `/testing-dashboard`,
  `/trash`, `/components`, `/rag-index`, `/analytics`, `/messages`, `/images`, `/sounds`, `/speech`,
  `/skills`, `/local-services`, `/system-configs`, `/notifications-config`
- **Agents** — `/agent-interaction`, `/exa`, `/agent-integration`, `/agent-profiles`,
  `/agents/templates`, `/cognitive-pipeline`, `/sessions`, `/teams`, `/teams/:teamId`
- **Providers** — `/provider-dashboard`, `/providers` (a `<Navigate>` to it), `/providers/cloud`,
  `/providers/local`, `/providers/capabilities`, `/providers/:providerId/models`
- **Tools** — `/tools`, `/collections`, `/collections/:collectionId`, `/toolkits`,
  `/toolkits/:collectionId` (`/toolboxes` and `/tool-collections/:collectionId` are legacy aliases)
- **Workflows** — `/workflow-execution`, `/workflow-automation`, `/workflow-templates`,
  `/workflow-kinds`, `/workflow-products`, `/products/:path`
- **Wiki** — `/wiki/*` and `/docs/*` both render `WikiViewer`

`RouteGuard` consults `requiresAuth`/`permissions`; there is no auth backend yet, so `App.tsx` passes a
hardcoded permission stub that satisfies every check — the guard is wired and inert. Each route element sits
inside a page-level `ErrorBoundary`.

## Sidebar

The sidebar is **hand-authored JSX in `App.tsx`** — one `NavLink` per destination — not rendered from
`routes.ts`. The two lists are separate sources of truth, and `services/appNavigation.ts` (which IS
generated from the route table) is what answers "take me there" requests.

Its **CONFIGURATION** group is the app's config home: Macros, Notifications Config, Pipeline Config,
Providers (Cloud · Local · Capabilities), Settings, Speech, Local Services, System Configs, Setup.

## Navigations

- **Message buttons** (the AgentInteraction and ExaChat headers) open their destination in a **new tab**
  through `services/crossTab/navigationService.ts` (`window.open` under a stable window name, so asking
  twice focuses the tab instead of stacking a duplicate).
- **The command box** uses the same two landings: `open`/`show` take a new tab; `nav`/`goto` move the
  current page in place. Its page map is generated from the route table.
- **In-place, backend-driven** — a `navigation_request` over the UI-state bridge navigates the current
  tab (see [[dev-notes/frontend/tab-services|Tab Services]] and
  [[dev-notes/frontend/command-box|The Command Box]]).

## Wiki viewer

`/wiki/{path}` fetches `/api/v1/wiki/{path}` from the wiki API, renders Markdown with resolved
wikilinks, and shows a breadcrumb trail built from the path segments; a directory path falls back to
that directory's index page.
