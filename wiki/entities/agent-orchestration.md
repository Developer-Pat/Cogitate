---
title: Agent Orchestration
type: atlas-entity
path: backend/app/domain/agents/ + backend/app/api/v1/agents/
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Agent Orchestration

## Overview

Agents are the core actors: provider+model pairing, cognitive
profile, enabled tools, health state, and a workspace on storage.
Domain: `AgentService` (`domain/agents/services.py`); API:
`api/v1/agents/` (router, templates_router, provisioning_router).

## Key concepts

- **The repository seam** — `AgentRepository` (ABC) +
  `DiskAgentRepository` + the factory in `repository.py`: the
  create/delete/resolve/agent_workspace/select/list_deleted/restore
  contract. The fork boundary: a DB implementation swaps in behind
  the same contract. The workspace folder is found by the
  `workspace_key` column, never by a filesystem scan.
- **Profiles** — capability-based cognitive profiles
  (`cognitive_profile_id` FK): research-pro, research-std, code-gen
  (deep); quick-response, conversational, chat-skill (shallow);
  balanced-chat, system-admin (balanced). `selection_service
  .depth_family()` is the one map the UI chip and the selection
  share.
- **Workspace** (`workspace.py`) — `agents/<workspace_key>/` with a
  DERIVED `agent.json` (regenerable from the row), `persona.md`,
  skills. Deep vs shallow is derived from the workspace, never a
  flag.
- **Provisioning** — `POST /api/v1/agents/{name}/provision` +
  status/archive (`provisioning_router.py`); full provision creates
  the memory DBs and registers the agent.
- **Templates** — system starters plus save-as-template / apply
  (`templates_router.py`).
- **Delete and its two halves** — soft delete archives the
  workspace (`agents/.archived/`, never hard-deleted) and keeps
  execution history; `purge.py` is the irreversible scrub, caller
  gated.
- **Health** — `AgentService.health_for_agents` derives ok / warn /
  fail from `usage_logs` (consecutive failures, last error);
  dismissal acknowledges past failures until the next one. The
  sweep's `scripts/core/check_agent_health.py` uses the same logic,
  so UI badges match sweep findings.
- **Shipped agents** — `backend/templates/agents/chester/` holds the
  tracked package a fresh install seeds from (`shipped.py`, Chester only);
  Bob and Lois are package repos named by the desk's catalog;
  `export_service.py` round-trips an agent as JSON.
- **Selection** — `selection_service.py` (the ARM cards: depth,
  competence, spec, capability) is what the selection surface reads
  when composing an orchestration.
- **Multi-agent** — `chat_delegate` (read-only agent-to-agent),
  teams (agent groups), agent_lists, agent packages
  (`agent_registry`), delegation logging.

See [[dev-notes/agents/agent-lifecycle]] and
[[dev-notes/agents/multi-agent-chat]].
