---
title: Wiki
type: atlas-api
path: backend/app/api/v1/wiki/router.py
category: api-atlas
order: 10
confidence: medium
verified: 2026-12-02
updated: 2026-12-02
tags: [type/api, domain/wiki, status/active]
---

# Wiki — API

## Purpose

Wiki content API: index tree, help context, page content.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/wiki` | Get the wiki index tree |
| `GET` | `/api/v1/wiki/help` | Help pages for a context, by frontmatter `order` |
| `GET` | `/api/v1/wiki/search` | Search the wiki by title and content keywords |
| `GET` | `/api/v1/wiki/{path}` | One wiki page by its file path (without `.md`) |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/ui/pages/WikiViewer|WikiViewer]]
