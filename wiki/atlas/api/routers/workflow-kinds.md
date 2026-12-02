---
title: Workflow Kinds
type: atlas-api
path: backend/app/api/v1/workflow_kinds_router.py
category: api-atlas
order: 20
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/api, domain/workflows, status/active]
---

# Workflow Kinds — API

> Router: `backend/app/api/v1/workflow_kinds_router.py`.

## Purpose

The **kind registry** — the canonical workflow process shapes.
Kinds are CODE-DEFINED (`domain/workflows/kinds/registry.py` — the
source of truth for behavior: builder_key, input schema, product
type); the `workflow_kinds` DB table is a catalog mirror for
browsing.

Kinds are named for the PROCESS, never a persona. Templates (kinds)
are the general shapes; workflows (the `workflow_templates` rows)
are configured instances, each carrying a kind_id (the
classification lives in the `kind_id` column).

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/workflow-kinds` | List kinds — `q` (name/description substring) + `product_type` (exact match: report \| file \| index \| manifest). Returns `{kinds, total}` |
| `GET` | `/workflow-kinds/{name}` | One kind: `name`, `description`, `builder_key`, `product_type`, `inputs[]` (`name`, `type`, `description`, `default`, `required`). 404 for an unknown name |

## The 10 canonical kinds

monitor · file-processing · batch-orchestration · multi-agent ·
chain · agent-task · tag-survey · context-indexing · simple ·
system-audit

`tag-survey` is the fan-out survey: a structural dispatcher hands bounded worker
batches a corpus, each extracts tags, a collector assembles a manifest.
`system-audit` runs the consistency audit and verifies the result by re-running
it (the read-back node). Every kind declares its `builder_key`, its inputs and
its product type; the registry is the whole list.

## Auth

All endpoints require an authenticated session.

## Related

- [[atlas/api/routers/workflows|Workflows]] — the templates/instances API
- [[dev-notes/workflows/workflow-architecture|Workflow Architecture]]
