---
title: State Management
type: atlas-architecture
path: frontend/src/stores + hooks/useUIStateBridge.ts
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/architecture, domain/atlas-ui]
---

# State Management

**Scope**: `frontend/src/stores/` (17 files — 13 stores, 3 hub slices, `types.ts`) +
`frontend/src/hooks/useUIStateBridge.ts`
**Stack**: React 19 + TypeScript, [Zustand](https://github.com/pmndrs/zustand) with `devtools` and `persist` middleware

## Overview

The frontend uses **Zustand exclusively** for global/client state — there is no Redux, no MobX, and no React Context provider for state distribution. All stores are **module-level singletons** created with `create()` at import time, which means they survive navigation: a store is not mounted in the React tree and is never unmounted when a page changes.

The architecture separates state into two tiers:

1. **The composite root** — `cognitiveHubStore.ts` composes three focused slice modules (`agentStore`, `streamStore`, `syncQueueStore`) into one store, and wraps the result in `devtools` + `persist`. It is the single source of truth for AI-context state: agent list/selection, chat sessions, streaming flags, and the offline sync queue.
2. **Standalone stores** — twelve stores, each owning one domain (UI chrome, notifications and their preferences, settings, system health, user identity, the message queue, prompt history, agent-profile page state, macro sets, and two persisted preferences). They do not compose anything and generally do not read from the hub.

A third mechanism, the **`useUIStateBridge` hook**, does not introduce a store: it *reads* from existing stores (`uiStore`, `cognitiveHubStore`, `settingsStore`) plus `useLocation`, and pushes a derived snapshot to the backend over a WebSocket. It is the boundary between React state and the backend's UI-state channel — not a general-purpose state container.

Per-store details live in the per-file atlas docs (`wiki/atlas/ui/stores/*.md`); this document explains how the pieces fit together.

## Store Topology

All 17 files in `frontend/src/stores/`:

| File | Exported hook | Role | Middleware |
|---|---|---|---|
| `cognitiveHubStore.ts` | `useCognitiveHubStore` | **Composite root** — composes the 3 slices + `persistenceScope` | `devtools` (DEV) + `persist` (scoped) |
| `agentStore.ts` | `createAgentSlice` (no hook) | Slice — agents, active agent, sessions, lifecycle | none (composed into hub) |
| `streamStore.ts` | `createStreamSlice` (no hook) | Slice — streaming flags | none (composed into hub) |
| `syncQueueStore.ts` | `createSyncQueueSlice` (no hook) | Slice — offline sync queue | none (composed into hub) |
| `uiStore.ts` | `useUIStore` (+ `useSidebarCollapsed`, `useNavSearchOpen`) | Sidebar, theater mode, nav-search open state | `persist` (`navSearchOpen` only) |
| `notificationStore.ts` | `useNotificationStore` | Toasts/alerts (ephemeral) | none |
| `notificationConfigStore.ts` | `useNotificationConfigStore` | Notification preferences (sounds, mute, levels) | none — writes through to the backend |
| `settingsStore.ts` | `useSettingsStore` | User settings (backend-synced) | `devtools` |
| `systemStore.ts` | `useSystemStore` (+ `useSystemHealth`, `useActiveSessions`, `useAgentConfigurations`, `useSystemActions`) | System health, active sessions, agent configs | `devtools` |
| `userStore.ts` | `useUserStore` (+ `useUser`, `usePermissions`, `useUserActions`) | Current user + permissions | `devtools` |
| `messageStore.ts` | `useMessageStore` | The system message queue behind the bell | `persist` (`cogitate-messages`) |
| `promptHistoryStore.ts` | `usePromptHistoryStore` | The prompts the user has sent | `persist` (`sessionStorage`) |
| `agentProfilesStore.ts` | `useAgentProfilesStore` | Profiles-page UI state | `devtools` (DEV) + `persist` |
| `macroSetsStore.ts` | `useSystemMacrosStore` | Macro sets, meta-topics, topic selection | none (manual localStorage) |
| `testingSavePreference.ts` | `useTestingSavePreference` | Where a Saved test run goes | `persist` |
| `workflowToastPreference.ts` | `useWorkflowToastPreference` | Whether workflow toasts show | `persist` |
| `types.ts` | — (shared types) | `PersistenceScope`, `PendingMessage` | — |

### Topology diagram

```mermaid
graph TD
    subgraph SLICES["Slice modules (composed, no standalone hook)"]
        A["agentStore.ts<br/>createAgentSlice"]
        ST["streamStore.ts<br/>createStreamSlice"]
        SQ["syncQueueStore.ts<br/>createSyncQueueSlice"]
    end

    subgraph ROOT["Composite root"]
        HUB["cognitiveHubStore.ts<br/>useCognitiveHubStore<br/>devtools + persist"]
    end

    A -->|"spread into"| HUB
    ST -->|"spread into"| HUB
    SQ -->|"spread into"| HUB

    subgraph STANDALONE["Standalone stores (own module-level store)"]
        UI["uiStore"]
        NOTIF["notificationStore"]
        NCONF["notificationConfigStore"]
        SETTINGS["settingsStore"]
        SYS["systemStore"]
        USER["userStore"]
        MSG["messageStore"]
        PROMPT["promptHistoryStore"]
        AGPROF["agentProfilesStore"]
        MACROS["macroSetsStore"]
        TESTPREF["testingSavePreference"]
        TOASTPREF["workflowToastPreference"]
    end

    NOTIF -.->|"imperative cross-store call<br/>(useNotificationStore.getState().addWarning)"| MACROS
```

There is **no barrel file**: stores are imported by their own path, which keeps each store's
dependency graph explicit — importing a store module for its types drags the whole module in.

## The Composite-Root Pattern (`cognitiveHubStore`)

The hub is the app's shared AI-context state. It uses the Zustand **slices pattern**: each slice is a `StateCreator` factory function living in its own file, and the root store spreads their returned state/actions into a single store instance.

### Slice contract

Every slice module exports an interface (`AgentSlice`, `StreamSlice`, `SyncQueueSlice`) and a factory `createXSlice` typed as a `StateCreator<CombinedState, [], [], XSlice>` where:

```typescript
type CombinedState = AgentSlice & StreamSlice & SyncQueueSlice
```

Because `set`/`get` are typed against the *combined* state, any slice can read any other slice's fields; no action in the current slices writes another slice's state.

### Composition

`cognitiveHubStore.ts` builds the store in one expression:

```typescript
export const useCognitiveHubStore = create<CognitiveHubState>()(
  devtools(
    persist(
      (set, get, store) => ({
        ...createAgentSlice(set, get, store),
        ...createStreamSlice(set, get, store),
        ...createSyncQueueSlice(set, get, store),

        // Own state, kept in the composing layer:
        persistenceScope: 'session',
        setPersistenceScope: (scope) => {
          scopedStorage.setScope(scope)
          set({ persistenceScope: scope })
        },
      }),
      { /* persist options — see Persistence */ },
    ),
    { name: 'CognitiveHubStore', enabled: import.meta.env.DEV },
  ),
)
```

Key properties of the pattern:

- **Own state stays in the composing layer.** `persistenceScope` and `setPersistenceScope` are defined in `CognitiveHubState` itself (which `extends` the three slice interfaces) rather than in a slice, because the scope is tightly coupled to the `persist` configuration — `setPersistenceScope` must reach into the `scopedStorage` wrapper that the persist middleware uses.
- **Slice factories are pure composition units.** `createAgentSlice` receives `(set, get, store)` and returns a plain object; it has no knowledge of the persist/devtools wrapper. Slices are unit-testable in isolation (see `stores/__tests__/notificationStore.test.ts` for the standalone-store testing pattern).
- **Single source of truth is enforced by consumers.** `useAgentSelection` (`frontend/src/hooks/useAgentSelection.ts`) reads `activeAgent`, `agents`, `isLoadingAgents`, and `agentError` exclusively through `useCognitiveHubStore` selectors — its code comment states "Use cognitive hub store for shared state (single source of truth)". Agent selection never forks into a second store.

### State shape

`CognitiveHubState` = `AgentSlice` + `StreamSlice` + `SyncQueueSlice` + own `persistenceScope`/`setPersistenceScope`. Highlights:

- **AgentSlice** — `agents: Agent[]`, `activeAgent: Agent | null`, `activeSession`, `sessions`, `pendingSession`, plus CRUD/lifecycle actions (`upsertSession`, `replaceSessionById`, `renameSessionById`, `addSessionMessage`, `updateSessionMessage`, `unloadInactiveSessions`, …). Message mutation actions share the *same object reference* between `sessions` and `activeSession` to prevent the two from diverging.
- **StreamSlice** — `isStreaming: boolean`, `streamingFor: string | null`.
- **SyncQueueSlice** — `pendingMessages: PendingMessage[]`, `pendingSyncCount`, queue actions with `retryCount`/`lastAttemptAt` tracking.

## Persistence

Persistence is deliberately **selective**. Six stores use Zustand's `persist` middleware; one persists manually to `localStorage`; two write through to the backend; the rest keep state in memory only.

### Persistence graph

```mermaid
graph TD
    HUB["cognitiveHubStore"] -->|"persist key: cogitate-hub-storage"| SCOPED["createScopedStorage()<br/>routes by persistenceScope"]
    SCOPED -->|"'session' (default)"| SS1[("sessionStorage")]
    SCOPED -->|"'local'"| LS1[("localStorage")]
    SCOPED -->|"'none'"| NONE["no persistence"]

    AGPROF["agentProfilesStore"] -->|"agent-profiles-storage"| LS2[("localStorage")]
    MSG["messageStore"] -->|"cogitate-messages"| LS3[("localStorage")]
    UI["uiStore"] -->|"cogitate-ui (navSearchOpen)"| LS4[("localStorage")]
    TESTPREF["testingSavePreference"] -->|"its STORAGE_KEY"| LS5[("localStorage")]
    TOASTPREF["workflowToastPreference"] -->|"its STORAGE_KEY"| LS6[("localStorage")]
    PROMPT["promptHistoryStore"] -->|"cogitate-prompt-history"| SS2[("sessionStorage<br/>dies with the tab")]

    MACROS["macroSetsStore"] -->|"cogitate_selected_meta_topic<br/>cogitate_default_meta_topic"| LS7[("localStorage<br/>manual keys")]

    SETTINGS["settingsStore"] -->|"userSettingsService<br/>DEFAULT_USER_KEY = 'default'"| BE[("backend /api/v1/settings")]
    NCONF["notificationConfigStore"] -->|"notificationConfigService"| BE

    style NONE fill:#2d2d2d,color:#aaa
```

### Zustand `persist` stores

| Store | Storage key | Storage target | What is persisted (`partialize`) |
|---|---|---|---|
| `cognitiveHubStore` | `cogitate-hub-storage` | scoped (session/local/none) | `agents`, `activeAgentId` (id only), `activeSessionId`, `activeSession`, `sessions`, `persistenceScope` |
| `agentProfilesStore` | `agent-profiles-storage` | localStorage | `sidebarCollapsed`, `viewMode`, `selectedTeamId`, `selectedProfileId`, `action` |
| `messageStore` | `cogitate-messages` | localStorage | the message queue |
| `promptHistoryStore` | `cogitate-prompt-history` | **sessionStorage** | `prompts` — the application's duration, deliberately not localStorage |
| `uiStore` | `cogitate-ui` | localStorage | `navSearchOpen` only — it has to survive a new tab |
| `testingSavePreference` | its `STORAGE_KEY` | localStorage | where a Saved run goes |
| `workflowToastPreference` | its `STORAGE_KEY` | localStorage | whether workflow toasts show |

**The hub's scoped storage.** `cognitiveHubStore.ts` defines `createScopedStorage()`, a wrapper around `localStorage`/`sessionStorage` that consults the *current* `persistenceScope` on every `getItem`/`setItem`/`removeItem`. The user preference `persistenceScope: 'local' | 'session' | 'none'` is itself persisted, so the routing survives reloads:

- `'session'` (default) → `sessionStorage`
- `'local'` → `localStorage`
- `'none'` → reads return `null`, writes are no-ops

`onRehydrateStorage` re-applies the persisted scope (`scopedStorage.setScope(state.persistenceScope)`) and logs a rehydration summary (agent count, session count, active names). On rehydration error it logs and falls back to defaults.

**ID-not-object persistence.** The hub's `partialize` persists `activeAgentId: state.activeAgent?.id ?? null` rather than the full agent object, explicitly "to avoid stale data". Reconstructing the `activeAgent` object from the ID is left to consumers: `useAgentSelection.restoreAgentSelection()` validates the persisted ID against the freshly loaded `agents` list, clears it if the agent no longer exists, then falls back to `AgentService.getSelectedAgent(agents)` and finally to auto-selecting `agents[0]`. `CognitiveHubProvider` additionally refreshes the active agent from `/api/v1/agents/:id` on boot so a persisted model is never stale. (`hydrateFromPersistedIds` in the agent slice is a no-op placeholder; the real restore path is the persist middleware + provider/hook logic described here.)

### Manual localStorage (no `persist` middleware)

- **`macroSetsStore`** (`useSystemMacrosStore`) — hand-rolled helpers around two keys: `cogitate_selected_meta_topic` (selected meta-topic id) and `cogitate_default_meta_topic` (user's default). The store initializes from these keys at creation time and writes them on `selectMetaTopic` / `setAsDefaultTopic`.

### Backend persistence

- **`settingsStore`** — *no* zustand `persist`. Settings live in memory, are loaded from the backend via `userSettingsService.getSettings('default')`, and every `updateSettings`/`resetSettings` pushes the full merged `Settings` object back through `userSettingsService.updateSettings(...)`. The store tracks `lastSyncedAt` and `error` so the UI can reflect sync health.
- **`notificationConfigStore`** — loaded once on demand through `notificationConfigService`, and every `update` writes through to the UserSettings-backed config; the Sounds page and the toast container's audio hook share it.

### Non-persisted stores

`notificationStore`, `userStore`, and `systemStore` use no persistence — they hold ephemeral or server-owned state. Notifications auto-expire by design; user identity is re-fetched per session; system health is a live snapshot.

## State Flow

State flows through a consistent pipeline: **component → hook → store → service → backend**, with the store as the write-through point. Reads are selector-based; writes are action calls; side effects live in services (or hooks that own service instances), not inside store reducers.

### State flow diagram

```mermaid
flowchart LR
    subgraph REACT["React tree"]
        COMP["Component<br/>(e.g. AgentSwitcher, Layout)"]
    end

    subgraph HOOKS["Hooks"]
        H1["useAgentSelection<br/>(owns AgentService instance)"]
        H2["useUIStateBridge<br/>(owns WebSocket lifecycle)"]
        H3["Other hooks<br/>useSessionManagement, useChatStreaming, ..."]
    end

    subgraph STORES["Zustand stores (module-level singletons)"]
        HUB["useCognitiveHubStore<br/>activeAgent / agents / sessions / streams / sync queue"]
        UI_ST["useUIStore<br/>sidebar, theater mode, nav search"]
        SET["useSettingsStore<br/>settings"]
    end

    subgraph SERVICES["Services"]
        SVC1["AgentService<br/>(domain/AgentService.ts)"]
        SVC2["uiStateBridge<br/>(services/uiStateBridge.ts, WebSocket client)"]
        SVC3["userSettingsService"]
        SVC4["Other services<br/>SessionsService, StreamingService, ..."]
    end

    BE1["Backend REST<br/>/api/v1/agents, /api/v1/sessions, ..."]
    WS["Backend WS<br/>UI state bridge channel"]

    COMP -->|"useAgentSelection()"| H1
    COMP -->|"useUIStateBridge()"| H2
    H1 -->|"selectors: (s) => s.activeAgent, (s) => s.agents"| HUB
    H1 -->|"actions: setActiveAgent, setAgents"| HUB
    HUB -->|"AgentService.getAgents() / getAgent(id)"| SVC1
    SVC1 -->|"fetch"| BE1
    H2 -->|"selectors"| HUB
    H2 -->|"selector: (s) => s.sidebarCollapsed"| UI_ST
    H2 -->|"selector: (s) => s.settings.appearance.theme"| SET
    H2 -->|"sendUIState(snapshot)"| SVC2
    SVC2 -->|"WebSocket"| WS
    SET -->|"userSettingsService.updateSettings"| SVC3
    SVC3 -->|"fetch"| BE1
    H3 -->|"selectors + actions"| HUB
    HUB -->|"SessionsService / StreamingService / offlineSyncQueue"| SVC4
    SVC4 -->|"fetch"| BE1
```

### Read path

Components subscribe through **selector functions**, never by grabbing the whole store:

```tsx
// useAgentSelection reads from the hub with granular selectors
const selectedAgent = useCognitiveHubStore((state) => state.activeAgent)
const agents = useCognitiveHubStore((state) => state.agents)
const isLoadingAgents = useCognitiveHubStore((state) => state.isLoadingAgents)
```

Zustand re-renders the subscribing component only when the *selected* value changes, so coarse subscription (`const state = useCognitiveHubStore()`) is avoided for hot paths. Some standalone stores also export pre-built selector hooks for their most common reads: `useSidebarCollapsed()` / `useNavSearchOpen()` (`uiStore`), `useSystemHealth()` / `useActiveSessions()` / `useAgentConfigurations()` / `useSystemActions()` (`systemStore`), `useUser()` / `usePermissions()` / `useUserActions()` (`userStore`).

### Write path

Writes go through store **actions**. `useAgentSelection.handleSelectAgent` is the canonical example:

1. `setSelectedAgent(agent)` — optimistic, immediate UI response.
2. `agentServiceRef.current.getAgent(agent.id)` — background refresh *not awaited*, so the UI never blocks; the fresher agent replaces the cached one when the request resolves, and failures fall back to the cached agent with a warning log.
3. Persist middleware captures the change and writes `activeAgentId` to scoped storage.

The write path in code, end to end:

```tsx
// 1. Component calls a hook action (useAgentSelection)
const { selectAgent } = useAgentSelection()

// 2. Hook action writes the store optimistically, then refreshes via service
const handleSelectAgent = async (agent: Agent) => {
  setSelectedAgent(agent)                        // store write (action)
  agentServiceRef.current.getAgent(agent.id)     // service call (not awaited)
    .then((fresh) => fresh && setSelectedAgent(fresh)) // store write again
}

// 3. Store action updates the agent slice
setActiveAgent: (agent) => {
  set({ activeAgent: agent })
}

// 4. persist middleware serializes the new activeAgentId to scoped storage
//    (cogitate-hub-storage) on every state change.
```

The same shape holds for settings (`updateSettings` → `set()` → `userSettingsService.updateSettings()` → `lastSyncedAt`) and for the hub's streaming consumers (`SessionsService`/`StreamingService` read/write sessions and `isStreaming` through the hub, and the `offlineSyncQueue` service drains `pendingMessages` via `removeFromPendingQueue` on successful sync).

### Boot & rehydration sequence

There is no single `restore()` action in the hub; restore is distributed across the persist middleware, a root provider, and the selection hook:

1. **Module load** — `create()` runs; `persist` middleware registers. Stores with zustand `persist` (`cogitate-hub-storage`, `agent-profiles-storage`, `cogitate-messages`, `cogitate-prompt-history`, `cogitate-ui`) lazily rehydrate from their storage target.
2. **`onRehydrateStorage`** (hub) — re-applies the persisted `persistenceScope` to `scopedStorage`, logs agent/session counts. On error: logs and keeps defaults.
3. **`CognitiveHubProvider`** (mounted once at app root) — boot hydration: reads the persisted hub JSON, calls `setAgents` + `setActiveAgent`, then refreshes the active agent from `/api/v1/agents/:id` (or the list endpoint when nothing was persisted) so the model is never stale. Corrupted storage JSON is cleared.
4. **`useAgentSelection` mount effect** — `restoreAgentSelection()` validates the persisted `activeAgentId` against the loaded `agents` list; clears it if gone, resolves the ID→object when only the ID was persisted, falls back to `AgentService.getSelectedAgent(agents)`, and finally auto-selects `agents[0]`. `initialSetupDoneRef` guarantees this runs exactly once.
5. **`useUIStateBridge`** (top-level Layout) — connects the WebSocket and pushes the initial UI snapshot 500 ms later, so the backend learns the restored route/theme/agent state.

Because persistence stores IDs rather than objects, steps 3–4 are what turn `activeAgentId` back into a live `Agent`. Skipping them (e.g., rendering before hydration completes) is why consumers defensively handle `activeAgent === null`.

### Imperative (non-React) access

Outside React — services, providers, or other stores — state is read and written via `useXStore.getState()`:

- `macroSetsStore` fires toasts cross-store: `useNotificationStore.getState().addWarning('No Macro Topics', …)`.
- `useAgentSelection.restoreAgentSelection()` reads `useCognitiveHubStore.getState()` to inspect persisted `activeAgentId` during boot restore.
- `CognitiveHubProvider` (app root, mounted once) uses `getState()` for boot hydration and the offline-retry loop.

### The bridge hook (`useUIStateBridge`)

`useUIStateBridge` (`frontend/src/hooks/useUIStateBridge.ts`) is a *connector*, not a state owner. Placed once in a top-level component, it:

- **Reads** from three stores via selectors: `useUIStore((s) => s.sidebarCollapsed)`, `useUIStore((s) => s.theaterModeActive)`, `useCognitiveHubStore((s) => s.activeAgent)`, `useCognitiveHubStore((s) => s.activeSession)`, `useSettingsStore((s) => s.settings.appearance.theme)`, plus `useLocation().pathname`.
- **Keeps its own transient state locally** (`useState` for `isConnected` / `latestState`) — this is deliberately *not* promoted to a store, because it is single-consumer, ephemeral, and derived from the WebSocket.
- **Pushes on change**: a `prevRef` tracks the last pushed snapshot; the effect re-pushes only when the diffed fields (`route`, `sidebarCollapsed`, `theaterModeActive`, `activeAgentId/Name`, `activeSessionId/Title`, `theme`) actually changed and the socket is connected.
- **Receives**: incoming `onNavigation` events call `navigate(route, { replace })`; `onUIState` updates `latestState`; `onConnectionChange` updates `isConnected`.
- **Maintains the socket**: connect on mount, disconnect on unmount, initial push after 500 ms, ping every 30 s, and a `reconnect()` helper.

This is the model for *bridge* state: read from stores, never write into them from the socket, keep socket-local concerns in local state, and push diffs only.

## Conventions

### Naming

- **Store files**: `frontend/src/stores/<domain>Store.ts` — one store per file. The composite root and slices are the exception (multiple files, one store).
- **Store hooks**: `use<Domain>Store` (`useCognitiveHubStore`, `useUIStore`, `useNotificationStore`, …). Two deliberate deviations: `macroSetsStore` exports `useSystemMacrosStore` (historical name retained), and slice modules export no hook at all — only `createXSlice` factories.
- **Slice factories**: `create<Domain>Slice` returning an interface named `<Domain>Slice` (`createAgentSlice` → `AgentSlice`).
- **Types file**: shared slice types (`PersistenceScope`, `PendingMessage`) live in `stores/types.ts` and are imported from there by the slices and the hub.
- **DevTools names**: middleware instances are named after the store (`'CognitiveHubStore'`, `'settings-store'`, `'system-store'`, `'user-store'`, `'agent-profiles-store'`, …). Most are gated behind `enabled: import.meta.env.DEV` so production builds skip the DevTools overhead.

### Selector usage

- Subscribe with a granular selector: `useStore((s) => s.field)` — never `useStore()` with no selector for frequently-changing stores (it re-renders on every state change).
- Prefer selecting primitive/small values; avoid returning fresh object literals from a selector unless the derived value is cheap and stable, or you will re-render on every store update.
- Use `useStore.getState()` for imperative reads/writes outside React and for cross-store calls; it is also the only safe way to read state in event handlers that must not re-render the component.
- Export named selector hooks only for reads that are widely reused (`useSidebarCollapsed`, `useSystemHealth`, `useUser`); inline selectors are the default.

### DevTools & debugging

- The hub and several standalone stores wrap `create()` in the `devtools` middleware, giving Redux-DevTools-style time-travel/action inspection in development. Middleware names: `'CognitiveHubStore'`, `'settings-store'`, `'system-store'`, `'user-store'`, `'agent-profiles-store'`. The hub, system, user and agent-profiles instances are gated `enabled: import.meta.env.DEV`; `settingsStore` leaves the default enabled.
- `uiStore`, `notificationStore`, `notificationConfigStore`, `messageStore`, `promptHistoryStore`, `macroSetsStore`, and the two preference stores have **no** devtools middleware — their state is either trivially small or instrumented via `frontendLoggingService` calls inside actions instead.
- Action-level diagnostics follow a consistent pattern: `frontendLoggingService.info/debug/warning('StoreName', 'message', payload)` inside actions (see `agentProfilesStore`, `settingsStore`, `messageStore`). Selector hooks that expose derived state double as debugging aids (`useSidebarCollapsed`, `useSystemHealth`, …).
- When tracing a state bug, inspect in this order: action log line → devtools action payload → persisted storage key (`cogitate-hub-storage` etc. in DevTools → Application → Local/Session Storage) → `onRehydrateStorage` console summary for boot-time issues.

### Store vs local state vs `useUIStateBridge`

| Situation | Mechanism |
|---|---|
| State shared by ≥ 2 components or needed by a service/provider | Zustand store (hub for AI context, standalone store for its domain) |
| State that must survive navigation or page reload | Store + `persist` (or explicit localStorage service) |
| Ephemeral state used by exactly one component (form input, dropdown open, socket `isConnected`) | `useState` / `useRef` inside the component — do **not** create a store |
| A cross-tab preference too small for a store (one flag) | Persisted store, or a manual localStorage key when the state is a single value |
| App state that the backend needs to observe (route, sidebar, theme, active agent/session) | Stores + `useUIStateBridge` pushes a diffed snapshot over the WebSocket |
| Backend-synced preferences | `settingsStore` / `notificationConfigStore` (the backend is the persistence target) |
| Toast/alerts from anywhere, including other stores | `useNotificationStore.getState().add*` |

### When to create a new store

Add a store (or a slice of the hub) only when the state is (a) shared across components, (b) needed outside React, (c) persisted, or (d) derived from a long-lived subscription. If none of these hold, local state is correct. When the new state is AI-context (agents, sessions, streaming, sync queue), it belongs in a **slice** of `cognitiveHubStore`; anything else is a **standalone** store. UI-only state must not be added to the hub.

## Anti-patterns to Avoid

1. **Duplicating hub state in another store.** Keeping a second `activeAgent`/`sessions` copy in a standalone store guarantees drift. `useAgentSelection` already treats the hub as the single source of truth — read through it, never shadow it.
2. **Persisting volatile or full objects.** The hub persists `activeAgentId`, not `activeAgent`, to avoid stale data; consumers re-resolve and refresh from the backend. Persisting entire message arrays or health snapshots bloats storage and goes stale. `unloadInactiveSessions` exists precisely because holding every session's messages in memory is untenable.
3. **Coarse subscription.** `const wholeState = useStore()` subscribes to every field; a single `isStreaming` flip re-renders every consumer. Use selectors, or `getState()` outside render.
4. **Creating stores inside components.** Stores must be module-level singletons. `create()` inside a component body recreates state on every render (and is a React warning in Strict Mode). The hub survives navigation *because* it is a singleton.
5. **Adding UI-only concerns to the hub.** The hub is AI-context state; sidebar collapse, view modes, and flyout toggles belong in `uiStore`/`agentProfilesStore`. Mixing them in couples unrelated re-renders to chat state.
6. **Double persistence for one piece of state.** Either use zustand `persist` *or* an explicit storage helper, not both on the same field (compare `promptHistoryStore`'s sessionStorage persistence with `macroSetsStore`'s manual localStorage keys — each is internally consistent).
7. **Using `useUIStateBridge` as a general state mechanism.** It is a WebSocket connector with a specific job (push UI snapshot, handle navigation). Local `useState` inside it is the pattern for socket-local concerns; do not grow it into a store, and do not use it to push state that isn't UI state.
8. **Cross-store writes from a slice's `set` without intent.** Unplanned cross-slice writes (e.g., touching `pendingMessages` from an agent action) obscure data flow; prefer composing actions or calling the owning slice's action through `get()`.
9. **Importing a store module just for types.** Consumers that only need `PersistenceScope` / `PendingMessage` should import from `stores/types.ts`; importing `cognitiveHubStore.ts` for types drags the whole store module (and its storage wiring) into the bundle graph.
10. **Silently swallowing rehydration errors.** The hub's `onRehydrateStorage` logs and falls back to defaults; new persisted stores should do the same so corrupted storage never leaves the app in a half-restored state.

## Related

- Per-store detail: `wiki/atlas/ui/stores/cognitiveHubStore.md`, `agentStore.md`, `streamStore.md`, `syncQueueStore.md`, `uiStore.md`, `notificationStore.md`, `settingsStore.md`, `systemStore.md`, `userStore.md`, `messageStore.md`, `promptHistoryStore.md`, `agentProfilesStore.md`, `macroSetsStore.md`, `types.md`
- Consumers: `useAgentSelection` (single source of truth for agent selection), `useUIStateBridge`, `CognitiveHubProvider` (boot hydration), `AgentService`, `SessionsService`, `StreamingService`, `offlineSyncQueue`, `userSettingsService`, `uiStateBridge`
- Test pattern: `frontend/src/stores/__tests__/notificationStore.test.ts`
