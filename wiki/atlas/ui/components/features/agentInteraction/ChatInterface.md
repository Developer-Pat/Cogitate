---
title: ChatInterface
type: atlas-component
path: frontend/src/components/features/agentInteraction/ChatInterface.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/component, domain/atlas-ui]
---
# ChatInterface

**Path**: `frontend/src/components/features/agentInteraction/ChatInterface.tsx`
**Last Updated**: 2026-12-06

## Purpose

The chat composer: the textarea, attachments, macro keyboard, and the send/stop/clear controls that sit under the message stream on both the agent chat page and the Exa page. It is **presentational** — it owns the draft text, the attached files and their progress mirrors, and nothing else. Sending is delegated to `onSendMessage`; the streaming lifecycle belongs to the parent through `isStreaming` / `onStopStreaming`. It makes no API or SSE calls itself: the agent page wires streaming through `useAgentInteraction` → `useChatStreaming` → `StreamingService` → `apiClient.stream()`.

Composed children: `MacroKeyboard` (bank selectors; its `afterAKeys` slot carries the Exa toolbar), `LoadingIndicator`, `AttachmentPreview`, `BadgeButton` (clear, collapse-all, layout, attach). `ResponseStream` and `SessionManager` are **not** composed here — they are siblings the parent page renders.

The whole input widget is a page-level surface: a transparent band with a top hairline, the rounded box inside carrying `--chat-input-bg`. Both pages share it.

## Props Interface

```typescript
interface ChatInterfaceProps {
  onSendMessage: (message: string, attachments?: File[]) => void
  isStreaming: boolean
  disabled?: boolean
  placeholder?: string
  onStopStreaming?: () => void
  onToggleRightPanel?: () => void
  /** DEPRECATED(2026-09-15) — accepted, not destructured; the Deselect button moved to SessionManager's header. */
  onDeselectSession?: () => void
  onTossSession?: () => void
  agentId?: string
  /** With no active session the Toss slot renders as a second New button (blue, Toss's size) calling this. */
  hasActiveSession?: boolean
  onNewSession?: () => void
  exaConnected?: boolean
  onExaAction?: (prompt: string) => void
  exaPromptHistory?: string[]
  pendingPrompt?: string | null
  onPendingPromptConsumed?: () => void
}
```

Defaults: `disabled = false`, `placeholder = "Type your message..."`, `hasActiveSession = true`.

- `isStreaming` drives the Send/Stop swap, the `Generating...` row and the textarea's `disabled`.
- `agentId` selects the macro **surface** (`'exa'` when `agentId === 'exa'`, else `'agent'`), pushed into the macro store on mount/change.
- **The attach button is not gated.** It renders wherever the composer does: files stage in the
  composer's own state and the send resolves the active session (`useAgentInteraction.handleSendMessage`
  uploads against it), so a `sessionId` prop would guard nothing — the one that existed gated the
  paperclip out of both call sites.
- `onTossSession` hides the Toss button when absent; `onToggleRightPanel` keeps the Layout flyout rendered and disables only its "Toggle sessions panel" item ("Toggle navigation" stays live). The agent page passes both, the Exa page neither.
- **The Toss ⇄ New slot** — `hasActiveSession` + `onNewSession`: with an active session the button is Toss (red); with none it is a second New button in the Toss button's own geometry (blue, `text-primary`), calling `onNewSession` — the sidebar New button's action (`utils/newSessionFeedback.ts` holds the shared guard + toast). With no `onNewSession` it stays Toss.
- **The layout pair (2026-12-21)** — `onToggleBothPanels`, `fullScreen`, `onToggleFullScreen`: the flyout's "Toggle both panels" and "Full screen" entries. The page owns both panel states (the right panel is page-local, the rail is in `uiStore`) so it passes the actions in; the entries disable without handlers. `useChatLayout.ts` (same dir) is the companion hook both pages use — it hides both panels when both are visible and shows both otherwise, and its Full screen hides both + enters the browser's full screen mode and restores the panels on exit (control again or Escape).

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useRef`, `useEffect`, `memo`) | Hooks | Draft/attachment/collapse state, textarea auto-resize and focus, memoized export with a custom comparator |
| `useUIStore` (`stores/uiStore`) | Zustand store | `toggleSidebar` — the layout flyout's "Toggle navigation" item |
| `useChatLayout` (same dir, used by the pages) | Hook | `toggleBothPanels`, `fullScreen`, `toggleFullScreen` — the flyout's pair; reads `sidebarCollapsed` / `setSidebarCollapsed` and the page's right-panel state |
| `useSystemMacrosStore` (`stores/macroSetsStore`) | Zustand store | `metaTopics`, `selectedMetaTopicId`, `selectMetaTopic`, `macroSets` (as `macros`), `aKeysMetaTopicId`, `setSurface`, `loadMetaTopics`, `isLoadingMetaTopics`, `loadAllMacros` — feeds `MacroKeyboard`; on mount loads topics + macros and auto-selects the first `namespace === 'agent'` topic |
| `useNotificationStore` | Store | `addInfo` toasts for the collapse-all result |
| `frontendLoggingService` | Service | Trails each collapse/expand in the frontend log |
| `attachmentService` (`services/domain/AttachmentService`) | Service | `validateFile` — rejects files over 10 MB or outside the allow-list (`.md .txt .py .json .csv .yaml .yml .pdf .docx .xlsx .png .jpg .jpeg .gif .svg`); failures go to `console.error` + `alert` |
| `MacroKeyboard` (`./MacroKeyboard`) | Child | Macro/bank row; `onMacroSelect` appends to the draft; `afterAKeys` receives the Exa toolbar |
| `LoadingIndicator` (`./LoadingIndicator`) | Child | Spinner beside `Generating...` |
| `AttachmentPreview` (`./AttachmentPreview`) | Child | Chips with per-file progress, remove and summarize |
| `BadgeButton` (`@/components/ui/BadgeButton`) | UI child | Clear, collapse-all, layout and attach buttons |
| `Paperclip`, `PanelLeft`, `PanelRight`, `PanelsLeftRight`, `Columns2`, `Maximize2`, `Minimize2`, `ChevronsDownUp`, `ChevronsUpDown` (`lucide-react`) | Icons | Attach, layout flyout (single panels, both panels, full screen), collapse-all glyphs |

## Usage Example

```tsx
// pages/AgentInteraction.tsx
<ChatInterface
  onSendMessage={(msg, attachments) => {
    addPrompt(msg, currentSession?.id ?? null)   // the history-table copy, before the send
    return handleSendMessage(msg, undefined, attachments)
  }}
  isStreaming={isStreaming}
  disabled={!selectedAgent || !currentSession}
  onStopStreaming={stopStreaming}
  onDeselectSession={handleDeselectSession}
  onTossSession={handleTossSession}
  placeholder={!selectedAgent ? 'Select an agent to start chatting...' : `Message ${selectedAgent.name}...`}
  onToggleRightPanel={() => setSidebarOpen(!sidebarOpen)}
  agentId={selectedAgent?.id}
  pendingPrompt={pendingPrompt}
  onPendingPromptConsumed={() => setPendingPrompt(null)}
/>

// pages/ExaChat.tsx — the other consumer: no session controls, the Exa toolbar instead
<ChatInterface
  onSendMessage={(msg) => exaSend(msg)}
  isStreaming={exaBusy}
  disabled={!exaConnected || exaActive === false}
  onStopStreaming={exaStop}
  agentId="exa"
  exaConnected={exaConnected}
  onExaAction={exaSend}
/>
```

## State Used

Local `useState`: `inputValue` (draft; drives auto-resize, the character count and `canSend`), `attachedFiles`, `uploadProgress` (index-aligned with `attachedFiles`), `justSent` (0 ms deferred refocus after a send), `responsesCollapsed` (the collapse-all glyph direction).

Local `useRef`: `fileInputRef` (the hidden multiple-file input), `textareaRef` (auto-resize target and focus restoration).

External: `useUIStore.toggleSidebar`; the macro store fields above.

The `memo` comparator compares `isStreaming`, `disabled`, `placeholder`, `agentId`, `onSendMessage`, `onStopStreaming`, `onToggleRightPanel` — inline lambdas from the parent defeat it, which the source accepts as a trade-off.

## Controls

| Control | Behaviour |
|---|---|
| Send | Visible when not streaming; enabled by `canSend` (text or attachments, not disabled, not streaming). |
| Stop | Visible while streaming; calls `onStopStreaming`. |
| Clear (X) | Appears with any draft or attachment; empties both and refocuses. |
| Character count | The draft's length, shown left of Clear. |
| Toss / New | With an active session: Toss — `onTossSession` deletes the session and opens a fresh one with the same agent, no confirm (the blank session is the confirmation), disabled mid-stream. With no active session: New — same size, blue, calls `onNewSession` (the sidebar New button's action) when the page passes it. |
| Collapse long responses | DOM-driven: toggles every `.report-fold` except the last; the folds' actual open state picks the direction; a toast + a frontend-log entry report the result. |
| Layout flyout | Opens upward: "Toggle sessions panel" (`onToggleRightPanel`, disabled without a handler), "Toggle navigation" (`toggleSidebar`), "Toggle both panels" (`onToggleBothPanels`) and "Full screen" / "Exit full screen" (`onToggleFullScreen`, label follows `fullScreen`). |
| Attach | Always rendered; opens the hidden file input; staged files are uploaded at send; the count rides the button. |
| Exa toolbar (`afterAKeys`, Exa page only) | The commands-doc button (opens `/wiki/dev-notes/exa-commands` in a new tab), the `⚡ ACP` dropdown of 14 curated commands (disabled while offline or streaming), and the History dropdown of past prompts; both call `onExaAction`. |

## Send Flow

1. **Compose**: typing updates the draft; the textarea auto-resizes.
2. **Submit**: `Enter` without `Shift` prevents default, stops propagation (page-level shortcuts do not see it) and submits.
3. **Guard**: submit proceeds only when there is trimmed text or an attachment, and neither `disabled` nor `isStreaming`.
4. **Hand-off**: `onSendMessage(trimmed, attachments | undefined)`, then the draft, attachments and progress clear and the textarea refocuses next tick.
5. **While streaming**: textarea and Send disable; Stop, `LoadingIndicator` and `Generating...` replace them.
6. **On completion**: `isStreaming` false refocuses the textarea after 100 ms unless disabled.

## Related Components

- **Parents**: `frontend/src/pages/AgentInteraction.tsx` (with `ResponseStream` + `SessionManager`) and `frontend/src/pages/ExaChat.tsx` (with its own message list and Exa widgets).
- **Siblings**: `frontend/src/components/features/agentInteraction/ResponseStream.tsx`, `frontend/src/components/features/agentInteraction/SessionManager.tsx`.
- **Companion hook**: `frontend/src/components/features/agentInteraction/useChatLayout.ts` — the flyout's "Toggle both panels" and "Full screen" actions, used by both pages.
- **Children (same dir)**: `MacroKeyboard.tsx`, `LoadingIndicator.tsx`, `AttachmentPreview.tsx`.
- **UI**: `frontend/src/components/ui/BadgeButton.tsx`.
- **Stores**: `frontend/src/stores/uiStore.ts`, `frontend/src/stores/macroSetsStore.ts`, `frontend/src/stores/notificationStore.ts`.
- **Service**: `frontend/src/services/domain/AttachmentService.ts`.
- **Streaming chain (not imported here)**: `hooks/useAgentInteraction.ts` → `hooks/useChatStreaming.ts` → `services/domain/StreamingService.ts` → `services/apiClient.ts` (`stream()`).

## Notes

**The History tab hands a prompt over.** `pendingPrompt` plus `onPendingPromptConsumed`: an effect **appends** it to the draft (the macro-insert pattern), focuses the textarea with the caret at the end, and reports it consumed so it cannot re-append. **It never sends.** Appending rather than replacing is deliberate — a prompt is a starting point the user edits, and the composer's text state is local while the History tab lives in `SessionManager`, so the page carries the hand-off.

**`onDeselectSession` is DEPRECATED here.** The control lives in `SessionManager`'s header now; the prop stays in the interface so the page's pass-through type-checks, is not destructured, and the commented block is greppable.
