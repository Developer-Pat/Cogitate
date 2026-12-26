---
title: Collections
type: atlas-api
path: backend/app/api/v1/collections/router.py
category: api-atlas
order: 10
confidence: medium
verified: 2026-12-21
updated: 2026-12-21
tags: [type/api, domain/collections, status/active]
---

# Collections — API

## Purpose

User collections (groups of agents/tools/workflows).

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/collections` | List Collections |
| `POST` | `/api/v1/collections` | Create Collection |
| `GET` | `/api/v1/collections/contains/{entity_type}/{entity_id}` | Find Collections Containing Entity |
| `DELETE` | `/api/v1/collections/{collection_id}` | Delete Collection |
| `GET` | `/api/v1/collections/{collection_id}` | Get Collection |
| `PUT` | `/api/v1/collections/{collection_id}` | Update Collection |
| `GET` | `/api/v1/collections/{collection_id}/items` | Get Collection Items |
| `POST` | `/api/v1/collections/{collection_id}/items` | Add Item To Collection |
| `DELETE` | `/api/v1/collections/{collection_id}/items/{item_id}` | Remove Item From Collection |
| `GET` | `/api/v1/collections/{collection_id}/agent-owners` | The agents that own this collection as a kit |


## Uniqueness

One collection per `(user_key, name)`: `POST /api/v1/collections` and `PUT /api/v1/collections/{collection_id}` answer `409` with a plain sentence (`A collection named "<name>" already exists.`) when the name is taken — the check lives in `CollectionService` and the UNIQUE index `ix_collections_name_user` (migration `0005`) is the backstop. `POST`/`PUT /api/v1/teams` share the guard (teams are `agent`-typed collections).

## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/ui/components/features/collections/Collections Index|Collections UI]]
