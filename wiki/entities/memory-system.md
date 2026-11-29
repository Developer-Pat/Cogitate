---
title: Memory System
type: atlas-entity
path: backend/app/services/cognitive_pipeline/
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Memory System

## Overview

Multi-layered memory:

1. **Per-agent cognitive memory** —
   `agents/<workspace_key>/cognitive_memory.db`, one SQLite file per
   deep agent, built by the repository through the seam's
   `agent_workspace` (the column, never a scan).
2. **Shared cognitive memory** — `data/cognitive_memory.db`: the KV
   store's default, and the store agents used before they carried a
   workspace. Purging an agent clears its rows here too.
3. **Chat history** — `chat_sessions` + `chat_messages` in
   `cogitate.db`.
4. **Pipeline traces** — `data/pipeline_traces.db`, 30-day TTL
   enforced on write.
5. **Vector stores** — `data/system_docs_vector.db` +
   `data/system_code_vector.db` for RAG and code recall.

## Memory managers

`memory_manager.py` defines the ABC and four implementations:
`DefaultMemoryManager` (in-memory — lost on restart),
`NoopMemoryManager`, `KVStoreMemoryManager` (persistent, JSON blobs
in SQLite) and the `MemoryManagerRegistry` that resolves them per
profile. The KV store is what a deep agent uses; its
`db_path` argument is how the per-agent file replaces the shared
default.

## KV store schema (KVStoreMemoryManager)

Keys are per agent + session:

| Key | Content |
|-----|---------|
| `agent_{id}:facts` | extracted facts for the agent |
| `agent_{id}:summary:{session_id}` | per-session summary (rolling) |
| `agent_{id}:session:{session_id}` | conversation memory |

## Cognitive pipeline

`backend/app/services/cognitive_pipeline/`: `pipeline.py` +
`models.py` (`CognitiveResult`) + `trace_store.py`, with
`registry.py` holding a typed registry per component (context
builder, executor, memory manager, response formatter) that maps a
strategy name to its implementation.

A turn runs context builder → executor → memory update → response
formatter, with the profile choosing each strategy. Deep agents carry
cognitive profiles (conversational, research-std, code-gen,
system-admin…) — capability-based, not role-based (see
[[concepts/cognitive-profiles]]). Conversation compaction is its own
component (`conversation_compactor.py`, called from the chat router's
turn path, with turn state in `turn_state.py`); see
[[atlas/services/cognitive|Cognitive Services]] for the service map.
