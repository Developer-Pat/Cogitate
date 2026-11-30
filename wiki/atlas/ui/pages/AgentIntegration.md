---
title: Exa Agent
type: atlas-page
path: frontend/src/pages/AgentIntegration.tsx
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/page, domain/agents, status/active, feature/external-agent]
---

# Exa Agent

**Path**: `frontend/src/pages/AgentIntegration.tsx` — route `/agent-integration`, title "Exa Config",
breadcrumb "Exa Agent". User-facing name: **Exa Agent**.

Configures and inspects **Exa** — the external consulting agent that powers the Exa chat
(`/exa`) and the chat drawer's Diagnose hand-off. Exa is an ACP-speaking external agent; the app
drives it over the external-agent channel.

## Layout

Two columns (one on narrow screens) of four cards.

### Connection

- **Activation** — Exa ships switched **off**; switching it on is this page's decision, not an
  install side effect (`POST /api/v1/external-agent/activate` / `deactivate`). Activating on a
  machine that cannot run the runtime is allowed — the user's call — but the toast carries the
  probe's verdict instead of promising a brain that will not answer.
- **Status line and session id** — the live connection state and the session (id truncated with the
  full value in a tooltip).
- **Restart agent** — closes the running subprocess; the next chat spawns fresh with the saved
  config (`POST /api/v1/external-agent/restart`). Disabled while Exa is off.

### Model

Exa's model lives in **Exa's own private config**, not in the app's provider table; this card is the
view and editor (`GET` / `PUT /api/v1/external-agent/model`).

- **The install's own answer, offered** — when this install already answers chat with a model, the
  card names it and offers **Use this model**: one press writes model, provider and base URL. Nothing
  is written until the button is pressed.
- **Brain quick-switch** — a dropdown of Exa's tested brains, which arrive with the config as
  `config.brains` (a backend default, so offering a different brain is a config change, not a
  rebuild). Picking one fills the fields and the choice is saved immediately.
- **Fields** — model, provider, base URL, and **thinking level** (`none` / `low` / `medium` / `high` /
  `max`, passed through as the provider's reasoning effort).
- **Ask** — when no model is set, `ExaModelAskDialog` asks a model to recommend one; the accept writes
  the same fields as the manual path.

### Permission tier

A three-way choice (it replaces the former `fix_mode` boolean; the backend maps it to the ACP
`edit_approval_policy`):

| Tier | What it allows |
|---|---|
| **Chat approval** | May propose edits; every one shows an Allow edit / Deny card in the chat. The granular tier. |
| **Fix mode** | May write anywhere inside its workspace without asking. Broad but scoped. |
| **YOLO** | Unrestricted; no per-edit approval (the secret-file guard still asks). The chat's break button stops it, and every action is audited. |

The active tier's card carries its own colour and badge, so the grant is visible without opening
anything.

### Configuration

- **Agent command** — the ACP backend command (default `hermes acp`). The seam for pluralising to
  other ACP-speaking agents.
- **Working directory** — where the agent runs; empty means the backend's own cwd (the project root).
- **Whole-turn time limit** — a 1–10 minute slider with the value in a tooltip; how long a single run
  may take before Exa stops it and says why (the chat shows elapsed time while working).
- **Face image** — the avatar shown in Exa's chat.
- **Save** — disabled until a field changes. The dirty check spans all five fields (command, cwd,
  tier, time limit, image). Saving PUTs the config and the running subprocess closes, so the new
  config lands on the next spawn.

## State

- `config` / `status` — loaded in parallel on mount (`getExternalAgentConfig` +
  `getExternalAgentStatus`).
- Form fields — `command`, `cwd`, `permissionTier`, `maxTurnSeconds`, `image`, initialised from the
  config.
- `exaModel` / `exaProvider` / `exaBaseUrl` / `exaEffort` — the Model card's own load, with
  `exaOffer` naming this install's chat model.
- `dirty` — the five-field comparison that enables Save.
- In-flight flags — `saving`, `restarting`, `switching`, `savingModel`.
- Outcomes surface as notification-store toasts.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET / PUT | `/api/v1/external-agent/config` | Read / write command, cwd, tier, time limit, image |
| GET | `/api/v1/external-agent/status` | Activation, runnable verdict, session id |
| POST | `/api/v1/external-agent/activate` / `deactivate` | The activation decision |
| POST | `/api/v1/external-agent/restart` | Close the subprocess |
| GET / PUT | `/api/v1/external-agent/model` | Exa's own model, provider, base URL, effort |

## Related

- [[atlas/ui/pages/ExaChat|ExaChat]] — the chat surface this configures.
- [[atlas/ui/components/features/agentInteraction/AgentPanel|AgentPanel]] — the drawer that shares the connection.
- `externalAgentService` — the API calls above.
- `app/domain/external_agent` — the backend domain (`services.py` AcpClient, `schemas.py`).
- [[dev-notes/agents/consulting-agent|Consulting Agent (dev-notes)]] — the keyboard-takeover design.
