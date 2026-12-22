---
title: Macros
type: atlas-api
path: backend/app/api/v1/macros/router.py
category: api-atlas
order: 3
confidence: medium
verified: 2026-12-22
updated: 2026-12-22
tags: [type/api, domain/macros, status/active]
---

# Macros — API

> Routers: `backend/app/api/v1/macros/` — 3 modules
> (router, export_router, backup_router).
> Status: **ACTIVE** — macro sets + meta-topics power the chat
> macro keyboard + meta-topic switching.

## Purpose

Macro-set and meta-topic management: **macro sets** (grouped
prompt macros), **meta-topics** (named prompt contexts with
multiple macro sets), **search**, **export/import** (JSON, for
sharing), **templates**, and **backup/restore**.

## Endpoints

### Macro sets + meta-topics (`router.py`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | List macro sets — with `agent_id` also composes that agent's personal sets |
| `POST` | `/` | Create a macro set |
| `GET` | `/topics/list` | List topics |
| `GET` | `/macro-packs` | Which meta-topic feeds each surface's F keys and A keys, by install |
| `GET` | `/meta-topics` | List meta-topics — with `agent_id` adds the synthesized **Personal** meta topic (id `-1`, the agent's `agents/<key>/macros/` sets in order) and `personal_selection` |
| `POST` | `/agent-selection` | Write one agent's F-key selection (`agents/<key>/macro-selection.json`; body `{agent_id, meta_topic_id, set}`) |
| `GET` | `/meta-topics/{meta_topic_id}` | Get one |
| `POST` | `/meta-topics` | Create |
| `PUT` | `/meta-topics/{meta_topic_id}` | Update |
| `DELETE` | `/meta-topics/{meta_topic_id}` | Delete |
| `POST` | `/meta-topics/{meta_topic_id}/load` | Load into chat context |
| `POST` | `/meta-topics/{meta_topic_id}/save` | Save to file |
| `GET` | `/saves` | List saved meta-topics |
| `POST` | `/meta-topics/load/{folder}` | Load from file |
| `GET` | `/search` | Search macro sets |
| `GET` | `/{macro_set_id}` | Get macro set |
| `PUT` | `/{macro_set_id}` | Update macro set |
| `DELETE` | `/{macro_set_id}` | Delete macro set |

### Export/import (`export_router.py`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/macro-sets/{macro_set_id}` | Export a set |
| `GET` | `/meta-topics/{meta_topic_id}` | Export a meta-topic |
| `GET` | `/all` | Export everything |
| `POST` | `/import` | Import JSON |
| `POST` | `/macro-sets/import` | Import single set |
| `POST` | `/meta-topics/import` | Import meta-topic |
| `GET` | `/templates` | List templates |
| `GET` | `/templates/{filename}` | Get template |

### Backup (`backup_router.py`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/backup` | The latest backup's info |
| `POST` | `/backup` | Create a backup of all macro sets and meta topics |
| `POST` | `/restore` | Restore from backup |
| `DELETE` | `/backup` | Delete the backup file |

## Auth

All endpoints require an authenticated session.

## Personal macro sets (Track D)

An agent keeps its own macro sets in its workspace (`agents/<key>/macros/*.json`,
domain module `backend/app/domain/macros/personal.py`) and its F-key choice in
`agents/<key>/macro-selection.json`. With `agent_id` on the two reads the API
composes the folder into the same shapes the keyboard already reads — one
synthesized **Personal** meta topic (id `-1`) whose `topic_mappings` are the sets
in order, each `topic` namespaced `personal:<key>:<topic>` with a display `label` —
and returns `personal_selection` (`{meta_topic_id, set}`). `POST /agent-selection`
writes the selection (the user's flyout write-through and the agent's own
`personal-macros select` both land here) and announces `macro:<agent_id>:selection`.

## Status

**ACTIVE** — the MacroKeyboard + meta-topic switching in chat use
these endpoints.

## Related

- [[dev-notes/macros/macro-architecture|Macro Architecture (dev-notes)]]
