---
title: Macro Development Workflow
type: atlas-devnote
category: macros
order: 2
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/macros]
---

# Macro Development Workflow

## Adding a macro set

1. Create the set — `POST /api/v1/macros` (the create schema carries the content and metadata).
2. Attach it to a meta topic with `POST /api/v1/macros/meta-topics`, or leave it topic-less: the topic
   listing returns both.
3. If the set ships a template file, it lives under the export/import surface
   (`GET /api/v1/macros/export-import/templates`).
4. Exercise it on the Macros page (`frontend/src/pages/Macros.tsx`).

## Endpoints, by mount

| mount | what it serves |
|---|---|
| `/api/v1/macros` | `GET` list, `POST` create |
| `/api/v1/macros/{macro_set_id}` | `GET`, `PUT`, `DELETE` |
| `/api/v1/macros/meta-topics` | list, create; `/{id}` get/update/delete; `/{id}/load`, `/{id}/save`, `/load/{folder}` |
| `/api/v1/macros/search` | `?q=` over name, topic, description and macro content |
| `/api/v1/macros/saves` | saved meta-topic folders |
| `/api/v1/macros/macro-packs` | the packaged banks |
| `/api/v1/macros/export-import` | `macro-sets/{id}`, `meta-topics/{id}`, `all`, `import`, `templates` |
| `/api/v1/macros/backup` | `GET`/`POST`/`DELETE`, and `POST .../restore` |

## Slots and topics

- A macro set carries five slots, `f1_macro` … `f5_macro`; each slot's text is the macro body.
- A meta topic groups sets through `meta_topics.topic_mappings` — a JSON array of
  `{"topic": name, "slot_start": "F6"}` objects. **`slot_start` is inside that JSON, not a column**,
  and it anchors each topic's group in the CMN address space.

## Key files

- Service: `backend/app/domain/macros/services.py` (`AgentMacroService`)
- CRUD API: `backend/app/api/v1/macros/router.py`; export/import: `export_router.py`; backup:
  `backup_router.py`
- Frontend page: `frontend/src/pages/Macros.tsx`
