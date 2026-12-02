---
title: Agent Packages API
type: atlas-api
path: backend/app/api/v1/agent_packages/router.py
category: api-atlas
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/api, domain/agent-packages]
---

# Agent Packages API — /api/v1/agent-packages

A package is the BLUEPRINT: a toolkit ref (`kit_id`), a recommended
skillset, and an advisory `llm_spec`. The agent owns its own copies; the
package records where they came from (`package_id` on the agent).

Schemas: `backend/app/domain/agent_packages/schemas.py`. Service:
`backend/app/domain/agent_packages/service.py`.

## The endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | /api/v1/agent-packages | Create a package — 201; 409 when the name is taken |
| GET | /api/v1/agent-packages?include_inactive=false | List, `{packages, total}` — inactive packages are hidden unless asked for |
| GET | /api/v1/agent-packages/{id} | Get one — 404 when absent |
| PUT | /api/v1/agent-packages/{id} | Update a package (partial, including `is_active`) |
| POST | /api/v1/agent-packages/{id}/provision | Provision an agent FROM the package |
| DELETE | /api/v1/agent-packages/{id} | Delete a package — 204; provisioned agents keep their OWN copies |

Every write announces `agent-package:<id>:created|updated|deleted` on the bus, so
an open page in another tab reloads.

## The adopt (the agents' side)

`POST /api/v1/agents/{agent_id}/adopt-package` with `{"package_id": "..."}` —
copies the package's `kit_id` + `skills` + `llm_spec` into the agent's OWN fields
and sets `package_id` (the provenance). See [[atlas/api/routers/agents|the agents
API]].

## The package schema

```
id: str
name: str (max 100)
description: str | null
kit_id: str | null (the toolkit ref — a tool-typed collection)
skills: list[str] (trimmed, empties dropped)
llm_spec: {kind, thinking, location, min_context, max_output} | null
is_active: bool
created_at / updated_at: datetime
```

`llm_spec` is the advisory LLM contract: `kind` = `chat` | `workflow`;
`thinking` = `none` | `low` | `medium` | `high` (declared, not measured);
`location` = `local` | `cloud` | `any`; `min_context` (int, optional prompt
floor); `max_output` (int, optional declared output budget). The provision path
reads `min_context` + `max_output` to warn when a driver's window cannot hold
prompt AND answer.

## Provision

Body `{name (required, ≤100), location?, model?, description?}` — the wizard
answers what the package does not; the package's `llm_spec` supplies the
defaults.

The flow: read the package → resolve the model (an explicit `model` wins,
otherwise the curated registry matches the spec) → resolve the PROVIDER from the
registry row that serves that model (never guessed from `location`) → create the
agent with copies of `kit_id`, `skills`, `llm_spec` and `package_id` → report the
outcome.

Response: `agent_id`, `agent_name`, `package_id`, `package_name`, `model`,
`location`, `kit_id`, `skills`, `window_note`. `window_note` is a sentence when
the chosen driver's window is too small for the spec (or is not recorded), and
`null` when it fits — the agent is created either way and the runtime clamps the
budget.

Refusals: 404 for an unknown package; 400 when the package is inactive, when no
registry model matches the spec, or when no provider serves an explicitly named
model.
