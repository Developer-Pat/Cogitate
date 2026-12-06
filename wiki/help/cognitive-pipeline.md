---
title: Cognitive Pipeline
category: cognitive-pipeline
subtopic: Overview
order: 1
confidence: high
updated: 2026-12-04
verified: 2026-12-04
created: 2026-07-27
tags: [domain/help]
---

# Cognitive Pipeline

The cognitive pipeline is the message processing system that handles how agents think, reason, and respond.

## The page

Four tabs (`Configuration → Pipeline Config`):

- **Inspector** — pick a **Cognitive Profile** and read the four parts a turn with that agent runs
  with: Context Builder, Executor, Response Formatter, and the Memory Manager — the profile's linked
  memory profile (its name) and that profile's strategy (`noop` for `stateless`, for example), which is
  the value both chat paths actually read. It is read-only: nothing here is saved or sent, and a profile
  is edited in **Cognitive Profiles**. **Show pipeline indicators** puts the strategy badge in response
  footers.
- **Memory Profiles** — the table of memory strategies (name, strategy, window, persistence,
  compaction, summary) with **+ New Profile**; built-in rows are locked.
- **Cognitive Profiles** — the same table for the named profiles; built-in rows
  (`conversational`, `research-pro`) are locked, the rest can be edited or deleted.
- **Agent Memory** — one card per agent with its memory store's counts (sessions, turns, summaries,
  facts, vector turns) and **Details** / **Export**.

## Pipeline Stages

1. **Context Builder** — Assembles conversation history and relevant context
2. **Executor** — Routes to the LLM with tool access
3. **Memory Manager** — Stores/retrieves facts and conversation turns
4. **Response Formatter** — Formats the output

## Cognitive Profiles

Profiles define how an agent processes messages using a **part code** system: `{context}-{executor}-{format}-{memory}`

### Part Code Reference

A profile is written `{context}-{executor}-{format}-{memory}` — one letter per part:

| Letter | Context | Executor | Format | Memory |
|--------|---------|----------|--------|--------|
| d | default | default | default | in-memory |
| m | minimal | — | — | — |
| a | augmented | — | — | — |
| s | skill_aware | stub | structured | kv_store (sqlite) |
| f | — | fast | — | — |
| h | — | hybrid | — | — |
| y | — | — | direct_yield | — |
| n | — | — | — | none (stateless) |
| k | — | — | — | kv_store |

So `m-f-y-n` is minimal context, fast executor, direct output, no memory.

### Available Profiles

| Profile | Part Code | Use Case |
|---------|-----------|----------|
| conversational | d-d-d-d | General chat |
| quick-response | m-f-y-n | Simple Q&A |
| research-std | a-h-s-d | One-shot research |
| balanced-chat | d-h-d-d | Two-pass reasoning |
| code-gen | m-h-d-n | Code generation |
| research-pro | s-h-d-k | Deep research with persistent memory |
| system-admin | s-h-d-k | System management with persistent memory |
| chat-skill | s-h-y-n | Skill-aware shallow chat (skills in context, stateless) |

### Choosing a Profile
- **conversational** — default for most agents, good all-rounder
- **research-pro / system-admin** — when you need the agent to remember facts across sessions (SQLite-backed)
- **quick-response** — stateless, fast responses, no tool use
- **code-gen** — optimized for code output, no memory overhead

## Conduit Routing

The conduit decides how to process each message (SHALLOW by
default):

- **SHALLOW (default)** — the tool loop's result IS the answer;
  no second pass. Tool-using turns route here — the streaming
  tool loop already runs until the model writes its final text.
- **HYBRID** — only when the agent's profile uses the hybrid
  executor AND the turn asks for depth (a deep-keyword query like
  analyze/compare/why) or the first pass was cut at the output
  budget. Answer length is not a trigger. The deep pass REPLACES
  the first pass — it never appends.

## Memory Profiles

- **default** — in-memory sliding window (50 turns)
- **stateless** — no memory at all (`noop`)
- **kv_store** — SQLite-backed persistent memory with compaction and fact extraction

## Tips
- Hybrid executor enables tool use + multi-turn reasoning
- Per-agent memory requires the kv_store memory profile

## See Also
- [[concepts/cognitive-profiles|cognitive-profiles]] — Full profile catalogue
- [[diagrams/agent-pipeline-flow]] — Visual pipeline diagram
