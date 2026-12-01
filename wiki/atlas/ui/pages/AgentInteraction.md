---
title: Agent Interaction
type: atlas-page
path: frontend/src/pages/AgentInteraction.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Agent Interaction

**Component**: `frontend/src/pages/AgentInteraction.tsx` (default export `Chat`, lazy-loaded as `Chat` in `routes.ts`)
**Route**: `/agent-interaction` (`frontend/src/config/routes.ts`, title "Agent Chat", breadcrumb "Chat", `requiresAuth: true`)
**Last Updated**: 2026-12-01

## Purpose

The main chat interface for talking to agents: agent and collective selection, session management, the macro keyboard, and token-by-token streaming responses over SSE. The page is a composition shell — behaviour lives in `useAgentInteraction`, the `agentInteraction` feature components and `StreamingService`.

## Key Features

- **Streaming chat (SSE)** — `POST /api/v1/chat/stream`; chunks accumulate in `StreamingService`, UI updates are throttled to 100 ms, and Stop aborts through an `AbortController`.
- **Agent + collective selection** — `AgentSelector` (avatar, provider badge with the configured model in its tooltip, availability badge) and `AgentListSelector` (collections used as collectives, auto-selecting the team named "Default" when present). Both selections persist to `sessionStorage` (`agent-selection-store`, `team-selection-store`).
- **Session sidebar** — `SessionManager`: list/search/filter/sort, rename, delete, bulk delete, export; new sessions use the lazy temp-session pattern and are committed to the backend after streaming.
- **Macro keyboard** — F1–F5 topic macros, M1–M5 mapping selectors, and the A1–A5 action-key bank, all data-driven from the meta-topic store. Each bank has an icon-only selector beside its keys (select = set = persist, surface-scoped).
- **Meta-topic handling** — `MacroKeyboard` + `useSystemMacrosStore`; meta-topics come from `/api/v1/macros/meta-topics`, macro sets from `/api/v1/macros?all=true`. Selections persist per surface (`cogitate_selected_meta_topic` / `cogitate_akeys_meta_topic`, `:exa`-suffixed for the Exa page). The app-wide `useMacroSync` keeps them fresh; the page has no manual reload control.
- **Cognitive state from the event bus** — `useTracePanel(currentSession.id)` subscribes to `chat:*` bus events and produces the `CognitiveState`; the page passes it to `CognitiveIndicator` (on the last message) and the dev overlay (`CognitiveTraceDebugOverlay`, Ctrl+Shift+D opens it). The stream's own cognitive parsing is dormant, so the indicator re-renders on trace events rather than every token.
- **Attachments** — file picker with a 10 MB cap and an extension allow-list, a preview row, and upload via `POST /api/v1/chat/{sessionId}/attachments`; the returned attachment ids ride the stream request.
- **Auto title** — after the first assistant message a background job calls `POST /api/v1/chat/generate-title`, honouring `enableAutoTitle` and the title-model preference.
- **Rich rendering** — `ResponseStream` renders markdown (GFM, syntax highlighting, mermaid), tool-result bubbles, message metrics (time / tokens / tok per second / model) and copy actions.
- **Pre-turn refusal is the server's** — a turn that cannot run is refused in `backend/app/api/v1/chat/router.py` before the pipeline starts; the sentence arrives on the same `event: error` frame a failed turn uses, so the browser keeps no provider-health copy.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| ErrorBoundary | `frontend/src/components/ErrorBoundary.tsx` | Page-level render containment |
| HelpButton | `frontend/src/components/help/HelpButton.tsx` | Help drawer (fetches `/api/v1/wiki/help?context=chat`) |
| AgentSelector | `frontend/src/components/features/agentInteraction/AgentSelector.tsx` | Active-agent dropdown with provider and availability badges |
| AgentListSelector | `frontend/src/components/features/agentInteraction/AgentListSelector.tsx` | Collective/agent-list dropdown; auto-selects the "Default" team |
| ResponseStream | `frontend/src/components/features/agentInteraction/ResponseStream.tsx` | Message bubbles, markdown/mermaid, tool results, cognitive indicator |
| ChatInterface | `frontend/src/components/features/agentInteraction/ChatInterface.tsx` | Composer: macro keyboard, send column, attachments, character count, clear/stop |
| SessionManager | `frontend/src/components/features/agentInteraction/SessionManager.tsx` | Right sidebar: session list, CRUD, bulk delete, export |
| TopicFlyoutButton | `frontend/src/components/features/agentInteraction/TopicFlyoutButton.tsx` | Bank-aware meta-topic selector used inside `MacroKeyboard` |
| ExaPromptFlyout | `frontend/src/components/features/agentInteraction/ExaPromptFlyout.tsx` | Header Ask-Exa box |
| CognitiveTraceDebugOverlay | `frontend/src/components/features/agentInteraction/CognitiveTraceDebugOverlay.tsx` | Dev overlay of the bus's cognitive events |
| Transitive | `MacroKeyboard`, `AttachmentPreview`, `LoadingIndicator`, `CognitiveIndicator`, `SessionList`, `SessionListItem`, `QuickSettingsPanel`, `AvatarWithFallback`, `MessageMetadata` | `frontend/src/components/features/agentInteraction/` |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Title "Agent Chat", description "Interact with AI agents using streaming responses" |
| useAgentInteraction | `frontend/src/hooks/useAgentInteraction.ts` | Orchestrator composing selection, sessions and streaming |
| useTracePanel | `frontend/src/hooks/useTracePanel.ts` | The bus pump: `chat:*` events → `CognitiveState` for this session |
| useAgentSelection (via orchestrator) | `frontend/src/hooks/useAgentSelection.ts` | Loads agents, restores and validates the selection |
| useSessionManagement (via orchestrator) | `frontend/src/hooks/useSessionManagement.ts` | Session load, CRUD, lazy message loading, temp-session replace |
| useChatStreaming (via orchestrator) | `frontend/src/hooks/useChatStreaming.ts` | React wrapper over `StreamingService` (`services/domain/StreamingService.ts`) |
| useChatPersistence (via orchestrator) | `frontend/src/hooks/useChatPersistence.ts` | Persists agent/session ids via `utils/chatStateStorage.ts` |
| Store hooks (transitive) | `useSystemMacrosStore`, `useCognitiveHubStore`, `useNotificationStore`, `useSettingsStore`, `useUIStore`, `useMessageStore`, `usePromptHistoryStore` | `frontend/src/stores/` |

## Data Flow

1. **Mount** — `useAgentSelection` fetches agents (`AgentService` → `ProfileService`, `GET /api/v1/agents`) into the Cognitive Hub store and restores the persisted selection; `useSessionManagement` loads session titles (`GET /api/v1/sessions?include_messages=false`); `ChatInterface`/the store load meta-topics and macro sets.
2. **Team/agent selection** — the selected collective filters the agent dropdown via `collectionsService.getCollectionItems(id)` (`GET /api/v1/collections/{id}/items`, keeping `entity_type === 'agent'`); selections persist and are re-validated (`GET /api/v1/agents/{id}`).
3. **Send** — session check → optional attachment uploads → `StreamingService.startStream` → `chatService.createStreamingChatCompletion` → `POST /api/v1/chat/stream` with `{agent_id, message, session_id, stream: true, attachment_ids}`.
4. **Streaming** — optimistic user + assistant messages in the store; content chunks (`choices[0].delta.content`) accumulate with throttled updates; a backend `session_id` event replaces a temp id; `[DONE]` / `done+metadata` finalize. `finish_reason: length` is flagged and surfaced as a notification.
5. **Completion** — the final assistant message replaces the placeholder; a temp id is committed with `POST /api/v1/sessions`; the auto-title job is queued once the session has at least two messages.
6. **Session switch** — `GET /api/v1/sessions/{id}` fetches full history, locally-changed titles are preserved, and the hub store is upserted.
7. **Persistence** — the hub store persists to `localStorage` (`cogitate-hub-storage`); chat agent/session ids go to `sessionStorage`; macro selections use their own surface-scoped keys.

## State Management

| Store | Path | Role |
|---|---|---|
| useCognitiveHubStore | `frontend/src/stores/cognitiveHubStore.ts` | Central source of truth — agents, active agent, sessions, active session, stream state; persisted under `cogitate-hub-storage` |
| useSystemMacrosStore | `frontend/src/stores/macroSetsStore.ts` | Meta-topics, macro sets, F selection, A-key source, active surface |
| useNotificationStore | `frontend/src/stores/notificationStore.ts` | Toasts (title, truncation, copy, delete, bulk ops) |
| useSettingsStore | `frontend/src/stores/settingsStore.ts` | `showPipelineIndicators`, `enableAutoTitle`, `titleModelPreference`, `titleCustomModel` |
| useUIStore | `frontend/src/stores/uiStore.ts` | Sidebar toggle |
| useMessageStore | `frontend/src/stores/messageStore.ts` | Unread count for the bell |
| usePromptHistoryStore | `frontend/src/stores/promptHistoryStore.ts` | The prompt history handed between sidebar and composer |

`localStorage`: `cogitate-hub-storage`, `cogitate_selected_meta_topic` (+ `:exa`), `cogitate_akeys_meta_topic` (+ `:exa`), `cogitate_default_meta_topic`. `sessionStorage`: `agent-selection-store`, `team-selection-store`, `agent-store`, plus chat state via `utils/chatStateStorage.ts`.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/chat/stream` | SSE streaming completion — the core conduit (`agent_id`, `message`, `session_id`, `stream: true`, `attachment_ids`) |
| GET | `/api/v1/agents` | List agents |
| GET | `/api/v1/agents/{id}` | Validate/refresh a single agent |
| GET | `/api/v1/sessions?include_messages=false` | Session titles (lazy loading) |
| POST | `/api/v1/sessions` | Create a backend session (temp-session commit) |
| GET | `/api/v1/sessions/{id}` | Full session history on switch |
| PUT | `/api/v1/sessions/{id}` | Rename |
| DELETE | `/api/v1/sessions/{id}` | Delete |
| POST | `/api/v1/sessions/bulk-delete` | Bulk delete from `SessionManager` |
| POST | `/api/v1/chat/sessions/{id}/export` | Export a conversation |
| POST | `/api/v1/chat/generate-title` | Background title generation (`TitleService`) |
| POST | `/api/v1/chat/{sessionId}/attachments` | Upload an attachment (10 MB, allow-list) |
| GET | `/api/v1/collections` | List collectives (`AgentListSelector`) |
| GET | `/api/v1/collections/{id}/items` | Filter agents by collective |
| GET | `/api/v1/macros/meta-topics` | Meta-topics for the macro keyboard |
| GET | `/api/v1/macros?all=true` | Macro sets |
| GET | `/api/v1/wiki/help?context=chat` | Help content |

All calls go through `apiClient` (`frontend/src/services/apiClient.ts`; base `VITE_API_URL` or `http://localhost:8000`; bearer token from `auth_token`; three retries).

## The header's navigation buttons

- **Ask-Exa box** — the right-most control; `ExaPromptFlyout` takes a prompt and answers it, or navigates: the `nav` / `list` / `search` / `info` / `dev` / `atlas` commands, a streaming Exa answer, and the most-used destinations. "Full page" opens the Exa page. See [[atlas/ui/components/features/agentInteraction/ExaPromptFlyout|ExaPromptFlyout]] and [[dev-notes/frontend/command-box|The Command Box]].
- **Message bell** — opens the Message Center; the unread count rides a `badge-xs` and the tooltip (`"N unread — go to message center"`), because the tiny badge alone is easy to misread while a hover-only count cannot alert anyone. The count is `selectUnreadCount` from [[atlas/ui/stores/messageStore]].
- **Sidebar toggle** — opens/closes the app navigation panel.

## Related Pages

- [[atlas/ui/pages/Sessions|Sessions]] — standalone session management over the same data.
- [[atlas/ui/pages/Macros|Macros]] — authors the macro sets and meta-topics this keyboard reads.
- [[atlas/ui/pages/CognitivePipeline|Cognitive Pipeline]] — configures the strategies behind the cognitive events.
- [[atlas/ui/pages/AgentProfiles|Agent Profiles]] — the agent objects selected here.
- [[atlas/ui/pages/TeamsManagement|Collectives]] / [[atlas/ui/pages/TeamDetail|Collective Detail]] — the agent collectives the list selector reads.
- [[atlas/ui/pages/CollectionsManagement|Collections]] — the collection data behind the collective filter.

## The prompt history

The page owns the hand-off between two sibling panels:

- **Write side** — `onSendMessage` calls `addPrompt(msg, currentSession?.id ?? null)` into [[atlas/ui/stores/promptHistoryStore]] before the real send: it records what the user asked, not what succeeded.
- **Read side** — `SessionManager` receives `onUsePrompt={setPendingPrompt}`; `ChatInterface` receives `pendingPrompt` + `onPendingPromptConsumed`, appends it to the composer and clears it. It never sends.

The composer's text state is local to `ChatInterface`, so the page is the only place the two can meet.
