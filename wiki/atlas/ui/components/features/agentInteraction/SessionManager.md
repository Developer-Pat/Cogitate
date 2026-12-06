---
title: SessionManager
type: atlas-component
path: frontend/src/components/features/agentInteraction/SessionManager.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# SessionManager

**Path**: `frontend/src/components/features/agentInteraction/SessionManager.tsx`
**Last Updated**: 2026-12-02

## Purpose

Session management panel for the right sidebar. It lists, filters, sorts, selects, renames, deletes (single and bulk), exports, and creates conversation sessions, and toggles between a **Sessions** tab (session list) and a **History** tab (the user's own past prompts — see [[atlas/ui/components/features/agentInteraction/PromptHistoryList]]).

**Two surfaces, one widget** — `variant?: 'agent' | 'exa'`. `AgentInteraction` renders the default `agent` mount; `ExaChat` renders `variant="exa"`, which drops the agent concept: no agent filter, no History tab, and New creates directly (no agent-selected guard). Everything else is shared.

Agent and theme settings live on the Agent Profiles and Settings pages; there is no settings surface in this panel.

The component is deliberately **presentational/controlled** for session data: it owns no session data of its own. All session data (`sessions`, `currentSession`) and all session operations (select/delete/rename/generate-title/import/new/reload/close) arrive as props from the parent page, which sources them from the `useAgentInteraction` hook. The only API calls made directly by this component are **bulk delete** (`POST /api/v1/sessions/bulk-delete`) and **export** (`POST /api/v1/chat/sessions/:id/export`) via `apiClient`; it does **not** import `sessionSyncService` — that service is used by the parent hook (`useAgentInteraction`), not by this component.

**The History tab is the exception to "no data of its own"**: it reads [[atlas/ui/stores/promptHistoryStore]] directly, because the prompt history is its own record rather than a view of a session.

## The header toolbar, in the user's order

The row is `justify-end`, so the LAST element emitted is the rightmost on screen.

| # | Control | Tooltip |
|---|---|---|
| — | New | `Create new session` |
| — | ⋮ Session actions | `Session actions` |
| 1 | **Deselect** | `Deselect — work with no session selected` |
| 2 | Refresh | `Reload all sessions with messages from database` |
| 3 | Expand / Collapse | `Expand` / `Collapse` |
| 4 | Trash (bulk delete mode) | `Bulk delete mode` |
| 5 | Delete confirmation ON/OFF | `Delete confirmation ON` / `OFF` |

`New` stays first (it is the create action, and it is labelled rather than an icon) and the ⋮ session-actions menu groups with it — it is session-level rather than view-level, and moving it forward keeps the five view controls contiguous with Delete-confirm holding the far right.

**Deselect lives in this header**, and **tracks the selection**: `disabled={!currentSession || isStreaming}`. Deselect with nothing selected is a no-op, so the control is disabled rather than offered. `isStreaming` is passed in from the page — this component holds no streaming state of its own. The page passes the same `handleDeselectSession` that ChatInterface receives.

### The bulk-delete bar

Shown while `isBulkDeleteMode` is on. It offers **All** and **None** for the selection, and
**Delete N** to remove the N selected — the count rides on the button, which stays disabled
until something is ticked.

There is deliberately **no "N of M selected" readout**: the Delete button already carries the
count that matters, so a third number in the row would be noise. (The `N of M sessions` line
under the filters is a **different** readout — filter results, not the selection.)

The tips here use `PortalTooltip` rather than a DaisyUI `data-tip`, and the wrapper does two
jobs: it escapes the panel's clipping ancestors for the long Delete tip, and it gives the
**disabled** Delete button a hover target — a disabled button fires no mouse events of its
own.

## Props Interface

```typescript
interface SessionManagerProps {
  /** 'agent' (default) = full manager; 'exa' = no agent filter, no History tab. */
  variant?: 'agent' | 'exa'
  sessions: ConversationSession[]
  currentSession: ConversationSession | null
  onSessionSelect: (session: ConversationSession) => Promise<void>
  onSessionDelete: (sessionId: string) => void
  onSessionRename?: (sessionId: string, newTitle: string) => void
  onSessionSmartRename?: (session: ConversationSession) => void
  onGenerateTitle?: (sessionId: string) => Promise<void>
  onSessionImport?: (session: ConversationSession) => void
  onNewSession?: () => void
  onReloadSessions?: () => void
  isReloadingSessions?: boolean
  onCloseSession?: () => void
  /** In the interface, never destructured — no caller passes it. */
  onClearMemory?: () => void
  /** The same handler ChatInterface receives. */
  onDeselectSession?: () => void
  /** The guard the moved button carried in ChatInterface. */
  isStreaming?: boolean
  /** The History tab's "copy into the message box". The page owns the hand-off,
      because the composer's text state is local to ChatInterface and this panel is
      its SIBLING. */
  onUsePrompt?: (text: string) => void
}
```

Notes on prop usage:

- `onNewSession` is gated on an agent being selected **in the `agent` variant only** (`useCognitiveHubStore.activeAgent`); otherwise a warning notification is shown.
- `onReloadSessions` is awaited after a successful bulk delete so the list refreshes before the success toast settles.
- `onSessionImport` is destructured as `_onSessionImport` and **not used** — the Import menu item only closes the actions dropdown (a no-op stub).
- `onClearMemory` is declared but **not destructured** (vestigial prop).
- `onCloseSession` powers the "Close Session" item in the actions dropdown.
- `onSessionSmartRename` is forwarded to `SessionList` → each row's sparkle button.

### The header actions menu (⋮, shown only with a session selected)

Edit Title (a `window.prompt` over the current title), Rename (AI) — dimmed unless `canGenerateTitle` (≥ 2 messages and at least one assistant message) — Export, Import (stub), Close Session.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `useState`, `useMemo` | React hooks | Local UI state (search/filters/sort/bulk-selection/tabs/expanded) and derived `filteredSessions`, `uniqueAgents`, `canGenerateTitle` |
| ~~`useNavigate`~~ (react-router-dom) | Hook | Unused — kept as a `DEPRECATED` comment. |
| `useNotificationStore` (`../../../stores/notificationStore`) | Zustand store | `addNotification` for success/error/warning toasts (bulk delete, export, title generation, new-session gating) |
| `useCognitiveHubStore` (`../../../stores/cognitiveHubStore`) | Zustand store | `activeAgent` — single source of truth for the selected agent; gates "New" in the agent variant, and supplies the active session id for the active-session pin (read skipped in the `exa` variant) |
| `apiClient` (`../../../services/apiClient`) | Service | Direct HTTP calls: `POST /api/v1/sessions/bulk-delete` and `POST /api/v1/chat/sessions/:id/export` |
| `frontendLoggingService` (`../../../services/frontendLoggingService`) | Service | Structured debug/info/warning/error logging under `SessionManager:*` channels (e.g. `SessionManager:bulkDelete`, `SessionManager:selection`) |
| `IdService` (`../../../services/domain/IdService`) | Service | `isTempId` / `toBackend` (bulk delete drops temps and sends numeric ids) and `equals` (the active-session pin normalizes string vs number ids) |
| `ConversationSession` (`../../../types/agentInteraction`) | Type | Session shape (`id`, `title`, `agentId`, `source?`, `messages?`, `createdAt`, `updatedAt`, `message_count?`, …) |
| `SessionList` (`./SessionList`) | Child component | Renders the session rows, delete confirmation, inline rename, and bulk-selection checkboxes |
| `PromptHistoryList` (`./PromptHistoryList`) | Child component | The History tab's body |
| `BadgeButton` (`../../ui/BadgeButton`) | Child component | "New" session button in the toolbar |
| `PortalTooltip` (`../../ui/PortalTooltip`) | Child component | Carries the bulk-delete bar's button tips. A DaisyUI `data-tip` would be clipped here: the Delete tip is long and sits against the panel's right edge, where an absolutely-positioned `::before` runs past the boundary |

**Wiring note (sessionSyncService)**: `services/sessionSyncService.ts` (`basePath = '/api/v1/sessions'`) is **not** imported here. It backs the parent hook `hooks/useAgentInteraction.ts` (createSession, updateSessionTitle, deleteMessage, syncMessage, reload with messages), whose returned handlers (`handleSessionSelect`, `handleSessionDelete`, `handleSessionRename`, `createNewSession`, `handleReloadSessions`, …) are passed into this component as props by `pages/AgentInteraction.tsx`.

### Direct API calls

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/v1/sessions/bulk-delete` | `POST` | Body is a JSON array of backend (numeric) session IDs; response `{ total_deleted: number; deleted_ids: number[] }`; triggers `onReloadSessions()` on success |
| `/api/v1/chat/sessions/${currentSession.id}/export` | `POST` | Exports the current session; response `{ filename: string; message: string }`; success toast shows the filename |

## Usage Example

```tsx
// pages/AgentInteraction.tsx — collapsible right sidebar
<div className={sidebarOpen ? 'h-full flex flex-col' : 'hidden'}>
  <div className="flex-1 overflow-y-auto">
    <SessionManager
      sessions={sessions}
      currentSession={currentSession}
      onSessionSelect={handleSessionSelect}
      onSessionDelete={handleSessionDelete}
      onSessionRename={handleSessionRename}
      onGenerateTitle={handleGenerateTitle}
      onSessionImport={handleImportSession}
      onNewSession={createNewSession}
      onReloadSessions={handleReloadSessions}
      isReloadingSessions={isReloadingSessions}
      onCloseSession={handleCloseSession}
      onClearMemory={handleClearMessages}
    />
  </div>
</div>
```

The handlers come from `useAgentInteraction()` in the same page, e.g.:

```tsx
const {
  agents, sessions, state,
  handleSessionSelect, handleSessionDelete, handleSessionRename,
  handleGenerateTitle, handleImportSession, createNewSession,
  handleReloadSessions, handleCloseSession, handleClearMessages,
} = useAgentInteraction()
```

## State Used

**Local state** (all `useState`):

- `searchQuery: string` — filters sessions by title substring
- `filterAgent: string | null` — filters by `session.agentId`
- `sortBy: 'recent' | 'oldest' | 'alphabetical'` — default `'recent'` (by `updatedAt`; `oldest` by `createdAt`; `alphabetical` via `localeCompare` on title)
- `isExpanded: boolean` — default `false` (filters area collapsed by default)
- `requireDeleteConfirm: boolean` — default `false` (delete confirmation OFF by default)
- `selectedSessions: Set<string>` — bulk-delete selection
- `isBulkDeleteMode: boolean` — toggles the bulk-delete action bar and checkbox mode in `SessionList`
- `activeTab: 'sessions' | 'history'` — default `'sessions'` (the Settings tab is gone; History took the slot)
- `showActionsMenu: boolean` — actions dropdown open state

**Derived (useMemo)**: `uniqueAgents` (distinct `agentId`s across sessions; empty in the `exa` variant), `filteredSessions`. The filter is three stages: a **surface guard** (the `agent` variant hides rows that positively declare `source === 'exa'`; the `exa` variant shows only `source === 'exa'` — an untagged row is shown, never hidden for a missing field), the title substring, and the agent filter. The sort then applies a **temp pin** (locally-created sessions pin above the committed list, newest first), a NaN-guarded time comparator (`sortTime` maps an unparseable date to 0), and an **active-session pin** (the current session renders first, matched through `IdService.equals` so a string id and a numeric id still connect).

**Derived (inline)**: `canGenerateTitle` — true only when the current session has ≥ 2 messages **and** at least one `assistant` message; gates the "Rename (AI)" menu item.

**Stores read**: `useCognitiveHubStore(state => state.activeAgent)`; `useNotificationStore(state => state.addNotification)`.

**Props (external state)**: `sessions`, `currentSession`, `isReloadingSessions` (drives the reload spinner).

## Related Components

- Parent pages: `frontend/src/pages/AgentInteraction.tsx` (agent variant) and `frontend/src/pages/ExaChat.tsx` (`variant="exa"`)
- Backing hook (session ops + `sessionSyncService` usage): `frontend/src/hooks/useAgentInteraction.ts`
- Children: `frontend/src/components/features/agentInteraction/SessionList.tsx`, `frontend/src/components/features/agentInteraction/SessionListItem.tsx` (grandchild), `frontend/src/components/features/agentInteraction/PromptHistoryList.tsx`, `frontend/src/components/ui/BadgeButton.tsx`
- Services: `frontend/src/services/apiClient.ts`, `frontend/src/services/sessionSyncService.ts` (via the hook), `frontend/src/services/domain/IdService.ts`, `frontend/src/services/frontendLoggingService.ts`
- Stores: `frontend/src/stores/cognitiveHubStore.ts`, `frontend/src/stores/notificationStore.ts`, `frontend/src/stores/promptHistoryStore.ts`
