---
title: ResponseStream
type: atlas-component
path: frontend/src/components/features/agentInteraction/ResponseStream.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/component, domain/atlas-ui]
---
# ResponseStream

**Path**: `frontend/src/components/features/agentInteraction/ResponseStream.tsx`
**Last Updated**: 2026-12-21

## Purpose

The message **list**: the scrolling container, the auto-scroll, the mermaid pass, the fold-hover delegation and the empty state. The per-message markup — markdown, code highlighting, the copy/delete controls, tool results, the approval card and the pipeline indicator — lives in `MessageBubble`; this component keeps only what is genuinely list-level.

What it owns:

- **Auto-scroll** — the mode comes from Settings → Appearance (`appearance.chatAutoScroll`): `onDemand` (default) never chases the streaming tail by itself — a newly appended message jumps the view to it while the reader is at the bottom (that jump does not arm the follow), and the tail is followed only once the reader scrolls to the bottom or presses the **Latest** chip; the arm resets on the next turn (a new user message). `always` pins to the bottom even when scrolled away; `off` never moves the view. The **Latest** chip (bottom-centre, outside the scroll box) shows while the reader is away from the bottom and jumps + arms on press.
- **The TTS subscription** — one subscription for the whole page, handed to every bubble as `speakState` + `activeKey`; unmount cancels the queue (no zombie voices).
- **The mermaid pass** — after streaming stops and on message change, `mermaid.run()` over any unrendered `.mermaid` blocks, 100 ms after paint.
- **The fold-hover expand** — delegated at the container: hovering a collapsed `.report-fold`'s summary for 1500 ms opens it; the timer is cleared on leave, on unmount, and re-armed only for a different fold.
- **The cognitiveState hand-off** — passed to the **last** bubble only, so every other bubble's props stay referentially stable while a stream repaints the state.
- **The empty state** — two copies, picked by `hasSession`: with no session open, "No active session. Press the New button (upper right) or select a session from the session panel to get started."; with a session open but no messages yet, "No messages yet — send a message to get started." Both pages pass `hasSession` (agent: `!!currentSession`; Exa: `!!currentExaSession`).

Streaming markdown is rendered block-wise inside `MessageBubble` (`streamingMarkdown.ts` splits; each finished block is memoized). The splitter is conservative — loose lists, nested lists and any document carrying a reference definition are left whole — and only the streaming branch splits, so final output is unchanged. Design: [[dev-notes/frontend/streaming-render|Streaming Render]].

**A reply that IS a tool call written as text is not an answer.** Measured on a 1B local model
(2026-12-09): the assistant content was four lines of `{"type":"function","function":{…}}` — the tool
contract echoed as prose — and the bubble printed it as the reply. `MessageBubble` now runs
`utils/toolCallText.readToolCallText` on a finished assistant message; when the WHOLE reply parses as
one or more function-call objects it renders a warning sentence (naming the model and provider from
the message metadata, stating that nothing ran) and folds the raw text behind a closed "What the
model sent" fold. Nothing is executed and nothing is rewritten in the database — the raw text is the
record, and the detection is derived, so it survives a reload. A mixed reply (prose plus an example)
is left alone: it carries an answer.

## Props Interface

```typescript
// types/agentInteraction
export interface ResponseStreamProps {
  messages: ConversationMessage[]
  isStreaming: boolean
  /** A session is open — picks the empty-state copy (no session vs no messages yet). */
  hasSession?: boolean
  /** Chat authorization: the Approve/Deny card's resolution. */
  onExaApproval?: (requestId: string, optionId: string) => void
  /** Accepted by the type; MessageBubble renders the delete control. */
  onDeleteMessage?: (messageId: string) => void
}

// the component adds two
const ResponseStream = ({ messages, isStreaming, onExaApproval, theaterMode = false, cognitiveState, hasSession = false }: ...)
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useEffect`, `useRef`, `memo`) | Hooks | atBottom + speak state, the mermaid effects, the hover timer and the memo comparator |
| `mermaid` | Library | `mermaid.initialize({ startOnLoad: false, theme: 'dark' })`, then `run()` after streaming |
| `ttsService` | Service | `state`, `subscribe`, `activeKey`, `cancel()` — the page-wide speak controls |
| `useSettingsStore` | Store | `general.showPipelineIndicators`, `appearance.chatBubbleGhost` (handed to the bubbles) and `appearance.chatAutoScroll` (the auto-scroll mode) |
| `frontendLoggingService` | Service | Trails both mermaid passes |
| `MessageBubble` (`./MessageBubble`) | Child | Every row; receives the message, the flags and (last row only) the cognitive state |
| `CognitiveState` | Type | `services/domain/StreamingService` — the prop's shape |

## Usage Example

```tsx
// pages/AgentInteraction.tsx (ExaChat renders the same component)
<ResponseStream
  messages={messages}
  isStreaming={isStreaming}
  onExaApproval={handleApproval}
  theaterMode={theaterMode}
  cognitiveState={cognitiveState}
/>
```

## State Used

| State | Type | Purpose |
|---|---|---|
| `atBottom` | `boolean` | Whether the reader is at the bottom (within 50 px); drives the Latest chip and the append jump |
| `following` | `boolean` | `onDemand`'s arm — true once the reader scrolled to the bottom this turn; reset by a new user message |
| `suppressArmRef` | ref | Swallows the one at-bottom scroll event an unarmed append jump fires, so a jump never arms the follow |
| `speakState` | `ttsService.state` | Mirrored from the service's subscription |
| `messagesEndRef` | ref | The scroll sentinel; scrolls its nearest `.overflow-y-auto` ancestor |
| `foldHoverTimer` / `hoveredFoldRef` | refs | The 1500 ms hover-expand, one timer for the list |

The `memo` comparator compares `messages`, `isStreaming`, `theaterMode` and `cognitiveState` — the cognitive state is compared deliberately, because a late `trace_complete` that settles the indicator must still repaint.

## Related Components

- `frontend/src/components/features/agentInteraction/MessageBubble.tsx` — the row: markdown, tool results, approval card, speak and copy/delete controls, and the compact `CognitiveIndicator` on the last message.
- `frontend/src/utils/text/streamingMarkdown.ts` — the block splitter used on the streaming branch.
- `frontend/src/pages/AgentInteraction.tsx` and `frontend/src/pages/ExaChat.tsx` — the parents; both own the streaming state and pass it down.
- `frontend/src/components/features/agentInteraction/ChatInterface.tsx` — the sibling composer, not a parent.
