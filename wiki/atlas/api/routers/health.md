---
title: Health
type: atlas-api
path: backend/app/api/v1/health/router.py
category: api-atlas
order: 10
confidence: medium
updated: 2026-08-07
tags: [type/api, domain/health, status/active]
---

# Health — API

## Purpose

Liveness + comprehensive health checks.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/health` | Health Check |
| `GET` | `/api/v1/health/comprehensive` | Comprehensive Health Check |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/api/routers/providers|Providers]]
