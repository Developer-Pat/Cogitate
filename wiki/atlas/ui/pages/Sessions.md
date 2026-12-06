---
title: Sessions
type: atlas-page
path: frontend/src/pages/Sessions.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Sessions

**Component**: `frontend/src/pages/Sessions.tsx`
**Route**: `/sessions` (`frontend/src/config/routes.ts`, title "Session Management", `requiresAuth: true`)
**Last Updated**: 2026-12-01

## Purpose

Browse, filter, rename (manually or by generated title), inspect and delete conversation sessions. The session list itself lives in `cognitiveHubStore`; the page loads it from the backend and filters it client-side.

## Key Features

- **Session table** — one row per session with selection, rename, smart rename, delete and details actions.
- **Filters** — search text, sort (`date` | `title` | `count`), date range (`all` | `today` | `week` | `month`), agent, and unnamed-only. Filtering runs in an effect over `[sessions, filters]`.
- **Smart rename** — asks the backend for a title generated from the full conversation (`POST /api/v1/sessions/{id}/title`), passing the model resolved from the session's agent and the user's title preference (`resolveTitleModel(agent, settings.general)`). A synchronous ref lock ignores a second trigger while one is in flight.
- **Manual rename** — the store is updated optimistically, then `PUT /api/v1/sessions/{id}` syncs the title.
- **Delete** — a browser confirm, then `DELETE /api/v1/sessions/{id}` and a reload.
- **Bulk delete** — selecting more than one row reveals "Delete N Selected Sessions"; the confirmation is the house [[atlas/ui/components/ui/Modal|Modal]] shell at `--dialog-width-sm`, mounted only while open, the request is `POST /api/v1/sessions/bulk-delete` with a JSON array of numeric ids, and the page reloads on success.
- **Deep link** — `?session=<id>` opens the details modal for that session once, then strips the parameter from the URL.
- **Header** — `PageBanner` carries Help (context `sessions`) and Refresh in its action slot; Refresh reloads with messages.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| PageBanner | `components/ui/PageBanner.tsx` | Title, tooltip, Help + Refresh actions |
| PageContainer | `components/ui/PageContainer.tsx` | Layout wrapper |
| SessionFilters | `components/sessions/SessionFilters.tsx` | Filter controls; loads the agent list itself |
| SessionTable | `components/sessions/SessionTable.tsx` | Rows, selection and per-row actions |
| SessionDetailsModal | `components/sessions/SessionDetailsModal.tsx` | Session transcript + metadata |
| Modal | `components/ui/Modal.tsx` | The house shell behind the bulk-delete confirmation |
| HelpButton | `components/help/HelpButton.tsx` | Help drawer, context `sessions` |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `hooks/usePageTitle.tsx` | Document title "Sessions" |
| useCognitiveHubStore | `stores/cognitiveHubStore.ts` | Reads `sessions`; `renameSessionById` writes |
| useSettingsStore | `stores/settingsStore.ts` | `general` settings for the title model |
| useNotificationStore | `stores/notificationStore.ts` | Delete / rename / bulk toasts |
| useRef / useCallback | react | Rename lock, deep-link fire-once guard |

## Data Flow

- **Load** — on mount and on Refresh: `sessionsService.loadFromBackend(true)` → `sessionSyncService.reloadSessionsWithMessages()` → `GET /api/v1/sessions` with messages, written into `cognitiveHubStore.sessions`.
- **Filter** — client-side effect: date range → unnamed → agent → search → sort.
- **Rename** — `useCognitiveHubStore.getState().renameSessionById(id, title)` then `PUT /api/v1/sessions/{id}` `{ title }`.
- **Smart rename** — `POST /api/v1/sessions/{id}/title` `{ model }` → store rename → `PUT` the title.
- **Delete** — `DELETE /api/v1/sessions/{id}` → `loadFromBackend(false)`.
- **Bulk delete** — `POST /api/v1/sessions/bulk-delete` with `[ids]` → reload.

## State

`cognitiveHubStore.sessions` is the list; `settingsStore.settings.general` feeds the title model. Local: `filters`, `filteredSessions`, `selectedIds`, `selectedSession`, `isModalOpen`, `isBulkModalOpen`, `isDeleting`, `renamingId`, `isLoading`.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/sessions` | List sessions (titles or with messages) |
| POST | `/api/v1/sessions/{id}/title` | Generate a title from the conversation |
| PUT | `/api/v1/sessions/{id}` | Save a title |
| DELETE | `/api/v1/sessions/{id}` | Delete one session |
| POST | `/api/v1/sessions/bulk-delete` | Delete multiple sessions |

## Related Pages

- [[atlas/ui/pages/AgentInteraction|Agent Interaction]] — the chat page that creates and uses sessions.
- [[atlas/ui/pages/Dashboard|Dashboard]] — the landing page's recent-activity preview.
