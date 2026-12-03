---
title: Cognitive Profiles
confidence: high
verified: 2026-12-02
created: 2026-07-27
updated: 2026-12-02
tags: [type/concept, domain/agents]
---

# Cognitive Profiles

## Overview

A cognitive profile is the four-part recipe an agent's chat pipeline runs: **context builder**,
**executor**, **response formatter**, and the **memory profile**. The row lives in
`cognitive_profiles`; the memory profile it points at lives in `memory_profiles`.

## The part code

Each profile has a code: `{context}-{executor}-{formatter}-{memory}`.

| Slot | Letters |
|---|---|
| context | `d` default · `m` minimal · `a` augmented · `s` skill_aware |
| executor | `d` default · `f` fast · `h` hybrid |
| formatter | `d` default · `y` direct_yield · `s` structured |
| memory | `d` default (in-memory, sliding window) · `n` stateless · `k` kv_store (sqlite, LLM compaction + fact extraction) |

## Profile catalogue

| Name | Code | Context | Executor | Formatter | Memory | Persistence |
|---|---|---|---|---|---|---|
| conversational | d-d-d-d | default | default | default | default | memory |
| quick-response | m-f-y-n | minimal | fast | direct_yield | stateless | none |
| research-std | a-h-s-d | augmented | hybrid | structured | default | memory |
| balanced-chat | d-h-d-d | default | hybrid | default | default | memory |
| code-gen | m-h-d-n | minimal | hybrid | default | stateless | none |
| research-pro | s-h-d-k | skill_aware | hybrid | default | kv_store | sqlite |
| system-admin | s-h-d-k | skill_aware | hybrid | default | kv_store | sqlite |
| chat-skill | s-h-y-n | skill_aware | hybrid | direct_yield | stateless | none |

`chat-skill` is the shallow skill-aware chat profile: the skill-aware builder, the hybrid
executor, direct output, no memory — the agent's skills are loaded into the context instead.

## Naming convention

Profiles describe **capabilities**, not agent roles.
- `research-pro` not `deep-researcher`
- `system-admin` not `system-manager`
- `balanced-chat` not `balanced-assistant`

## Related

- [[agent-orchestration]]
