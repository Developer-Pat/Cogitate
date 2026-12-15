---
title: Frontend Overview
type: atlas-architecture
path: frontend/src
confidence: high
updated: 2026-12-04
verified: 2026-12-04
tags: [type/architecture, domain/atlas-ui]
---
# Frontend Overview

**Path**: `frontend/src`
**Type**: architecture (phase 4 deep-dive)

This document explains how the Cogitate frontend is put together: how the app boots,
how the component tree and route table are wired, how data flows from a user action
to the FastAPI backend and back, how state is distributed across the Zustand stores,
and where the module boundaries sit. It complements the per-file atlas entries in
`wiki/atlas/ui/{pages,components,hooks,services,stores}` — this page is the map, those
pages are the legend entries.

The frontend is a React 19 + TypeScript single-page application (Vite, Tailwind 4,
DaisyUI 5). Every route component is code-split with `React.lazy`, conversational/agent
state lives in Zustand stores (rather than React context), server data is cached with
TanStack Query, and real-time traffic uses Server-Sent Events for streaming, a
WebSocket for UI-state bridging, and a `BroadcastChannel` for cross-tab messages. The
entry point is `frontend/src/main.tsx`, and the whole tree hangs off
`frontend/src/App.tsx`.

Measured sizes: **46 page components** in `pages/`, **52 route entries** in
`config/routes.ts`, **44 hook modules**, **84 service modules** (plus tests), and
**16 Zustand store modules**.

## Bootstrap and entry

`frontend/src/main.tsx` is small by design:

1. Imports `./index.css`, then `App`.
2. Registers the `notifyBus` handlers — the apiClient's failure machinery fires through
   that leaf bus because the client sits at the bottom of the notification and logging
   stacks and can never import them; the handlers (notification store, frontend logger)
   are bound here, once, at boot.
3. Side-effect imports `./utils/autoLogging` (errors, navigation, performance into
   `frontendLoggingService`) and `./utils/cogitateDevTools` (`window.__cogitate__` for
   DevTools sessions).
4. `createRoot(...).render(<StrictMode><App /></StrictMode>)`.

Nothing else happens at module scope; all initialization is component-driven inside
`App.tsx`.

## Provider stack and application shell

`frontend/src/App.tsx` composes the app in a strict order (outermost first):

| Layer | File | Responsibility |
|---|---|---|
| `HelmetProvider` | `react-helmet-async` | Per-page document head (titles via `usePageTitle`, meta) |
| `QueryProvider` | `frontend/src/providers/QueryProvider.tsx` | TanStack Query client: 5 min staleTime, 10 min gcTime, retries skip 4xx |
| `Router` | `react-router-dom` | Client-side routing (`BrowserRouter`) |
| `GlobalTheme` | inline in `App.tsx` | Applies `data-theme` (light/dark) to `<html>`; source of truth is `useTheme` reading localStorage |
| `NavSearchHotkey` | inline in `App.tsx` | The keyboard entry into navigation search |
| `CognitiveHubProvider` | `frontend/src/providers/CognitiveHubProvider.tsx` | Boot component — **not** a React context provider; hydrates the hub store from persisted `cogitate-hub-storage`, starts/stops the offline retry processor |
| `Layout` | inline in `App.tsx` | Sidebar (hand-authored nav links) + main content shell; mounts `useUIStateBridge()` and the caret handoff (`claimPageFocus`) |
| `Suspense` | `react` | Fallback `PageLoader` while lazy route chunks load |
| `Routes` | `frontend/src/config/routes.ts` | Route table; every element is wrapped `RouteGuard` → `ErrorBoundary` → page |

Beside the routed content, inside the `CognitiveHubProvider` scope, render
`AppSyncBridge`, `ScrollToTop`, `FirstRunRedirect`, and three floating overlays:
`NotificationContainer` (toast stack backed by `notificationStore`), `HelpModal`
(`frontend/src/components/help/`), and `AgentPanel` (the ACP/Exa side panel,
`components/agentPanel/`).

The per-route `ErrorBoundary` sits **around** the routed element, not inside the page:
a throw from the page component itself (an updater in `setState`, a bad value on
mount) would otherwise unmount the whole app and leave a blank window.

### Component tree and route structure

```mermaid
flowchart TD
    main["main.tsx<br/>notifyBus + autoLogging + DevTools<br/>createRoot + StrictMode"]
    app["App.tsx — providers + shell + routes"]
    main --> app

    app --> helmet["HelmetProvider"]
    app --> query["QueryProvider — TanStack Query"]
    app --> router["Router (BrowserRouter)"]

    router --> gtheme["GlobalTheme — data-theme on html"]
    router --> hub["CognitiveHubProvider — boot hydration + offline retry"]
    router --> layout["Layout — sidebar + main"]

    hub --> sync["AppSyncBridge + ScrollToTop + FirstRunRedirect"]
    hub --> bridge["useUIStateBridge — WebSocket bridge (app lifetime)"]
    hub --> notif["NotificationContainer"]
    hub --> help["HelpModal"]
    hub --> panel["AgentPanel"]

    layout --> nav["Sidebar — inline NavLink menu"]
    layout --> content["main — Suspense + PageLoader"]
    content --> routes["Routes — config/routes.ts<br/>RouteGuard → ErrorBoundary → page"]

    routes --> core
    routes --> agents
    routes --> providers
    routes --> tools
    routes --> wf
    routes --> wiki["/wiki/*, /docs/* — WikiViewer"]
    routes --> nf["* — NotFound"]

    subgraph core["Core"]
        c1["/ — Dashboard"]
        c2["/logs · /history · /debugging"]
        c3["/settings · /system-configs · /notifications-config"]
        c4["/macros · /rag-index · /analytics · /messages"]
        c5["/images · /sounds · /speech · /skills · /local-services"]
        c6["/testing-dashboard · /trash · /components · /setup"]
    end

    subgraph agents["Agents"]
        a1["/agent-interaction — Chat"]
        a2["/exa — Exa chat"]
        a3["/agent-integration · /agent-profiles · /agents/templates"]
        a4["/cognitive-pipeline · /sessions"]
        a5["/teams · /teams/:teamId"]
    end

    subgraph providers["Providers"]
        p1["/provider-dashboard · /providers (redirect)"]
        p2["/providers/cloud · /providers/local · /providers/capabilities"]
        p3["/providers/:providerId/models — Model Browser"]
    end

    subgraph tools["Tools"]
        t1["/tools · /collections · /collections/:collectionId"]
        t2["/toolkits · /toolkits/:collectionId (+ /toolboxes, /tool-collections aliases)"]
    end

    subgraph wf["Workflows"]
        w1["/workflow-execution · /workflow-automation"]
        w2["/workflow-templates · /workflow-kinds"]
        w3["/workflow-products · /products/:path"]
    end
```

## Routing model

Routing is **data-driven**. `frontend/src/config/routes.ts` defines a
`RouteConfig[]` (52 entries) where every entry declares `path`, `component`, `title`,
`description`, optional `requiresAuth`, `icon`, and `breadcrumb`. `App.tsx` maps that
array straight into `<Route>` elements — there is no hand-written route tree to keep
in sync. The same array powers breadcrumb generation (`generateBreadcrumbs`),
navigation filtering (`getNavigationRoutes`, also the source `services/appNavigation.ts`
resolves "take me there" requests against), and the permission check
(`hasRoutePermission`).

Key mechanics:

- **Code splitting**: every page is imported via `React.lazy(...)`. The
  `Suspense`/`PageLoader` boundary means an individual route chunk only downloads
  when first visited.
- **Guarding**: each element renders inside `<RouteGuard route={route} ... />`
  (`frontend/src/components/RouteGuard`), which CONSULTS `requiresAuth` and
  `permissions` and refuses nothing today — there is no auth backend, so `App.tsx` passes a hardcoded
  `userPermissions = ['admin', 'config_manager', 'developer']` with
  `isAuthenticated = true`, values that satisfy every check on every route. The infrastructure is
  real and the values are the stub; it is not a security boundary.
- **Redirects and aliases**: `/providers` is a `<Navigate>` redirect to
  `/provider-dashboard`; `/toolboxes` and `/tool-collections/:collectionId` are legacy
  aliases of the `/toolkits` paths (both render `ToolCollectionDetail`).
- **Detail routes** carry URL params (`/teams/:teamId`, `/collections/:collectionId`,
  `/providers/:providerId/models`, `/products/:path`) resolved by the page via
  `useParams`.
- **Catch-alls**: `/wiki/*` and `/docs/*` both render the in-app wiki viewer
  (`WikiViewer.tsx`, the atlas itself); `*` renders `NotFound`.

The sidebar in `Layout` is a hand-authored `NavLink` menu in `App.tsx` — Dashboard,
then grouped links over the same feature areas (Agents, Providers, Tools, Workflows,
System). The menu and the route table are separate sources of truth (the menu is
static JSX), which is fine because routes are reachable by URL, by the nav-search
hotkey, and by `appNavigation` — which is generated from the route table.

## Page layer

All 46 pages live in `frontend/src/pages/` and follow one shape: they are route
components that (a) pull URL params, (b) compose feature components from
`components/features/<area>/`, and (c) delegate data work to hooks — they almost never
touch services or `fetch` directly. Representative examples:

- `AgentInteraction.tsx` — the chat page; composes `ChatInterface`,
  `SessionManager`, `AgentSelector`, `AgentListSelector`, `ResponseStream`,
  `ExaPromptFlyout` and `CognitiveTraceDebugOverlay` from
  `components/features/agentInteraction/`, driven by `useAgentInteraction` +
  `useTracePanel`, with `messageStore` / `promptHistoryStore` for unread counts and
  input history.
- `ProviderDashboard.tsx` / `LocalProviders.tsx` / `ProviderCapabilities.tsx` — the
  provider surfaces; hooks over `services/domains/providers/` (`providerConfigService`,
  `modelBrowserService`, `capabilitiesService`, `occupancyService`).
- `ExaChat.tsx` — the external-agent conversation page.
- `WorkflowExecution.tsx` — `useWorkflowExecution` and
  `components/features/workflowExecution/` (`WorkflowRunner`, `ProgressTracker`,
  `ResultViewer`).
- `TestingDashboard.tsx` — the run-starting/watching page (`useRunStream`,
  `useRunEstimator`).
- `SetupPage.tsx` — the install's first-run readiness screen (`FirstRunRedirect`
  sends a fresh install here).
- `WikiViewer.tsx` — renders the LLM wiki (this atlas) inside the app.

## Component organization

Feature components are grouped under `frontend/src/components/features/<area>/` — 13
areas: agentInteraction, agentTools, cognitive, collections, debugging, exa, providers,
rag, setup, testing, trash, workflowExecution, workflows. A feature area owns everything
that area renders — e.g. `features/agentInteraction/` holds the chat surface plus its
cognitive trace overlay and Exa prompt flyout.

Shared, area-agnostic pieces live outside `features/`:

- `components/ui/` — generic building blocks (`tables/DataTable`,
  `settings/SettingsForm`, `search/`, `Tooltip`, `PortalTooltip`, `ToggleSwitch`,
  `PageContainer`, `PageBanner`, `MarkdownText`, `BackendStatusIndicator`).
- `components/forms/` — `FormInput`, `FormSelect`, `FormCheckbox`.
- `components/help/` — `HelpModal`, `HelpButton`.
- `components/agentPanel/` — `AgentPanel`, `AskExaButton`.
- Top-level shell pieces — `NotificationContainer`, `RouteGuard`, `ErrorBoundary`,
  `PageLoader` (`components/Loading/`), `CacheBuster`, `BuildChangeBanner`, `FirstRunRedirect`,
  `BuildModeBadge`, `BuildModeSwitch`, plus the `dashboard/`, `history/`, `logs/`,
  `sessions/`, `settings/`, `Teams/`, `Tools/`, `AgentProfiles/` area folders that the
  pages import directly.

`ComponentGallery.tsx` (`/components`) renders the UI primitives side by side; five
Storybook stories cover the shell pieces.

Within `features/<area>/`, subdirectories are used for compound widgets
(`features/agentTools/ToolBrowser/`, `features/agentTools/AgentToolManager/`), and an
`index.ts` barrel re-exports the area's public surface.

## Hook layer

`frontend/src/hooks/` (44 modules) is the composition layer between components and the
service/store layers. Hooks are where UI events become service calls and where service
callbacks become state. They cluster into:

- **Chat & agent interaction** — `useAgentInteraction` (the chat page's one hook),
  `useChatStreaming` (thin React wrapper around `StreamingService`), `useAgentSelection`,
  `useSessionManagement`, `useChatPersistence`, `useTracePanel`.
- **Sync** — `useAgentSync`, `useSessionSync`, `useDomainSync`, `useCollectionSync`,
  `useMacroSync`, `useTeamSync` — the store↔backend reconciliation hooks.
- **Data fetching** — `useAgents`, `useLogs`, `useSystemInfo`, `useSystemHealth`,
  `useHistory`, `useUsage`, `useSettings`, `useProviderConfig`, `useDefaultProvider`,
  `useWorkflowTemplates`, `useWorkflowLists`, `useWorkflowExecution`,
  `useWorkflowValidation`, `useWorkflowAutomation`, `useWorkflowRetention`,
  `useSyncSchedule`, `useModeMacros`.
- **UI state & utilities** — `useTheme`, `useUIStateBridge`, `useNotifications`,
  `useNotifyBridge`, `usePageTitle`, `useDebounce`, `useLocalStorage`,
  `useRoutePermissions`, `useWorkflowToasts`, `useCancellingNotice`.
- **Run/test surfaces** — `useRunStream`, `useRunEstimator`.

The rule of thumb: a page picks a hook, the hook owns the wiring. `useChatStreaming`
is the canonical example — it wraps `StreamingService` callbacks (`onMessageComplete`,
`onCognitiveEvent`, `onStreamError`) into React state and forwards writes into
`streamStore` and the hub store.

## Service layer

`frontend/src/services/` (84 modules, plus tests) is the only layer that talks to the
outside world. It is organized as:

- **Root services** — cross-cutting infrastructure: `apiClient.ts` (the one HTTP
  client), `sseClient.ts` (reconnecting `EventSource` wrapper), `uiStateBridge.ts`
  (WebSocket client), `notifyBus.ts` (the leaf failure bus), `eventBus.ts` +
  `messagingFeed.ts` (the backend `/messaging` SSE feed), `outageGate.ts`,
  `frontendLoggingService.ts` + `logStoreInstance.ts` (structured logging and its ring
  buffer), `sessionSyncService.ts` (sessions/messages over HTTP + backend↔frontend
  format conversion), `offlineSyncQueue.ts` (retry processor for queued mutations),
  `externalAgentService.ts`, `agentService.ts`, `logsService.ts`, `ragService.ts`,
  `skillAssetService.ts`, `sttService.ts`, `ttsService.ts`, `userSettingsService.ts`,
  `readinessService.ts`, `workflowKindsService.ts`, `exaSocketPolicy.ts`, plus the
  navigation family: `appNavigation.ts` (name/path → target, generated from the route
  table), `navHistory.ts`, `focusContract.ts`.
- **`crossTab/`** — the `BroadcastChannel` channel: `crossTab.ts` (the wrapper; `notify` and
  `reload` messages), `navigationService.ts` (`nav`/`goto` move the current tab, `open`/`show`
  take a new tab), `crossTabNotifyReceiver.ts` (notifications from every tab land in this tab's
  message store, deduped by event id), `crossTabReloadReceiver.ts` (a mode switch's `reload`
  message reloads this tab once).
- **`domains/llm/`** — the chat pipeline: `chatService.ts`, `sessionService.ts`,
  `agentService.ts`, `imageService.ts`, `triggerService.ts`, `workflowService.ts`,
  `workflowListsService.ts`.
- **`domains/providers/`** — `providerConfigService.ts`, `defaultProviderService.ts`,
  `modelBrowserService.ts`, `capabilitiesService.ts`, `curatedModelsService.ts`,
  `occupancyService.ts`, `schedulerService.ts`, `usageService.ts`, `swapHandoff.ts`.
- **`domains/agents/`** — `agentRosterService.ts`.
- **`domains/system/`** — `healthService.ts`, `logsService.ts`, `lifecycleService.ts`,
  `modeService.ts` (the development/production bundle switch).
- **`domain/`** — the older flat directory, still the home of the chat stream
  orchestrator and its neighbours: `StreamingService.ts` (SSE token deltas +
  cognitive events), `SessionsService.ts`, `MessageService.ts`, `AgentService.ts`,
  `TraceService.ts`, `HistoryService.ts`, `TestingService.ts`, `TrashService.ts`,
  collections/teams/tools services, diagnostics/tracking services. New code lands under
  `domains/<area>/`.
- **`domains/shared/`** holds only an `__init__.py`; the one HTTP client is the root
  `apiClient.ts`.

**HTTP client.** `EnhancedApiClient` (`services/apiClient.ts`) wraps `fetch`: base URL
from `VITE_API_URL` (default `http://localhost:8000`), auth token from localStorage,
per-request timeout and retry counts, query-`params` support, and the outage machinery
(a 3rd-consecutive-failure "Backend Unavailable" toast + a recovery toast,
rate-limited, gated by `outageGate`). The failure edges fire through `notifyBus`: the
client can never import the notification store or the logger directly. Services call
`apiClient.get/post/...`; nothing else performs raw `fetch`.

## Data flow

The canonical path for any user-initiated, backend-backed action is
**page → hook → service → apiClient → FastAPI → (stream) → back up the same chain**,
with store writes fanning out to subscribed components. The chat message flow is the
richest example and exercises every layer:

1. `AgentInteraction` (page) renders `ChatInterface`, which calls `sendMessage()` from
   `useAgentInteraction`, which delegates to `useChatStreaming`.
2. `useChatStreaming` (`frontend/src/hooks/useChatStreaming.ts`) constructs a
   `StreamingService` (`services/domain/StreamingService.ts`) and calls
   `startStream(...)`, wiring callbacks for message completion, token updates, and
   cognitive events.
3. `StreamingService` POSTs to the backend through `apiClient`, then holds the
   resulting SSE connection open (via `sseClient`).
4. The FastAPI backend streams token deltas, tool events, and cognitive-pipeline
   events.
5. `StreamingService` parses events and invokes the hook callbacks;
   `onMessageComplete` persists the finished message via `sessionSyncService` and
   writes it into the stores.
6. `streamStore`'s `isStreaming` flag flips during the run, so `ResponseStream`
   and the streaming indicators re-render without the page orchestrating anything.

```mermaid
flowchart LR
    page["Page — AgentInteraction / ChatInterface"]
    hook["Hook — useAgentInteraction + useChatStreaming"]
    svc["Domain service — StreamingService"]
    api["apiClient — EnhancedApiClient"]
    backend["FastAPI backend"]
    sse["SSE stream"]
    store["Zustand — hub store + streamStore"]

    page -->|"sendMessage()"| hook
    hook -->|"startStream()"| svc
    svc -->|"POST chat endpoint"| api
    api -->|"fetch + retry + auth"| backend
    backend -->|"tokens + cognitive events"| sse
    sse -->|"onMessage / onCognitiveEvent"| svc
    svc -->|"callbacks"| hook
    hook -->|"store writes + local state"| store
    store -->|"re-render subscribed components"| page
```

Non-streaming pages follow the same shape with fewer hops: a hook (`useLogs`,
`useSystemInfo`, `useAgents`) calls its domain service, which calls `apiClient`;
TanStack Query caches the result keyed by query, and stores are only involved when the
result should be shared app-wide (e.g. the agent list lands in the hub store so every
page sees the same selection).

## State and stores

State lives in **16 Zustand modules** in `frontend/src/stores/` — 14 stores (the
composite hub plus 13 satellites) and two small preference stores
(`testingSavePreference`, `workflowToastPreference`). The centerpiece is
**`cognitiveHubStore.ts`, the composite root store**: it composes three slices via the
Zustand slices pattern and wraps them in `devtools` (dev only) + `persist`.

```mermaid
flowchart TD
    hub["useCognitiveHubStore — composite root<br/>create + devtools + persist"]

    hub --> agent["agentStore — agents, activeAgent, sessions, lifecycle"]
    hub --> stream["streamStore — streaming flags"]
    hub --> sq["syncQueueStore — offline pending messages"]
    hub --> scope["persistenceScope — local / session / none"]

    agent --> persist["persist middleware<br/>cogitate-hub-storage (scoped storage, JSON-wrapped)"]
    stream --> persist
    sq --> persist

    ui["uiStore — sidebar, theater mode"]
    settings["settingsStore — appearance, preferences"]
    notif["notificationStore — toasts"]
    notifCfg["notificationConfigStore — notification preferences"]
    msg["messageStore — the message center (cross-tab records)"]
    hist["promptHistoryStore — chat prompt history"]
    user["userStore — auth token, user"]
    system["systemStore — system metadata"]
    macros["macroSetsStore — macro sets"]
    profiles["agentProfilesStore — cognitive profiles"]

    bridge["useUIStateBridge — mirrors uiStore + settingsStore + hub into WebSocket"]
```

Design decisions worth knowing:

- **The hub store is the single source of truth for agent/session state.** It is a
  module-level singleton (not a React context), so it survives navigation.
- **Slices are files.** Each slice (`agentStore.ts`, `streamStore.ts`,
  `syncQueueStore.ts`) exports a `createXSlice(set, get, store)` factory plus its
  interface; `cognitiveHubStore.ts` only composes and configures persistence.
- **Scoped persistence.** A custom storage routes the persisted snapshot
  (`cogitate-hub-storage`) between `localStorage`, `sessionStorage`, or none, driven by
  `persistenceScope`; it is wrapped in `createJSONStorage` because zustand v5's persist
  hands the storage a serialized object. `partialize` persists agents, sessions,
  the active agent/session ids and objects, and the scope — sessions carry their
  messages for offline access.
- **Boot hydration.** `CognitiveHubProvider` reads `cogitate-hub-storage` once on
  mount, restores active agent/session, and starts the `offlineSyncQueue` retry
  processor.
- **Satellite stores** stay independent: UI chrome (`uiStore`, `settingsStore`,
  `notificationStore`, `notificationConfigStore`), identity (`userStore`), system meta
  (`systemStore`), and domain caches (`messageStore`, `promptHistoryStore`,
  `macroSetsStore`, `agentProfilesStore`). `stores/index.ts` re-exports the
  general-purpose ones.

## Real-time channels

Three independent channels exist:

- **SSE (server → client streaming)** — `sseClient.ts` wraps `EventSource` with
  reconnect/backoff; consumed by `StreamingService` (chat tokens + cognitive events),
  `useSSE`, `useRunStream`, the log tail, and `messagingFeed.ts` (the backend's
  `/messaging` event-bus feed). HTTP-based, one-way.
- **WebSocket (UI state bridge)** — `services/uiStateBridge.ts` + the
  `useUIStateBridge` hook maintain a two-way connection to the backend. The hook
  (mounted once in `Layout`) pushes route, sidebar collapse, theater mode, active
  agent/session, and theme on change (deduplicated against a previous snapshot, with a
  30 s ping keepalive), and handles **incoming navigation requests** from external
  agents/scripts by calling `navigate(route)`. Connection state feeds the sidebar
  status dot.
- **BroadcastChannel (tab ↔ tab)** — `services/crossTab/crossTab.ts` carries
  navigation requests and notification records between tabs of the same origin; the
  receiver is what makes one tab's errors visible in another tab's message center.

## Module boundaries

Dependency direction is strictly layered:

```
pages → components/features → hooks → services → apiClient → FastAPI backend
                          ↘          ↘
                           stores  (state, read/written by hooks and services)
```

- **`pages/`** import feature components and hooks only. They never import services,
  never call `fetch`, and never touch `apiClient`.
- **`components/features/<area>/`** import hooks, stores, and sibling/shared UI
  components. They render state; they don't own data access.
- **`hooks/`** are the adapter layer: they call services, subscribe to stores, and
  expose plain props/callbacks to components. Hooks are the only place allowed to
  couple service callbacks to React state.
- **`services/`** implement the domain logic and the only network access
  (`apiClient`, `sseClient`, `uiStateBridge`, `crossTab`). Services may read/write
  stores for cross-cutting concerns (notifications, user token) but never import
  components or hooks.
- **`stores/`** are leaf state containers: Zustand `create()` factories that import
  types, logging, and at most other stores/services. Nothing imports a page or
  component from a store.
- **`apiClient`** is the single HTTP choke point; the backend is only reachable
  through it (plus the SSE/WebSocket clients).

The one deliberate exception: `apiClient` imports `userStore` and `notificationStore`
to attach auth and surface backend-down toasts — infrastructure state crossing upward,
which is acceptable because those stores are pure state and the import is
one-directional.

```mermaid
flowchart TD
    p["pages/ — 46 route components"]
    c["components/features/area — feature UI + shared ui/, forms/, help/"]
    h["hooks/ — 44 composable hooks"]
    s["services/ — 84 modules + apiClient + sse/ws/crossTab clients"]
    st["stores/ — 16 Zustand modules"]
    api["apiClient — EnhancedApiClient"]
    be["FastAPI backend"]

    p --> c
    c --> h
    h --> s
    h --> st
    s --> st
    s --> api
    api --> be
```

## Key architectural patterns

1. **Data-driven routing** — one `routes.ts` array feeds `<Routes>`, breadcrumbs,
   navigation search and permission checks; pages are lazy-loaded
   behind a single `Suspense` boundary, each wrapped in a `RouteGuard` and a page-level
   `ErrorBoundary`.
2. **Composite root store** — three slice files composed into one persisted,
   devtools-enabled singleton; the hub store replaces React context for all
   agent/session state and survives navigation.
3. **Leaf-bus failures** — the HTTP client reports failures through `notifyBus`
   callbacks registered at boot, so the client never imports the UI that renders them.
4. **Two-tier state** — TanStack Query for server cache (5 min stale, retry skip on
   4xx), Zustand for shared UI/domain state, local state for ephemeral component
   concerns.
5. **One-way data flow** — pages render from hooks and stores; writes always flow
   down through services and back up as store updates or callbacks, which keeps the
   debugger overlay and trace tooling effective.
6. **Three real-time channels, one direction each** — SSE for server streaming, the
   WebSocket for bidirectional UI-state bridging (including remote navigation), the
   `BroadcastChannel` for cross-tab messages.
