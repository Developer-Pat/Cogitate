---
title: Macros
type: atlas-api
path: backend/app/api/v1/macros/router.py
category: api-atlas
order: 3
confidence: medium
verified: 2026-12-02
updated: 2026-12-02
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
| `GET` | `/` | List macro sets |
| `POST` | `/` | Create a macro set |
| `GET` | `/topics/list` | List topics |
| `GET` | `/macro-packs` | Which meta-topic feeds each surface's F keys and A keys, by install |
| `GET` | `/meta-topics` | List meta-topics |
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

## Status

**ACTIVE** — the MacroKeyboard + meta-topic switching in chat use
these endpoints.

## Related

- [[dev-notes/macros/macro-architecture|Macro Architecture (dev-notes)]]
