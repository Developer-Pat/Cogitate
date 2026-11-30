---
title: Tool Troubleshooting
type: atlas-devnote
category: tools
order: 3
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/tools]
---

# Tool Troubleshooting

Checklist for a tool that fails or misbehaves. Work down the list; each step names where to look.

## Quick checks

1. **Enabled for the agent?** — the `agent_tools` junction row must exist with `is_enabled=true`
   (`AgentToolService.enable_tool_for_agent`; the agent's tool panel shows the same state).
2. **Permitted?** — `ToolPermissionService.check_permission`; grants are collection-scoped with a
   `default_tool_permission` fallback.
3. **Arguments valid?** — `execution_service._validate_arguments` against the tool's JSON schema
   (`llm_schema`). A schema mismatch is a 4xx-style error, not a handler failure.
4. **Network needed?** — `wikipedia`, `duckduckgo` and `jina_reader` reach the internet; `jina_reader`
   needs an API key. The Groq/network quirk is recorded in [[help/providers-reference|the provider
   reference]] — same network layer.
5. **Store missing?** — `sqlite_query` needs a DB path, `doc_vector_store` needs the documents DB,
   `code_vector_store` needs the code index built.

## Verified failure modes

1. **Tool not enabled for the agent** — `agent_tools` row missing/disabled → "not enabled for this
   agent". Fix: enable it in the agent's tool panel or via `/api/v1/tools` grants.
2. **Tool not in the DB** — slug absent from `tools` → "not found in database". Fix: the startup
   `auto_sync_tools` upserts the registry; `verify_tool_invariants` logs any slug still missing.
3. **Execution failure** — the handler's own error, surfaced as a visible tool message. Fix: read the
   error text; retry with corrected arguments.
4. **RAG tools need their stores** — `doc_reader` needs the documents DB; `doc_vector_store` needs the
   vector index; `code_vector_store` needs the code index. A missing store is a retrieval error, not a
   tool failure. Ingest: `POST /api/v1/rag/ingest`.
5. **DB-path issues** — tools that open SQLite directly fail when the path is wrong; check the
   `data/*.db` the tool was configured with.
