---
title: Teams
type: atlas-api
path: backend/app/api/v1/teams/router.py
category: api-atlas
order: 10
confidence: medium
updated: 2026-12-07
verified: 2026-12-07
tags: [type/api, domain/teams, status/active]
---

# Teams — API

## Purpose

Teams of agents (collectives): CRUD, members, tool assignment — direct
tools AND toolkits — and the sync that propagates a team's tools to its
members. The team→toolkit assignment was removed once as dead (the
tooling canonical upgrade) and re-opened by a ruling on 2026-12-07: a
toolkit (a collection with `entity_type: 'tool'`) expands into per-tool
`team_tools` rows carrying the toolkit as `source_id`, and the whole set
is removed as one act. `agent_tools` remains the gate on an agent's own
tool surface; the team layer is the organizational source the sync feeds
it from.

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| `GET` | `/api/v1/teams` | List Teams |
| `POST` | `/api/v1/teams` | Create Team |
| `DELETE` | `/api/v1/teams/{team_id}` | Delete Team |
| `GET` | `/api/v1/teams/{team_id}` | Get Team |
| `PUT` | `/api/v1/teams/{team_id}` | Update Team |
| `GET` | `/api/v1/teams/{team_id}/members` | Get Team Members |
| `POST` | `/api/v1/teams/{team_id}/members` | Add Member To Team |
| `DELETE` | `/api/v1/teams/{team_id}/members/{member_id}` | Remove Member From Team |
| `POST` | `/api/v1/teams/{team_id}/sync` | Sync Team Tools |
| `GET` | `/api/v1/teams/{team_id}/tools` | Get Team Tools |
| `POST` | `/api/v1/teams/{team_id}/tools` | Assign Tool To Team |
| `DELETE` | `/api/v1/teams/{team_id}/tools/{tool_id}` | Remove Tool From Team |
| `PUT` | `/api/v1/teams/{team_id}/tools/{tool_id}` | Update Team Tool |
| `POST` | `/api/v1/teams/{team_id}/toolboxes` | Assign a toolkit — expands its `collection_items` into one team-tool row per tool, `source_type='toolbox'` and `source_id` = the toolkit; 400 when nothing could be created (unknown collective/kit, or all already assigned) |
| `DELETE` | `/api/v1/teams/{team_id}/toolboxes/{collection_id}` | Remove the whole toolkit assignment (every row it created); 404 when there is none |


## Status

**ACTIVE** — core facility, in use.

## Related

- [[atlas/api/routers/agents|Agents]]
- [[atlas/ui/pages/TeamsManagement|Teams page]]
