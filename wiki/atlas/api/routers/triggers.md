---
title: Triggers
type: atlas-api
path: backend/app/workflows/api/triggers_router.py
category: api-atlas
order: 10
confidence: medium
updated: 2026-12-07
verified: 2026-12-07
tags: [type/api, domain/triggers, status/active]
---

# Triggers — API

## Purpose

Workflow triggers: schedules + webhook endpoints, activate/deactivate.

## Validation

A trigger whose `trigger_type` is `schedule` has its `config` parsed through `ScheduleConfig`
(`app/domain/workflows/schemas/trigger_config.py`) on **both** create and update: `cron` must be five
parts, and a malformed one answers **422** with the reason. The update path validates the config it is
given when the effective type is `schedule` (the request's type, else the stored one); a missing trigger is
a 404 before any validation.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/triggers` | List Triggers |
| `POST` | `/api/v1/triggers` | Create Trigger |
| `GET` | `/api/v1/triggers/schedules/list` | List Schedules |
| `GET` | `/api/v1/triggers/webhooks/endpoints` | List Webhook Endpoints |
| `DELETE` | `/api/v1/triggers/{trigger_id}` | Delete Trigger |
| `GET` | `/api/v1/triggers/{trigger_id}` | Get Trigger |
| `PUT` | `/api/v1/triggers/{trigger_id}` | Update Trigger |
| `POST` | `/api/v1/triggers/{trigger_id}/activate` | Activate Trigger |
| `POST` | `/api/v1/triggers/{trigger_id}/deactivate` | Deactivate Trigger |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/api/routers/workflows|Workflows]]
- [[atlas/api/routers/webhooks|Webhooks]]
