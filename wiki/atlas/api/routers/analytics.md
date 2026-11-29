---
title: Analytics
type: atlas-api
path: backend/app/api/v1/analytics/router.py
category: api-atlas
order: 10
confidence: medium
updated: 2026-08-07
tags: [type/api, domain/analytics, status/active]
---

# Analytics — API

## Purpose

Cost/performance/usage analytics over usage logs.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/analytics/costs` | Get Cost Breakdown |
| `GET` | `/api/v1/analytics/performance` | Get Performance Metrics |
| `GET` | `/api/v1/analytics/usage` | Get Usage Stats |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/api/routers/providers|Providers]]
- [[atlas/ui/pages/Analytics|Analytics page]]
