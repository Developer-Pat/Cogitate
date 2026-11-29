---
title: Tool System
type: atlas-entity
path: backend/app/domain/tools/
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Tool System

## Overview

Tools give agents capabilities. Pattern: ToolDefinition →
ToolRegistry → builtin handlers → execution service, with the
registry mirrored into `tools` rows at boot (`auto_sync_tools`, then
`verify_tool_invariants` — a registered handler with no complete row
fails startup rather than a call).

**Two stores, on purpose** (`declarative.py`): `registry.py` holds
executable HANDLERS registered in code; the DB rows carry the
display/config record. `auto_sync_tools` is what puts a new handler
in the table.

## Components

- **ToolDefinition + ToolRegistry** (`registry.py`): register /
  get / get_handler / list_tools / get_all_slugs / execute_tool,
  plus the `decorator` for custom tools and `register_builtin` for
  builtins. 38 builtin tools register: 36 in `registry.py`, one
  each in `builtin/set_timer_handler.py` and
  `builtin/send_notification_handler.py`.
- **ToolExecutionService** (`execution_service.py`): resolve config
  → validate args → execute → `ToolExecutionResult`
  (`to_llm_message` / `to_user_message`).
- **ToolRegistryService / ToolCategoryService / AgentToolService**
  (`services.py`): DB CRUD for tool records, categories, and
  per-agent enablement (`agent_tools`).
- **ToolPermissionService** (`tool_permission_service.py`):
  per-tool grants plus the collection-scoped
  `default_tool_permission`.
- **grant_service.py**: the grant object for KEYED tools — the
  access an agent holds to a tool that needs a key.
- **team_tools_service.py**: team-scoped tool sets.
- **capabilities.py**: the curated capability slugs ARM reads to
  compose an orchestration (`workflow-admin`, …).
- **page_map.py**: the closed set of destinations the `open-page`
  tool may offer, kept equal to the app's routes.
- **llm_schema.py / validators.py**: the tool schema handed to an
  LLM, and argument validation.

## Details

See [[dev-notes/tools/tools-architecture]] for the full handler
catalog and [[dev-notes/tools/capability-error-handling]] for
error semantics.
