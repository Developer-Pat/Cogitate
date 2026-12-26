---
title: ExaSchedulePanel
type: atlas-component
path: frontend/src/components/features/workflows/ExaSchedulePanel.tsx
confidence: high
updated: 2026-12-20
verified: 2026-12-20
tags: [type/component, domain/atlas-ui]
---

# ExaSchedulePanel

**Path**: `frontend/src/components/features/workflows/ExaSchedulePanel.tsx`
**Used by**: [[atlas/ui/pages/WorkflowAutomation|Workflow Automation]] page — the Triggers tab, above the trigger table

## Purpose

Ask Exa, in plain language, to set a trigger's schedule. The panel opens a WebSocket to the external-agent bridge, sends a directive that names the trigger API, streams the run back with **every tool call shown**, then reads the triggers out of the API and appends what the store now holds.

## Controls

| Control | Verb |
|---|---|
| **Prompt** (text field) + **Run** | Run is disabled while the field is empty or a run is in flight, and reads `Running…` during one. Enter in the field runs too. |
| **connected / idle** badge | The socket's state — `onopen` shows connected, `done` and `onclose` clear it. It does not track the bridge's own `ready` status. |
| Event list | Appears once there is anything to show: one line per tool call and per status, then the coalesced answer. Scrolls at a fixed height. |

## Data flow

`run()` opens `${ws|wss}://${window.location.host}/api/v1/external-agent/ws` and, on `open`, sends one `{type: 'prompt', text: directive}` message. The directive states the task, then the contract:

- call `PUT /api/v1/triggers/{trigger_id}` with `{"config": {"cron": "<5-field cron>", "timezone": "UTC"}}`;
- exactly five cron fields;
- query the RAG (`search-knowledge`) before reading source files;
- change **only** `config.cron` — not the name, description or active state.

Events handled, by `type`:

- `tool_call` — the bridge forwards the raw ACP update, so the panel pulls the name and arguments defensively (`content.toolCall` / `content.tool_call` / `content` / top-level) and otherwise prints the raw JSON, truncated. This list is the panel's guard: the user sees what was actually invoked.
- `message` — text chunks are accumulated in a ref and rendered as **one** block, so a long answer is one DOM node rather than one per chunk.
- `status` with `error` — the alert shows the message and the run ends.
- `done` — clears `busy` and `connected`, calls `onScheduled()` (the page refreshes the trigger table and bumps `TriggerManagement`'s `refreshKey`), then `verifyAfterRun()`.

`thought` chunks and the `connecting` / `ready` statuses are not rendered.

**The read-back.** `verifyAfterRun()` calls `GET /api/v1/triggers?include_inactive=true` and appends `✔ VERIFIED (read-back): name=cron · …` for every trigger carrying a string `config.cron`, or `⚠ VERIFY FAILED: …` if the read throws. It reads the whole list, not the one trigger that was asked about.

**No stop control.** The bridge accepts `cancel` and `nuke`, but the panel sends neither and sets no timeout: a hung run keeps Run in `Running…` until the socket errors or the panel unmounts. Unmounting closes the socket.

## Props Interface

```typescript
export default function ExaSchedulePanel({ onScheduled }: { onScheduled?: () => void })
```

The one consumer passes `() => { refreshTriggers(); bumpRefresh(); }`.

## State

`prompt`, `busy`, `connected`, `events` (a `{kind: 'tool' | 'text' | 'status', text}` list), `error`, `answer`, plus `wsRef`, `doneRef` and `answerRef`. No store and no service — the socket is the only transport.

## Where the cron is — and is not — checked

The directive asks for five fields, and the panel itself checks nothing — but **the write path does**:
`POST`/`PUT /api/v1/triggers` run the effective schedule config (on update, the stored config merged
with the request's) through `ScheduleConfig` — five parts AND armable (the scheduler's own
`CronTrigger` construction: an out-of-range field or an unknown timezone is refused) — and answer
**422** with the reason, so a malformed or unarmable schedule is not stored. A successful `PUT`
also re-arms the scheduler for the edited trigger (pauses it when `is_active` is false), so the
stored cron is the armed one. The panel's `✔ VERIFIED (read-back)` therefore reads a row that
passed validation and is the schedule the scheduler holds.

## Related

- [[atlas/ui/pages/WorkflowAutomation|Workflow Automation]] — host page.
- [[atlas/ui/components/features/workflows/TriggerManagement|TriggerManagement]] — the table the read-back refreshes.
- [[atlas/api/routers/triggers|Triggers API]] — the endpoint the directive names.
- [[atlas/api/routers/external-agent|External Agent API]] — the `/ws` bridge.
