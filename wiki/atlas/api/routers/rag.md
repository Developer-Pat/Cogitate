---
title: RAG
type: atlas-api
path: backend/app/api/v1/rag/router.py
category: api-atlas
order: 10
confidence: medium
verified: 2026-12-02
updated: 2026-12-02
tags: [type/api, domain/rag, status/active]
---

# RAG — API

## Purpose

Document ingestion (wiki/entities + wiki/dev-notes), search over the index, and its health.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `POST` | `/api/v1/rag/search` | Search the RAG knowledge index |
| `GET` | `/api/v1/rag/status` | Get RAG index health stats |
| `POST` | `/api/v1/rag/ingest` | Trigger RAG documentation ingestion |
| `POST` | `/api/v1/rag/ingest/estimate` | What a run over these roots would cost — files, bytes, chunks, minutes |
| `GET` | `/api/v1/rag/ingest/status` | Poll the current ingest job status |
| `POST` | `/api/v1/rag/ingest/cancel` | Stop the run and leave a record that says so |
| `POST` | `/api/v1/rag/index/clear` | Empty the index — the destructive half of Rebuild, on its own |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[dev-notes/system-expertise/rag/rag-system|RAG System (dev-notes)]]
