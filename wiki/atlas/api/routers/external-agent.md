---
title: External Agent
type: atlas-api
path: backend/app/api/v1/external_agent_router.py
category: api-atlas
order: 13
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/api, domain/agents, status/active, feature/external-agent]
---

# External Agent — API

> Router: `backend/app/api/v1/external_agent_router.py` — the Agent Panel's backend: activation,
> configuration, the model card, timers, and the WebSocket bridge to the ACP subprocess.
> Domain: `backend/app/domain/external_agent/` (`services.py` AcpClient, `activation.py` the
> home provisioning + the ONE model-config reader/writer, `timer_service.py`, `schemas.py`).

The agent is **included and de-activated**: an install ships with `enabled: false`, nothing is
spawned, and reaching it answers "not active" rather than a missing-binary error. Activation is
the user's decision and is never a side effect of installing.

## The endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/v1/external-agent/config` | The persisted config (activation, command, tier, caps, face, brains) |
| `PUT` | `/api/v1/external-agent/config` | Partial update; closes the running subprocess |
| `POST` | `/api/v1/external-agent/activate` | Provision the home, then turn the agent on; answers with the probe and the model offer |
| `POST` | `/api/v1/external-agent/deactivate` | Turn it off and end any live session |
| `GET` | `/api/v1/external-agent/status` | Live state: connected, enabled, runnable, blocked_reason, session, model, provider |
| `POST` | `/api/v1/external-agent/restart` | Close the subprocess; the next connection spawns fresh |
| `GET` | `/api/v1/external-agent/model` | The agent's model section + vision model + this install's offer |
| `PUT` | `/api/v1/external-agent/model` | Write model/provider/base_url/reasoning effort/vision model; 400 on an undialable provider |
| `POST` | `/api/v1/external-agent/fix-mode` | One-press permission tier change (fix on / chat off) |
| `POST` | `/api/v1/external-agent/report` | Persist a conversation report as a workflow product |
| `POST` | `/api/v1/external-agent/timer` | Set a one-shot timer |
| `GET` | `/api/v1/external-agent/timers` | The in-flight timers |
| `DELETE` | `/api/v1/external-agent/timer/{timer_id}` | Cancel a pending timer |
| `GET` | `/api/v1/external-agent/skills/{name}` | A Cogitate skill's `SKILL.md` body (consult delivery) |

Plus the streaming bridge, `WS /api/v1/external-agent/ws`, below.

## Config

### `GET /api/v1/external-agent/config`

```json
{"enabled": false, "command": "hermes acp", "cwd": "", "permission_tier": "chat",
 "max_turn_seconds": 900, "max_tool_calls_per_turn": 75, "tool_call_checkin_every": 15,
 "image": "", "brains": [{"label": "...", "model": "...", "provider": "...", "base_url": "...", "vision": false}]}
```

- `enabled` — the activation decision (see Activation below). Prefer the two verbs.
- `command` (default `hermes acp`) — shlex-split at spawn; `cwd` empty means the backend's own
  working directory.
- `permission_tier` — the 3-way write grant: `chat` (default, per-edit approval in the chat),
  `fix` (auto-approve inside `cwd`), `yolo` (auto-approve everything; the secret-file guard still
  asks for `.env`/`.ssh`/`.git`). It maps at spawn to the ACP edit-approval policy: chat→ask,
  fix→workspace_session, yolo→session. The deprecated `fix_mode` bool is a compat view (true =
  the fix tier).
- `max_turn_seconds` (default 900) — whole-turn cap; 0 = no limit. Exceeding it auto-halts the
  turn through the same two-stage path as Stop and reports `time_limit`.
- `max_tool_calls_per_turn` (default 75) — tool-call cap; 0 = no limit. Auto-halts the turn and
  reports `tool_call_limit`.
- `tool_call_checkin_every` (default 15) — every N tool calls the stream emits a `working`
  beacon; 0 = no beacons.
- `image` — the agent's chat face: an asset path (e.g. `/static/alien-rocky.png`).
- `brains` — the tested brains the page's quick-switch offers: each `{label, model, provider,
  base_url, vision}`. A config default, replaced through this endpoint; no rebuild is needed to
  offer a different brain.

### `PUT /api/v1/external-agent/config`

Partial body over the same fields (`permission_tier` wins over `fix_mode` when both arrive).
Omitted fields keep their current value. Persists under the `external_agent` key of the
`user_settings` blob and closes the running subprocess, so the next connection spawns with the
new config.

## Activation

### `POST /api/v1/external-agent/activate`

Provisions the agent's home **first** (idempotent: an edited skill or an existing config is kept)
and takes the decision last, so a home that could not be provisioned is never left switched on.
Enabling is allowed even when nothing here can run the command — the answer carries the probe
instead of refusing.

```json
{"enabled": true, "runnable": false, "blocked_reason": "'hermes' is not on PATH",
 "provisioned": ["..."], "model": null, "provider": null, "needs_model": true, "offer": {...}}
```

`offer` is THIS install's chat model, offered so the page can prefill the model card; nothing is
written on the user's behalf. 500 when the home could not be provisioned (and it was not
activated).

### `POST /api/v1/external-agent/deactivate`

Sets `enabled: false` and ends any live session — a switched-off agent keeps no subprocess and no
conversation behind the switch. Returns `{enabled, runnable, blocked_reason}`.

## Status

### `GET /api/v1/external-agent/status`

```json
{"connected": false, "enabled": false, "runnable": false, "blocked_reason": null,
 "session_id": null, "command": "hermes acp", "cwd": "", "permission_tier": "chat",
 "model": null, "provider": null, "error": null}
```

`enabled` (the user's decision) and `runnable`/`blocked_reason` (whether this box can honour it)
are separate on purpose: one cannot tell "not turned on" from "turned on, nothing here can run
it". `model`/`provider` are read from the agent's own config file. Reading status also syncs the
live client's gate as a side effect.

### `POST /api/v1/external-agent/restart`

Closes the current subprocess; the next panel open spawns fresh. Returns
`{"status": "restarted", "command": ..., "cwd": ...}`; 500 when the close failed.

## Model

The model, provider, endpoint and reasoning effort live in the agent's own
`config.yaml`, the single source of truth; the API is a view/editor of that file, and a write
closes the client so the next spawn uses the new brain. The vision model lives beside it in the
home's `.env` (`AUXILIARY_VISION_MODEL`).

### `GET /api/v1/external-agent/model`

The model section plus `vision_model` plus `offer` (this install's chat model, prefilled by the
page for one accept).

### `PUT /api/v1/external-agent/model`

Body `{model, provider, base_url?, reasoning_effort?, vision_model?}`. Returns
`{status: "updated", model, provider, reasoning_effort, vision_model}`.

- 400 when `model` or `provider` is empty, or `reasoning_effort` is not
  `none|low|medium|high|max`.
- The address is resolved from the provider registry — an explicit `base_url` wins, else the
  provider type's canonical address, else the row's own, else cleared when the client knows the
  provider, else **refused** with 400 naming what is dialable here. A model is never paired with
  a pipe that cannot serve it.

## Fix mode

### `POST /api/v1/external-agent/fix-mode`

Body `{on, permission_tier?}` — one press, no Save round-trip. An explicit tier wins; otherwise
`fix` when `on`, `chat` when off. Closes the client so the next spawn honours the new gate.
Returns `{fix_mode, granted}`. The ACP strictTools gate is the enforcement; the grant rows are
the inspectable mirror.

## Report persistence

### `POST /api/v1/external-agent/report`

Body `{title?, body}` (body = markdown, typically the panel's last reply; 400 when empty). The
report is wrapped in a `WorkflowProduct` (`product_type="exa_report"`,
`source_template="exa-panel"`) and delivered through the standard distributors (file + display +
toast), so it lands on the Workflow Products page, survives a reload, and is cleared by the same
Clear action. Returns `{product, delivery}`.

## Timers

One-shot timers so the agent can launch a long process, finish the turn, and pick up later.

| Method | Path | Body / answer |
|---|---|---|
| `POST` | `/api/v1/external-agent/timer` | `{duration_seconds, context}`; non-positive duration answers `{"error": ...}`. Returns the timer plus `ok: true` |
| `GET` | `/api/v1/external-agent/timers` | `{timers: [...]}` — the in-flight ones |
| `DELETE` | `/api/v1/external-agent/timer/{timer_id}` | `{ok, timer_id}` |

An expiry publishes `timer:<id>:fired` on the bus; the panel surfaces the CONFIRMABLE pickup —
there is no auto-fire.

## Skills

### `GET /api/v1/external-agent/skills/{name}`

Returns a Cogitate skill's `SKILL.md` body — consult-tool-injected delivery: WE read the skill and
include it in the prompt, because the external agent's own loader cannot see repo skills.

```json
{"name": "cogitate-orientation", "body": "---\nname: cogitate-orientation..."}
```

404 when the skill does not exist. Accepts the directory name (`orientation`) or the frontmatter
name (`cogitate-orientation`).

## WebSocket

### `WS /api/v1/external-agent/ws`

The Agent Panel's streaming bridge.

**Client → server**

| type | payload | notes |
|---|---|---|
| `prompt` | `{text}` | send one at a time — a second prompt while one is in flight is queued by the agent (see the prompt-queue dev note) |
| `cancel` | `{}` | **gentle stop** — `session/cancel` interrupt, auto-escalates to kill after the grace window |
| `nuke` | `{}` | **force kill** — process-group SIGKILL, immediate, no grace |
| `approval_response` | `{request_id, option_id}` | the user's decision on a pending permission request; `option_id` is one of the offered options (`allow_once`, `deny`, ...). Unknown ids are DROPPED (the request-bound security property) |

**Server → client**

| type | payload |
|---|---|
| `status` | `{status, sessionId?, message?}` — `connecting` \| `ready` \| `inactive` \| `working` \| `cancelled` \| `time_limit` \| `tool_call_limit` \| `error`. `inactive` = the agent is not activated. `cancelled` is sent ONCE per stop (a dedup flag shared by the stream loop and the halt/nuke tasks); `time_limit` / `tool_call_limit` are the caps auto-halting the turn, distinct from a user stop; `working` is the check-in beacon — mid-turn, not terminal |
| `message` | `{text: "<chunk>"}` — streamed reply chunks |
| `thought` | `{text: "<chunk>"}` — streamed thinking chunks |
| `tool_call` | `{update: {kind, locations, title, toolCallId}}` — the agent's tool use, forwarded live |
| `approval_request` | `{request: {request_id, session_id, title, tool_call_id, options, content}}` — an edit proposal with its diff; the chat renders the Approve/Deny card |
| `approval_result` | `{request_id, resolved: bool}` — the resolution ack, or a drop as stale |
| `done` | `{reply: "<full text>"}` |

On connect the server spawns the subprocess with the persisted config and waits for the
session-ready signal before accepting prompts (a prompt sent too early is silently lost).

**Halt semantics.** `cancel` is two-stage — `session/cancel` (the ACP-standard gentle interrupt)
first, then kill-by-PID if the agent ignores it past the grace window. `nuke` skips straight to
`killpg` (the process group is the spawn tag, `start_new_session`), killing the agent and its tool
children, never the backend. Both report exactly one `cancelled`. The stream loop also auto-halts
a turn that exceeds `max_turn_seconds` or reaches `max_tool_calls_per_turn` through the same path,
reporting `time_limit` / `tool_call_limit` instead. A subprocess death mid-turn ENDS the stream
(the process-exit alarm: the backend logs `EXITED unexpectedly (returncode=N)` and wakes the
stream with the closed sentinel) instead of hanging it. The receiver fully consumes
`cancel`/`nuke` (never re-queued); a queued prompt survives a gentle stop but NOT a nuke.

## Domain notes

- `AcpClient` owns ONE subprocess for the app lifetime (singleton via `get_acp_client()`), speaking
  JSON-RPC 2.0 over stdio.
- **State isolation**: a hermes-shaped command (basename `hermes`) spawns with `HERMES_HOME` = the
  project's `.hermes` — the agent's own memories, skills and config, never the operator's
  `~/.hermes`. The engine is the agent's (the ACP-agnostic boundary); the command config is the
  seam. Non-hermes commands keep their environment.
- `session/new` requires `cwd` + `mcpServers` as a **list**; `session/prompt` takes content blocks
  directly; completion is the `stopReason` result, not a status event. Events stream as
  `session/update` with `agent_message_chunk` / `agent_thought_chunk` / `tool_call`.
- **Chat authorization**: the client's read loop handles `session/request_permission` → the WS
  `approval_request` → the chat's card → `approval_response` → the ACP future resolves. See
  [[dev-notes/agents/chat-authorization|Chat Authorization]].
- **Process-exit alarm**: a pipe EOF logs the exit, ends the in-flight stream and fails the
  pending futures. See [[dev-notes/external-agent/known-issues|Exa Known Issues]].
- Fix-mode gate: `session/set_config_option(edit_approval_policy=workspace_session|ask)`, the
  tool-level enforcement. See [[dev-notes/agents/hermes|Hermes vendor note]].
