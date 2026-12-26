---
title: Web
type: atlas-api
path: backend/app/api/v1/web/router.py
category: api-atlas
order: 40
confidence: medium
verified: 2026-12-21
updated: 2026-12-21
tags: [type/api, domain/web, status/active]
---

# Web — API

## Purpose

The untracked project design site: markdown pages under the root's `web/`
directory (gitignored), served with the wiki's own reader
(`backend/app/api/v1/wiki/site.py`) so a project page renders in the same
viewer at `/web/<path>` — markdown, mermaid figures, wikilinks.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/web` | The web site's index tree; an absent `web/` directory is an empty tree |
| `GET` | `/api/v1/web/{path}` | One page by its file path (without `.md`); `index`, `README`, a directory's `type: *-index` page, a recursive stem match, then `.html` |

## Status

**ACTIVE** — in use.

## Related

- [[atlas/api/routers/wiki|Wiki]] — the tracked corpus; same reader
- [[atlas/ui/pages/WikiViewer|WikiViewer]] — the one viewer both routes mount
