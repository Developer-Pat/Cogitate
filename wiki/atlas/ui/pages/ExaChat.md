---
title: ExaChat
type: atlas-page
path: frontend/src/pages/ExaChat.tsx
category: pages
order: 12
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/ui, domain/external-agent]
---

# ExaChat — the Exa Agent page

The system agent's chat surface (`frontend/src/pages/ExaChat.tsx`, route `/exa`, title "Exa Agent",
`requiresAuth: true`). Exa is an external ACP agent operated through its own first-class channel —
no agent-chat bridge. The page composes `ChatInterface` (with `agentId="exa"`), `ResponseStream`,
`SessionManager` (`variant="exa"`) and the trace overlay.

## The header

- The **Exa face** — the image from Exa's own config (set on [[atlas/ui/pages/AgentIntegration|the Exa Config page]]).
- The **status dot + line** — connected / offline; the line reads `working…` while a turn runs.
- The **sessions-panel toggle** — the collapsible right sidebar.
- The **message-button** — opens the Message Center through the cross-tab navigation service
  (`navigateTo('messages')`), not an in-page route.
- **Reset** (pill, two-click confirm) — the new-chat rotation: `/new` to the runtime plus a fresh
  session. It clears the conversation; Exa's persistent memory survives it.
- **Help** — the wiki help `exa-agent` context.

## The socket, the policy, and the activation gate

The page's WebSocket is `/api/v1/external-agent/ws` (the ACP-direct channel). Its reconnect rule is a
shared module, `services/exaSocketPolicy`:

- **Backoff** — `backoffDelay(attempt)` = `1s` doubling, capped at `30s`.
- **The counter resets only when the server says `ready`** — a socket that opens and dies immediately
  still backs off, rather than retrying every second.
- **`inactive` is a state, not a blip** — when Exa is switched off the server answers
  `{type:'status', status:'inactive'}` and closes; `shouldReconnectOnClose` refuses to reopen, and the
  page renders the state once instead of a toast per attempt.

While Exa is inactive the input is disabled and its placeholder says so ("Exa is not active — activate
it to chat"), with the activation's `blocked_reason` (a missing runtime) available beside it; a
disconnected socket reads "Connecting to Exa…".

## The long-response fold

From `MessageBubble`: a response longer than **600 characters** (`REPORT_FOLD_THRESHOLD`) renders in a
`<details class="report-fold">` whose summary reads *"Response (N chars) — click to collapse"*. The
fold is **open** — the text is never hidden while it streams or after — and it exists so the reader can
collapse a long answer by hand. `ResponseStream` adds hover-expansion for a collapsed fold elsewhere on
the page (the Thinking / Tools folds keep the same `<details>` idiom).

## The Speak affordance

Each assistant response carries a **Speak** control. `ttsService` is the ONE transport: it asks the
backend's configured TTS provider (piper offline / edge online) and plays the returned wav through a
single `HTMLAudioElement`. The service owns playback state (`idle` / `playing` / `paused`) and the
page's controls render from it; one voice at a time — a new Speak cancels the current. The page
re-reads its TTS config when it becomes visible again, so a change made on the Speech tab lands
without a reload.

## The conversation

The page reopens onto the last Exa session (localStorage-remembered id), loads its messages, and
streams replies over the page's own WebSocket. Messages persist through the sessions' message
endpoint, in `source='exa'` sessions — separate from the agent chat's sources. The page's own bubble
state rides `exa-chat-bubbles` (localStorage), so a reload restores the conversation; last writer wins
across tabs. The ws effect binds **once** — `persistMessage` reads the session id from a ref, so
switching sessions does not close and reopen the socket.

Two collapsible folds render per assistant message:

- **Thinking** — the chain-of-thought (`thought` events, the ACP adapter's `agent_thought_chunk`),
  accumulated into the message's reasoning metadata.
- **Tools (N)** — the tool-call titles (`tool_call` events) with the live count.

## The input — the shared ChatInterface, derived from `agentId === 'exa'`

The Exa page renders the same `ChatInterface` as the agent chat and passes `agentId="exa"`,
`exaConnected`, `onExaAction`, `exaPromptHistory` and `onToggleRightPanel`; the surface derives
everything Exa-specific from that id, and keeps its own F-topic / A-source selections (the
`:exa`-suffixed localStorage keys).

- **The macro keyboard row** — F1-F5 / M1-M5 / the F selector / A1-A5 (the action-key bank) / the A
  selector.
- **The ACP trio after the A selector** — the commands-doc button (opens the
  `/wiki/dev-notes/exa-commands` reference in a new tab), **⚡ ACP** (the agent's slash-commands —
  `/help`, `/skills`, `/config`, `/status`, `/memory`, `/sessions` — sent over the ws), and
  **History** (the session's past prompts; a click re-sends). They ride the A-unit, never orphaned onto
  their own line.
- **No Attach** — attachment needs a `sessionId`, which the Exa page never passes.
- **The send column** — Send on top; **Collapse long responses** and the layout controls under it; the
  Layout flyout's session-panel item toggles the page's sidebar. **Stop** appears there only while
  streaming.

## The bus pickups

- **Timer** — the page hears `timer:*` events and surfaces a confirmable hand-off: a banner above the
  input with Send / Discard. Never auto-fired; the user's own next prompt supersedes it.
- **Swap request** — a model swap started on the provider page arrives as a stored request
  (`cogitate-swap-request` + the swap-handoff service); the page surfaces it for confirmation, the
  same banner idiom.

## The Force Kill

A slim footer under the input: **Force Kill** (two-click confirm) sends the process-group SIGKILL —
for when the gentle Stop failed. Never disabled by the busy state, and shown only while connected.

## The sessions panel

The collapsible right sidebar hosts the SHARED `SessionManager` widget with `variant="exa"` — no agent
filter, no settings tab; its New button creates the exa session directly. The page's list is its own
state (`exaSessions`, loaded from `source='exa'` on open and on session change) — no hub-store
involvement. Selecting a session loads its messages (and clears the busy flag — a view change
supersedes an in-flight turn); delete, rename and smart-rename all go through `SessionService` /
`TitleService`.

## Related

- [[atlas/ui/pages/AgentIntegration|AgentIntegration]] — the Exa Config page (activation, model, tiers,
  image).
- [[atlas/ui/components/features/agentInteraction/ChatInterface|ChatInterface]] — the shared input.
- `services/exaSocketPolicy` — the reconnect rule.
- `services/ttsService` — the Speak transport.
