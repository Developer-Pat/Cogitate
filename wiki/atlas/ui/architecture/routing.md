---
title: Routing & Route Permissions
type: atlas-architecture
path: frontend/src/App.tsx + hooks/useRoutePermissions.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/architecture, domain/atlas-ui]
---

# Routing & Route Permissions

**Path**: `frontend/src/App.tsx`, `frontend/src/config/routes.ts`, `frontend/src/components/RouteGuard/`, `frontend/src/hooks/useRoutePermissions.ts`
**Type**: architecture
**Last Updated**: 2026-12-07

## Purpose

Routing is a single, flat, data-driven route table. Every page is declared in `frontend/src/config/routes.ts`
as a `RouteConfig` (component + title + auth/permission metadata), and `App.tsx` maps that table straight into
React Router (`react-router-dom` v7, `<BrowserRouter>`), one `<Route>` per entry. Each element is wrapped in
`RouteGuard`, and then in a page-level `ErrorBoundary` so a page that throws on mount cannot unmount the shell.

The guard CONSULTS `requiresAuth` / `permissions` but refuses nothing today: `App.tsx` passes a constant
permission list and `isAuthenticated = true`, and there is no auth backend (see
[[atlas/ui/components/RouteGuard/RouteGuard|RouteGuard]]). The metadata is declarative, not enforced.

There is no nested-route layout tree: the shell (sidebar + main content) is a plain `Layout` rendered around the
`<Routes>` block, and every route is a flat sibling. Three concerns stay separate:

1. **Route table** (`config/routes.ts`) — what paths exist, which component renders, what access each requires.
2. **Shell & rendering** (`App.tsx`) — providers, layout, scroll restoration, global overlays, `routes.map()`.
3. **Enforcement** (`components/RouteGuard/` + `hooks/useRoutePermissions.ts`) — the guard wrapper and the
   programmatic permission helpers.

## App shell & provider stack

`App.tsx` composes the application in this nesting order (`<App />` mounts from `src/main.tsx`):

```
HelmetProvider              (react-helmet-async — per-page <title>/meta)
└─ QueryProvider            (react-query client)
   └─ Router                (BrowserRouter, react-router-dom v7)
      ├─ GlobalTheme        (theme class on <html>)
      ├─ NavSearchHotkey    (the app-wide Cmd/Ctrl+K: shell-mounted, because the
      │                      box it opens lives in the sidebar, which unmounts
      │                      while the rail is collapsed)
      └─ CognitiveHubProvider
         ├─ AppSyncBridge   (session, macro and cross-tab sync hooks; renders null)
         ├─ ScrollToTop     (window.scrollTo(0,0) on pathname change)
         ├─ FirstRunRedirect
         ├─ Layout          (sidebar + main content area)
         │  └─ Suspense (fallback: PageLoader)
         │     └─ Routes   (one <Route> per config/routes.ts entry)
         │        └─ RouteGuard → ErrorBoundary → <route.component />
         ├─ NotificationContainer  (global toast overlay)
         └─ HelpModal             (right-drawer wiki help overlay)
```

Two structural details matter for routing:

- **`Layout` owns the chrome.** It renders the fixed sidebar and the scrollable main area, and hosts
  `useUIStateBridge()` for the app's lifetime. The sidebar is a flexbox layout with inlined widths
  (`16rem` expanded, `5rem` collapsed), not a DaisyUI drawer — a drawer's CSS Grid + `@layer` cascade blocked
  the width overrides.
- **Global overlays live outside `<Routes>`.** `NotificationContainer` and `HelpModal` are mounted once, beside
  `Layout`, so they survive route changes. `HelpModal` is therefore not a route at all — see
  [The /help route](#the-help-route-context-sensitive-help).

## Route table

`App.tsx` iterates `routes.map()` and produces one flat `<Route>` per entry:

```tsx
{routes.map((route) => (
  <Route
    key={route.path}
    path={route.path}
    element={
      <RouteGuard route={route} userPermissions={userPermissions} isAuthenticated={isAuthenticated}>
        <ErrorBoundary>
          <route.component />
        </ErrorBoundary>
      </RouteGuard>
    }
  />
))}
```

The table holds **52 entries**: **37 backed by a lazy page bundle** (36 `lazy()` imports; `WikiViewer` serves
both `/docs/*` and `/wiki/*`), **10 eager page components**, and **5 redirect entries** (`/providers`,
`/provider-dashboard` and `/toolboxes` as inline `Navigate` components; `/toolboxes/:collectionId` and
`/tool-collections/:collectionId` through `ToolboxPathRedirect`, which keeps the id).

### Full route table

Sidebar labels are the link text, which differs from the page title; "(links)" marks a detail route reached by
in-page links only.

| Path | Component | Title | Auth | Permissions | Sidebar | Notes |
|------|-----------|-------|------|-------------|---------|-------|
| `/` | `Dashboard` (lazy) | Dashboard | yes | — | top-level | `exact: true` (a no-op in v7 ranking) |
| `/setup` | `SetupPage` (lazy) | Setup | yes | — | Utilities | first-run setup |
| `/logs` | `Logs` (lazy) | Logs | yes | — | System | |
| `/history` | `SystemHistory` (lazy) | History | yes | — | System | |
| `/rag-index` | `RagIndex` (lazy) | RAG Index | yes | — | System | |
| `/settings` | `Settings` (lazy) | Settings | yes | — | Configuration | |
| `/macros` | `Macros` (lazy) | Macros | yes | — | Configuration | |
| `/agents/templates` | `AgentTemplates` (lazy) | Agent Templates | yes | — | Agents (Templates) | |
| `/analytics` | `Analytics` (lazy) | Analytics | yes | — | System | |
| `/sessions` | `Sessions` (lazy) | Session Management | yes | — | Agents | |
| `/messages` | `Messages` (lazy) | Message Center | yes | — | System | |
| `/providers/:providerId/models` | `ProviderModelsBrowser` (lazy) | Browse Models | yes | — | (links) | detail route |
| `/workflow-templates` | `WorkflowTemplates` (lazy) | Workflows | yes | — | Workflows (Workflows) | configured workflow templates |
| `/providers` | inline `Navigate` | Providers | yes | — | (none) | redirect → `/providers/cloud`, `replace` |
| `/provider-dashboard` | inline `Navigate` | Provider Dashboard | yes | — | (none) | redirect → `/providers/cloud` (the A1 split) |
| `/providers/cloud` | `ProviderDashboard` (lazy) | Cloud Providers | yes | — | Configuration | |
| `/providers/local` | `LocalProviders` (lazy) | Local Providers | yes | — | Configuration | |
| `/providers/capabilities` | `ProviderCapabilities` (lazy) | Capabilities | yes | — | Configuration | |
| `/agent-interaction` | `Chat` → `pages/AgentInteraction` (lazy) | Agent Chat | yes | — | Agents | |
| `/exa` | `ExaChat` (lazy) | Exa Agent | yes | — | Agents | |
| `/agent-integration` | `AgentIntegration` (lazy) | Exa Config | yes | — | Agents | |
| `/workflow-execution` | `WorkflowExecution` (lazy) | Workflow Execution | yes | — | Workflows (Execution) | |
| `/workflow-automation` | `WorkflowAutomation` (eager) | Workflow Automation | yes | — | Workflows (Automation) | |
| `/workflow-products` | `WorkflowProducts` (eager) | Workflow Products | yes | — | Workflows (Products) | |
| `/products/:path` | `ProductViewer` (eager) | Report | yes | — | (links) | the report viewer |
| `/testing-dashboard` | `TestingDashboard` (lazy) | Testing Dashboard | yes | — | Development | |
| `/trash` | `TrashPage` (lazy) | Trash | yes | — | System | |
| `/components` | `ComponentGallery` (lazy) | Gallery | yes | — | Development | |
| `/debugging` | `Debugging` (lazy) | Debugging | yes | — | Development | |
| `/tools` | `ToolManagement` (lazy) | Tool Management | yes | — | Utilities | |
| `/collections` | `CollectionsManagement` (lazy) | Collections | yes | — | (links) | reachable via cross-links |
| `/collections/:collectionId` | `CollectionDetail` (lazy) | Collection Detail | yes | — | (links) | detail route |
| `/toolkits` | `ToolkitsManagement` (lazy) | Toolkits | yes | — | Utilities | |
| `/toolboxes` | inline `Navigate` | Toolboxes | yes | — | (none) | redirect → `/toolkits` (the pre-2026-09-04 path) |
| `/images` | `ImageManagement` (eager) | Image Management | yes | — | Assets | |
| `/skills` | `SkillsManagement` (eager) | Skills Management | yes | — | Assets | |
| `/notifications-config` | `NotificationsConfigPage` (eager) | Notifications | no | — | Configuration | declares `requiresAuth: false` |
| `/system-configs` | `SystemConfigsPage` (eager) | System Configs | yes | — | Configuration | |
| `/speech` | `SpeechPage` (eager) | Speech | no | — | Configuration | declares `requiresAuth: false` |
| `/local-services` | `LocalServicesPage` (lazy) | Local Services | no | — | Configuration | declares `requiresAuth: false` |
| `/sounds` | `SoundsManagement` (eager) | Sounds | yes | — | Assets | |
| `/workflow-kinds` | `WorkflowKinds` (eager) | Templates | yes | — | Workflows (Templates) | the workflow kinds |
| `/toolkits/:collectionId` | `ToolkitDetail` (lazy) | Toolkit Detail | yes | — | (links) | detail route |
| `/toolboxes/:collectionId` | `ToolboxPathRedirect` | Toolboxes | yes | — | (none) | redirect → `/toolkits/:id` |
| `/tool-collections/:collectionId` | `ToolboxPathRedirect` | Tool Collections | yes | — | (none) | redirect → `/toolkits/:id` |
| `/teams` | `TeamsManagement` (lazy) | Collectives | yes | — | Agents (Collectives) | |
| `/teams/:teamId` | `TeamDetail` (lazy) | Collective Detail | yes | — | (links) | detail route |
| `/docs/*` | `WikiViewer` (lazy) | Application Atlas | no | — | (links) | public, splat — the UI atlas pages |
| `/cognitive-pipeline` | `CognitivePipeline` (lazy) | Cognitive Pipeline | yes | `admin`, `config_manager`, `developer` | Configuration (Pipeline Config) | the only permission-gated route |
| `/agent-profiles` | `AgentProfiles` (lazy) | Agent Profiles | yes | — | Agents | |
| `/wiki/*` | `WikiViewer` (lazy) | Wiki | no | — | top-level (bottom link) | public, splat |
| `*` | `NotFound` (lazy) | Not Found | no | — | (none) | public catch-all |

## Navigation

### Sidebar mapping

The sidebar is **hard-coded inside `Layout`** — it is not generated from the route table. A top-level
`Dashboard` link sits above the groups, a `Wiki` link at the bottom; the groups are collapsible `<details>`
sections (`Agents` and `Workflows` open by default), rendered only while the rail is expanded.

| Sidebar section | Links |
|-----------------|-------|
| (top-level) | `/` Dashboard; `/wiki` Wiki (bottom) |
| **Agents** | `/agent-interaction` Agent Chat · `/agent-profiles` Agent Profiles · `/teams` Collectives · `/exa` Exa Agent · `/agent-integration` Exa Config · `/sessions` Sessions · `/agents/templates` Templates |
| **Workflows** | `/workflow-automation` Automation · `/workflow-execution` Execution · `/workflow-products` Products · `/workflow-templates` Workflows · `/workflow-kinds` Templates |
| **Configuration** | `/macros` Macros · `/notifications-config` Notifications · `/cognitive-pipeline` Pipeline Config · `/providers/cloud` Cloud Providers · `/providers/local` Local Providers · `/providers/capabilities` Capabilities · `/settings` Settings · `/speech` Speech · `/local-services` Local Services · `/system-configs` System Configs |
| **Utilities** | `/setup` Setup · `/tools` Tool Management · `/toolkits` Toolkits |
| **Assets** | `/images` Images · `/skills` Skills · `/sounds` Sounds |
| **Development** | `/components` Gallery · `/debugging` Debugging · `/testing-dashboard` Testing Dashboard |
| **System** | `/analytics` Analytics · `/messages` Messages · `/history` History · `/logs` Logs · `/rag-index` RAG Index · `/trash` Trash |

Active-state detection is exact equality (`location.pathname === path`) for every link except the Wiki link,
which also accepts `startsWith('/wiki')` so wiki subpages stay highlighted. `/docs/*` (the UI atlas) is NOT in
the sidebar; it is reached by in-page links.

Routes deliberately absent from the sidebar are reached through in-page links or redirects: `/providers`,
`/provider-dashboard`, `/providers/:providerId/models`, `/collections`, `/collections/:collectionId`,
`/teams/:teamId`, `/toolkits/:collectionId`, `/products/:path`, `/docs/*`, and the three legacy `/toolboxes*` /
`/tool-collections/:collectionId` redirects.

### Sidebar layout behavior

- Widths: `16rem` expanded (`w-64`), `5rem` collapsed (`w-20`), inlined on the `<aside>`.
- Mobile: the sidebar is `fixed` and translated off-canvas when collapsed; a `lg:hidden` backdrop closes it on
  tap; a hamburger in the main column toggles it.
- Collapsing while the caret is inside the panel moves focus to the control that brings it back (the rail's
  chevron on a wide screen, the hamburger on a narrow one).
- State lives in `uiStore` (`sidebarCollapsed`, `toggleSidebar`), so collapse survives remounts.

### Route awareness beyond the sidebar

- **Scroll restoration**: `ScrollToTop` watches `useLocation().pathname` and resets `window.scrollTo(0, 0)`.
- **WebSocket-driven navigation**: `useUIStateBridge()` (hosted in `Layout`) pushes `current_route` to the
  backend on every pathname change and subscribes to incoming navigation requests through
  `uiStateBridge.onNavigation(...)`, which calls `useNavigate()` — external agents and scripts can drive the UI.
- **Breadcrumbs**: `generateBreadcrumbs(currentPath)` in `config/routes.ts` accumulates path segments and looks
  each up with `getRouteByPath` (literal match). Parameterized detail routes (`/teams/:teamId`,
  `/collections/:collectionId`, …) never produce a leaf crumb — only their static parent does. It has no
  production call sites.
- **Route helpers**: `getNavigationRoutes()` has one consumer — `services/appNavigation.ts`'s `pageMap()`, the
  nav command's page list (it drops splat and parameterized paths). `getPublicRoutes` and `getProtectedRoutes`
  have no production call sites.

## Route permissions

### Permission model

Every `RouteConfig` can declare two access fields:

```typescript
interface RouteConfig {
  path: string;
  component: React.ComponentType;
  title: string;
  description?: string;
  requiresAuth?: boolean;   // undefined is falsy → treated as public by RouteGuard and the hook
  permissions?: string[];   // roles required; any-of match
  icon?: string;
  breadcrumb?: string;
  exact?: boolean;
}
```

One route declares `permissions`: `/cognitive-pipeline` → `['admin', 'config_manager', 'developer']`. Every
other page sets `requiresAuth: true` with no permission list. Six entries set `requiresAuth: false`:
`/notifications-config`, `/speech`, `/local-services`, `/docs/*`, `/wiki/*` and the `*` catch-all.

The current "user" is hard-coded in `App()`:

```tsx
// THE GUARD IS A STUB — both constants satisfy every check it makes on every route.
const userPermissions = ['admin', 'config_manager', 'developer'];
const isAuthenticated = true;
```

Because the default permission set contains every permission any route demands, the gated route is reachable in
practice: the wiring is in place, but no identity or session layer feeds it. Enforcement, when it exists, is
client-side only — the backend is the authority for server-side checks.

### RouteGuard (declarative enforcement)

`frontend/src/components/RouteGuard/index.tsx` wraps every routed element. Its logic:

1. If `route.requiresAuth && !isAuthenticated` → `<Navigate to="/" state={{ from: location }} replace />`.
2. If `route.permissions` is non-empty and none of its entries appear in `userPermissions` → the caller's
   `fallback` prop, or a built-in **Access Denied** screen (warning icon, heading, the required list, a
   "Go Back" button calling `window.history.back()`).
3. Otherwise render `children`.

The permission check is **any-of** (OR):

```typescript
route.permissions.some(permission => userPermissions.includes(permission));
```

### hasRoutePermission helper

`config/routes.ts` exports the same predicate the hook uses:

```typescript
export const hasRoutePermission = (route: RouteConfig, userPermissions: string[] = []): boolean => {
  if (!route.permissions || route.permissions.length === 0) {
    return true; // no permission list → open to any authenticated user
  }
  return route.permissions.some(permission => userPermissions.includes(permission));
};
```

### useRoutePermissions hook (programmatic API)

`frontend/src/hooks/useRoutePermissions.ts` provides the programmatic view of the same policy:

```typescript
const {
  accessibleRoutes,   // routes filtered by auth + permissions (the splat route excluded)
  navigationRoutes,   // alias of accessibleRoutes
  canAccessRoute,     // (path: string) => boolean — literal lookup + checks
  hasRoutePermission, // predicate re-exported from config/routes
} = useRoutePermissions({ userPermissions = [], isAuthenticated = true });
```

- `canAccessRoute(path)` resolves via `getRouteByPath` (literal match), so it answers `/teams` but not
  `/teams/123`; parameterized paths need the route pattern itself.
- The hook has **no component consumers** — its only usage is `hooks/__tests__/useRoutePermissions.test.ts`.
  The sidebar is static, not derived from `navigationRoutes`.
- `isAuthenticated` defaults to `true` in both the hook and `RouteGuard`, matching the no-auth state.

### Guard flow

```mermaid
flowchart TD
  A["Navigation: sidebar link, in-page link, address bar, or WS bridge navigate"] --> B["React Router matches the pathname"]
  B --> C{"Concrete route matched?"}
  C -- No --> Z["'*' — NotFound"]
  C -- Yes --> D["RouteGuard"]
  D --> E{"requiresAuth AND NOT isAuthenticated?"}
  E -- Yes --> F["Navigate to '/' with state.from, replace"]
  E -- No --> G{"permissions declared?"}
  G -- No --> H["ErrorBoundary → page component"]
  G -- Yes --> I{"userPermissions intersects permissions?"}
  I -- Yes --> H
  I -- No --> J["Access Denied screen or the caller's fallback"]
```

### NavigationGuard (unsaved-changes guard)

`frontend/src/components/RouteGuard/NavigationGuard.tsx` is a sibling utility, not part of the permission flow:
when `when` is true it intercepts `beforeunload` and `popstate` to warn about unsaved changes. It has no
production consumers — only its own unit tests.

## Lazy loading

36 page components are code-split with `React.lazy`; `App.tsx` wraps the whole `<Routes>` block in a single
`<Suspense fallback={<PageLoader />}>`, so a chunk still in flight renders the shared loader instead of a blank
screen.

**Ten pages are NOT lazy.** `config/routes.ts` imports them eagerly at the bottom of the file —
`WorkflowAutomation`, `WorkflowProducts`, `ProductViewer`, `ImageManagement`, `SkillsManagement`,
`SoundsManagement`, `SystemConfigsPage`, `SpeechPage`, `NotificationsConfigPage` and `WorkflowKinds` — so they
ship in the main bundle instead of their own chunks. Every other page follows the lazy convention; these ten are
the exception, and any of them being rendered is the moment its weight was already paid.

Non-lazy by design: the three inline `Navigate` redirects (no bundle, instant redirect) and
`ToolboxPathRedirect`.

## Unknown / 404 handling

The final entry is the catch-all:

```typescript
{
  path: '*',
  component: NotFound,
  title: 'Not Found',
  requiresAuth: false,
}
```

Any unmatched pathname falls through to `*` and renders `pages/NotFound.tsx`, public so 404s render even for
unauthenticated visitors. `NotFound` is lazy-loaded, so it appears under the `PageLoader` on first visit.

Splat precedence: `/wiki/*` and `/docs/*` win for everything under those prefixes (ranked by specificity, not
declaration order, in v7), and anything else unmatched goes to `*`. There is no pathless metadata entry in the
table any more — `/docs/*` carries the "Application Atlas" title.

## The /help route (context-sensitive help)

There is **no `/help` frontend route** — the feature lives in the globally mounted `HelpModal` overlay
(`components/help/HelpModal.tsx`). The "help route" seen in logs and API calls is the **backend wiki endpoint**
`/api/v1/wiki/help?context=<slug>`, not a client route.

1. Pages embed `<HelpButton context="...">` (e.g. `Dashboard`, `Logs`, `Settings`, `Sessions`, `Sounds`). On
   click it dispatches `window.dispatchEvent(new CustomEvent('open-help-modal', { detail: { context } }))`.
2. `HelpModal` (mounted once in `App.tsx`, outside `<Routes>`) listens for the event, opens a right drawer, and
   fetches `/api/v1/wiki/help?context=<context>` — the backend matches the context against the `category`
   frontmatter of `wiki/help/*.md` and returns every page in that category, ordered.
3. The modal renders the first page (Markdown + Mermaid), a categorized index built from the `/api/v1/wiki`
   tree, related pages of the same category, and a back stack (Backspace / Alt+Left supported).

Because the modal is mounted beside `Layout`, it survives route changes and needs no route entry. The wiki
itself is two real routes: `/wiki/*` (the wiki proper) and `/docs/*` (the UI atlas), both rendering
`pages/WikiViewer.tsx` and both public.

## Conventions

- **One flat, data-driven route table.** Add a page by adding a `RouteConfig` in `config/routes.ts`; `App.tsx`
  picks it up automatically. No nested routes, no per-page `<Route>` declarations.
- **New pages are lazy.** `React.lazy(() => import(...))`; the single `Suspense` in `App.tsx` provides the
  fallback. Ten pages predate the rule and still import eagerly (see [Lazy loading](#lazy-loading)).
- **`requiresAuth: true` by default for real pages.** `permissions` is an any-of role list; omit it for
  any-authenticated-user access.
- **Guard, don't pre-filter.** Access is enforced by wrapping each routed element in `RouteGuard` at render
  time — today the guard is inert because `App.tsx` passes constants that satisfy it. The sidebar is static, so
  a restricted route can still be linked.
- **Redirects are routes.** `/providers` and `/provider-dashboard` are inline `<Navigate>` entries; the
  `/toolboxes` paths are `Navigate` / `ToolboxPathRedirect` entries pointing at `/toolkits`.
- **Breadcrumbs use literal matching.** `getRouteByPath` compares exact strings, so parameterized detail routes
  never produce leaf crumbs.
- **Auth is stubbed by design.** `isAuthenticated = true` and the full permission list are hard-coded pending a
  real auth system; `RouteGuard` and `useRoutePermissions` default `isAuthenticated` to `true` to match.
- **Don't put overlays in the route table.** Chrome that must survive navigation (`NotificationContainer`,
  `HelpModal`) is mounted beside `Layout`, outside `<Routes>`.

## Related

- `frontend/src/config/routes.ts` — route table, `RouteConfig` type, helpers (`getRouteByPath`,
  `hasRoutePermission`, `generateBreadcrumbs`, `getNavigationRoutes`, …)
- `frontend/src/App.tsx` — shell, `Layout` (sidebar), `routes.map()` rendering
- `frontend/src/components/RouteGuard/index.tsx` — `RouteGuard` — atlas: `wiki/atlas/ui/components/RouteGuard/index.md`
- `frontend/src/components/RouteGuard/NavigationGuard.tsx` — unsaved-changes guard — atlas:
  `wiki/atlas/ui/components/RouteGuard/NavigationGuard.md`
- `frontend/src/hooks/useRoutePermissions.ts` — programmatic permission API — atlas:
  `wiki/atlas/ui/hooks/useRoutePermissions.md`
- `frontend/src/hooks/useUIStateBridge.ts` — WebSocket route push + incoming navigation — atlas:
  `wiki/atlas/ui/hooks/useUIStateBridge.md`
- `frontend/src/services/appNavigation.ts` — the nav command's page map over `getNavigationRoutes()`
- `frontend/src/components/help/HelpModal.tsx`, `HelpButton.tsx` — help overlay and event dispatch
- `frontend/src/pages/NotFound.tsx` — 404 page — atlas: `wiki/atlas/ui/pages/NotFound.md`
- `frontend/src/pages/WikiViewer.tsx` — `/wiki/*` and `/docs/*` viewer — atlas: `wiki/atlas/ui/pages/WikiViewer.md`
- `frontend/src/stores/uiStore.ts` — sidebar collapse state — atlas: `wiki/atlas/ui/stores/uiStore.md`
