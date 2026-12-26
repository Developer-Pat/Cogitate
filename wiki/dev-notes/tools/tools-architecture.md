---
title: Tools Architecture
type: atlas-devnote
category: tools
order: 1
confidence: medium
updated: 2026-12-15
tags: [type/dev-notes, domain/tools]
---

# Tools Architecture

## Overview

Tools give agents capabilities (web search, file ops, DB queries,
macros, etc.). Backend: backend/app/domain/tools/.

## Core model (pattern)

- **ToolDefinition** (registry.py) — schema for a tool: slug, name,
  description, argument JSON-schema (llm_schema.py), handler.
- **ToolRegistry** — singleton registry: register/unregister/get,
  list_tools, execute_tool, plus a `decorator` for registration.
  BuiltinToolRegistrar registers the built-in handlers.
- **ToolExecutionService** (execution_service.py) — the execution
  path: resolve config → validate args → execute → wrap result
  (ToolExecutionResult: to_llm_message / to_user_message /
  to_summary_message).
- **ToolCategoryService / ToolRegistryService** — CRUD for tool
  metadata + categories (DB-backed).
- **AgentToolService** — per-agent tool enablement
  (enable/disable/remove/config).
- **ToolPermissionService** — access control: per-tool permissions,
  collection-scoped permission (default_tool_permission),
  check_permission, get_accessible_tools.
- **TeamToolService** (team_tools.py) — team-scoped tool bindings.

## Built-in handlers

`builtin/` holds the tool IMPLEMENTATIONS (one module per tool family):
agent_manager, agent_select, agent_state (`update-sources` /
`update-state`), agent_beat (`update-beat`), assignment (`open-assignment` /
`add-note` / `read-assignment` / `close-assignment` — the per-assignment notebook),
consult, datetime,
delegation_logging, doc_index, doc_reader, doc_vector_store,
code_vector_store, document_manager, duckduckgo, file_info,
file_manager, jina_reader, macro_manager, provider_manager, publish,
run_post, run_python, send_notification, sequential_thinking,
set_timer, skill_reader, sqlite_query, state_dumper,
system_diagnostics, wikipedia, workflow_manager.

Several tools are registered INLINE in `registry.py` rather than as a
builtin module: `calculator`; the Exa-program tools —
`set-trigger-schedule`, `verify-trigger-config`, `verify-backend-health`,
`restart-backend` (keyed), `search-knowledge` (the RAG lookup),
`graph-query` (the topology), `delete-agent` (keyed — deactivate or
permanent scrub), `restore-agent` (keyed — the undo),
`list-archived-agents` (gras — the soft-deleted roster),
`audit-consistency` (gras — the system consistency audit),
`repair-consistency` (the repair counterpart),
`verify-http-evidence` (gras — the access-journal evidence for a claim);
`consult` (the external-agent second-opinion channel — its handler
module is `builtin/consult_handler.py`); and `open-page` (gras — a
destination in this app, resolved against the GENERATED page map; see
[[dev-notes/tools/tool-registration|Tool Registration]] for the generator,
the artifact and the sync gate).

(The inline list above is the registered surface: `line_editor`,
`clipboard`, `tavily`, `summarize_llm`, `todo`, `log_reader`,
`text_tools` and `sqlite_manager` have no module in `builtin/` and no
registered slug. `update-state`, `update-sources`, `update-beat` are
registered here and are the surface the agents subsystem's own docs
describe.)

## Agent wiring — the grant rule

**THE GRANT RULE**: an agent's surface is the tools GRANTED to the kits
it OWNS — or, owning none, the DEFAULT TOOLKIT's grants. The kits layer
is the one grant door; there is NO tier default:

- **GRAS tools** (read-only tier) — a GRAS tool nobody granted is NOT
  offered and NOT executed. "Safe" is not a grant.
- **Keyed tools** (write/admin: restart-backend, the write family) —
  granted through a kit like any other, AND the per-tool grant
  (`agent_tool_grants`, the fix-mode mechanism) is enforced at execution.
- **THE DEFAULT TOOLKIT** — the built-in tool-typed collection
  (`agent_kits/defaults.py`, seeded EMPTY at boot). An agent that owns
  NO kit reads its surface from here: zero tools in a fresh install
  until someone grants the default toolkit tools.
- **agent_tools** rows survive only as an explicit exclusion (an
  `is_enabled=0` row removes one tool from the surface) and the legacy
  per-agent link (an enabled row still passes the execution gate).
- The chat context builder uses the SAME selection
  (get_enabled_tools_for_agent) — the LLM surface and the enforcement
  cannot diverge.
- The tier is DECLARED on the tool (access_tier: gras|keyed) or
  derived from the capability; the registry definition is the tier
  surface (the DB row can lag).
- **THE KITS LAYER** — an agent OWNS its kits: the `agent_kits` JOIN
  rows (many-to-many) ∪ the singular `agents.kit_id` slot (the
  back-compat read). The surface = the UNION of all owned kits' granted
  tools (`tool_collection_permissions`), deduped — see
  `execution_service.py::_toolkit_slugs_for_agent`. Owns NO kit → the
  default toolkit's grants (zero tools); owns kits → the kits ARE the
  surface (a deliberately tool-less kit = no tools).

Tool cache: _get_cached_tools/_set_cached_tools + invalidate on
changes (AgentService).
