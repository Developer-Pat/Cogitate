---
title: AgentPanel
type: atlas-component
path: frontend/src/components/agentPanel/AgentPanel.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/agents, status/active, feature/external-agent]
---

# AgentPanel

**Path**: `frontend/src/components/agentPanel/AgentPanel.tsx` — the external agent (Exa) chat drawer, mounted app-wide once in `App.tsx`.

Help-style right-drawer: `fixed inset-y-0 right-0`, 560 px wide capped at 90 vw, no mask and `aria-modal="false"` — the page underneath stays interactive. It talks directly to the ACP subprocess over a WebSocket (`/api/v1/external-agent/ws`) and is **not** an agent-chat client: the external agent does the thinking, the panel relays text (the thin-client rule).

## Opening

The only entry point is the global event, dispatched by `AskExaButton`:

```typescript
window.dispatchEvent(new CustomEvent('open-agent-panel', { detail: { context } }))
```

| `context` | Dispatched from | Hand-off |
|---|---|---|
| — (none) | — | Diagnose is the button; nothing is seeded |
| `setup` | Setup page | Guide through the current setup state |
| `macros` | Macros page | Generate/maintain macros, `cogitate-macro-management` embedded |
| `execution` | Workflow Execution page | Investigate the failed run's logs/traces |
| `workflow` | Workflow Templates page | Create/maintain a template, `cogitate-create-workflow` embedded |
| `agents` | — (template exists, no caller) | Create/configure agents, `cogitate-create-agent` embedded |

A context with no template in `contextTemplates` opens the panel with **nothing seeded** — the `if (tpl)`
branch — so a new door needs its template as well as its button.

A context hand-off never fires on its own: the panel surfaces it as a pending message with **Send** / **Discard**, and the next typed prompt supersedes (and discards) it.

**The chat page's Exa door is the flyout, not this panel.** `/agent-interaction` mounts `ExaPromptFlyout`
in its header — send Exa a prompt, read the streamed answer, with a "Full page" control — so the page can
already ask Exa; what it does not offer is the panel's context template, embedded skill and history. That
is deliberate: the panel's doors are the four pages that ask Exa to BUILD something (setup, macros,
workflows, execution).

Opening also marks Exa's messages read (`useMessageStore.markAllRead()`) and reads `/api/v1/external-agent/config` for the persisted fix-mode grant.

## Header

- **Title** `Exa`, a connected/offline badge (tooltip says which) and the **mode indicator** — a pulsing amber dot + `fix granted`, or a muted dot + `read-only`, tipped with what the consultant may do.
- **Diagnose** (primary, tooltip "Hand the active session to Exa — read-only diagnosis") — rendered only on a plain open (`!openContext`). It reads `activeSession`/`activeAgent` from `cognitiveHubStore`, fetches `cogitate-orientation` and `cogitate-analyze-logs` and embeds both SKILL.md bodies in the prompt (consult-tool-injected delivery — the external agent's loader cannot see repo skills), then streams a read-only investigation.
- **⋮ menu** — Copy (full transcript: user text, assistant text and every tool-activity line, clipboard with a `✓ Copied` state and a textarea `execCommand` fallback), Save (POSTs the last assistant message — skipping the `⏹ Stopped.` marker — to `/api/v1/external-agent/report`, so it appears in Workflow Products; button states `Saving… / ✓ Saved / ✗ Failed`), Clear (empties the panel thread).
- **✕** — closes the drawer, closes the socket and clears the reconnect timer.

## Messages

- User bubbles right (`bg-primary`), assistant left; assistant text renders through the shared `MarkdownText`, which splits at block boundaries and memoizes each block so a growing reply does not re-parse its finished half.
- `MessageRow` is `memo` on `(m, onConfirm, onDiscard)`; `setMessages` always spreads `prev`, so untouched rows keep identity and bail. Both handlers are `useCallback` — a fresh function prop would defeat the memo.
- Tool activity renders as plain monospace lines inside the assistant bubble; a static `▸` appears once the turn ends. No per-line spinners — one `thinking…` row carries activity, with an elapsed timer (`thinking… · 0m 07s`).
- Pending hand-offs render **Send** / **Discard** under the bubble.
- **Empty state**: "Exa — the external consulting agent." with a line about checking logs, traces and system state.

## Connection

- **Lazy**: `open()` creates the socket if none is open or the old one is closing; `close()` and unmount close it. The connection lives with the drawer's visibility.
- **Reconnect**: `ws.onclose` schedules an exponential backoff (`backoffDelay`, 1 s doubling, 15 s cap) while the drawer is open; the counter resets on the server's `ready`, not on open (open runs for scheduled reconnects too, so resetting there pinned the delay at 1 s).
- **The inactive latch**: an `inactive` status means Exa is switched off; it reports once (`addError('Exa', …)`), stops the spinner and **refuses reconnects** so the gate cannot repeat its sentence every second. A user open lifts the latch.
- **Silent recovery**: `onerror` only flips the badge — the offline badge is the honest state signal, a toast per blip was noise.
- No `useEffect` writes state during render; the reconnect callback reaches `open` through `openRef` to break the dependency cycle.

### WS message handling

| Type / status | Effect |
|---|---|
| `status: ready` | Connected; backoff + latch reset; a pending context is surfaced (never auto-fired) |
| `status: cancelled` | Clears busy, marks activity done, appends one `⏹ Stopped.` |
| `status: time_limit` | Clears busy, explains the whole-turn cap and the remedy |
| `status: tool_call_limit` | Clears busy, explains the tool-call cap |
| `status: working` | A `⏳ <message>` beacon replaces the previous one on the current assistant row |
| `status: inactive` | The gate above |
| `status: error` | `addError('Agent Panel', message)`, clears busy |
| `tool_call` | Appends the tool title to the current assistant row (last 200 kept) |
| `message` | Appends text to the current assistant row, or starts one |
| `done` | Clears busy, seals the row, then **reconciles from the DB**: re-loads the session named in `sessionId` and replaces the view — the conversation cannot vanish through a stream hiccup |

### Halt path

- **Stop** (red, replaces Send while busy) sends `{type:'cancel'}` — the gentle interrupt; the backend escalates to kill-by-PID after its grace window. It is never disabled by a busy or input-freeze state.
- **⚠ Force Kill** (danger row, present whenever connected) sends `{type:'nuke'}` — process-group SIGKILL of the agent and its children after a two-click confirm. The only reliable way to clear a queued prompt (a fresh session has an empty queue).
- A synchronous `busyRef` (set before the WS write) blocks a second prompt in the same tick; typed prompts and Diagnose both supersede a pending hand-off.

## Thread History

On mount the panel loads the newest session with no `agentId` (the external surface) and its messages as the initial bubbles — sorted by `updatedAt`, falling back to the numeric id when the backend's timestamp arrives as a non-Date. The merge is `prev.length ? prev : history`, so a load that resolves after the user's first send never clobbers it.

## Timer Pickups

The panel subscribes to the event bus's `timer:*` topics. A fired timer surfaces as a pending message (`⏰ The timer fired — <context>`) whose prompt asks Exa to read the results, give the digest and clean up; the user sends or discards it (no auto-fire).

## Related

- `frontend/src/components/agentPanel/AskExaButton.tsx` — the opener; dispatches the event with its `context`.
- `frontend/src/App.tsx` — mounts `<AgentPanel />` once.
- [[atlas/ui/pages/AgentIntegration|Exa Agent]] — the config page (command/cwd/restart/fix-mode grant)
- [[atlas/ui/pages/Macros|Macros]] — an Ask Exa hand-off surface
- [[dev-notes/agents/consulting-agent|Consulting Agent (dev-notes)]] — the keyboard-takeover design
- [[dev-notes/agents/hermes|Hermes (vendor note)]] — protocol quirks, the edit-approval gate, the halt path and the prompt queue
- [[atlas/api/routers/external-agent|External Agent API]] — the WS protocol (`prompt`/`cancel`/`nuke`) and the skills endpoint
- `backend/app/domain/external_agent/` — AcpClient and the WS bridge
