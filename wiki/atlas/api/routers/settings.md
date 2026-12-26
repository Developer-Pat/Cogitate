---
title: Settings
type: atlas-api
path: backend/app/api/v1/settings/router.py
category: api-atlas
order: 10
confidence: medium
updated: 2026-12-25
tags: [type/api, domain/settings, status/active]
---

# Settings — API

## Purpose

App-wide settings CRUD.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `DELETE` | `/api/v1/settings` | Delete Settings |
| `GET` | `/api/v1/settings` | Get Settings |
| `PUT` | `/api/v1/settings` | Update Settings |
| `GET` | `/api/v1/settings/limits` | Upload limits — the server's upload caps and accepted types (`UploadLimitsResponse`) |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/ui/pages/Settings|Settings page]]
