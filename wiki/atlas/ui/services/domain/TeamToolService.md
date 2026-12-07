---
title: Team Tool Service
type: atlas-service
path: frontend/src/services/domain/TeamToolService.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/service, domain/atlas-ui]
---
# Team Tool Service

**Path**: `frontend/src/services/domain/TeamToolService.ts`
**Type**: service (class + singleton + default export, same instance)

## Purpose

Team CRUD, team membership, and the tools assigned to a team. A team **is** a collection of
`entity_type: 'agent'` (`types/collections.ts`); this service adds the team-shaped reads — one
`getTeam` that merges the team, its members and its tools — plus the tool-assignment routes and a
team→members sync.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `listTeams()` | `GET /api/v1/teams` (2-minute cache) | `Collection[]` |
| `getTeam(teamId)` | three parallel GETs (`/{id}`, `/{id}/members`, `/{id}/tools`) merged | `Team` |
| `createTeam(data)` | `POST /api/v1/teams`, payload forced to `entity_type: 'agent'` | `Collection` |
| `updateTeam(teamId, data)` | `PUT /api/v1/teams/{teamId}` | `Collection` |
| `deleteTeam(teamId)` | `DELETE /api/v1/teams/{teamId}` | `void` |
| `addMemberToTeam(teamId, data)` | `POST /api/v1/teams/{teamId}/members`, forced `entity_type: 'agent'` | `CollectionItem` |
| `removeMemberFromTeam(teamId, memberId)` | `DELETE …/{teamId}/members/{memberId}` | `void` |
| `getTeamMembers(teamId)` | `GET …/{teamId}/members` | `CollectionItem[]` |
| `getTeamTools(teamId)` | `GET …/{teamId}/tools` | `TeamTool[]` |
| `assignToolToTeam(teamId, data)` | `POST …/{teamId}/tools` | `TeamTool` |
| `updateTeamTool(teamId, toolId, data)` | `PUT …/{teamId}/tools/{toolId}` | `TeamTool` |
| `removeToolFromTeam(teamId, toolId, sourceType?)` | `DELETE …/{teamId}/tools/{toolId}` (`?source_type=` when given) | `void` |
| `syncTeamTools(teamId, agentIds?)` | `POST …/{teamId}/sync` body `{ agent_ids? }` | `TeamSyncResponse` |
| `clearCache()` | resets the teams list cache | `void` |

`Team` extends `Collection` with `members: CollectionItem[]` and `tools: TeamTool[]`. A `TeamTool`
carries `source_type: 'direct' | 'toolbox'` and `source_id`; types live in `types/team_tools.ts`.

## Data Flow / Notes

- **The toolbox pair is `assignToolboxToTeam` / `removeToolboxFromTeam`.** A toolkit (a collection with
  `entity_type: 'tool'`) goes to `POST /api/v1/teams/{id}/toolboxes` with `{collection_id, priority}`;
  the server expands its `collection_items` into one team-tool row per tool, each with
  `source_type='toolbox'` and the toolkit as `source_id`, and refuses with a 400 when it could create
  nothing (unknown collective/kit, or everything already assigned). Removal is one call —
  `DELETE /api/v1/teams/{id}/toolboxes/{collection_id}` — and a 404 when there is no such assignment.
  Both read the envelope, so a refusal rejects with the server's message.
- **The tool route stays direct-only.** `TeamToolCreate.source_type` keeps its `^(direct)$` pattern:
  the toolkit path has its own route rather than widening the single-tool one.
- **`getTeam` is all-or-nothing.** Three parallel GETs; any one error rethrows and the merged team is
  never returned. A missing tools list is *not* an error (`tools: response.data?.tools || []`).
- **Only the team list is cached** (`CACHE_TTL` 2 minutes, `const useCache = true` — a vestigial
  toggle). `createTeam`/`updateTeam`/`deleteTeam` invalidate; `getTeam` never caches.
- The backend auto-syncs an assignment to current members on `POST /tools`, so
  `assignToolToTeam` has a side effect beyond the row it returns.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | all requests |
| `frontendLoggingService` | `../frontendLoggingService` | debug on cache hits/reads, info on mutations, error before rethrow |
| `types/team_tools` | import type | `TeamTool*`, `TeamToolboxAssign` + `TeamToolboxAssignResponse`, `TeamSync*`, `Team` |
| `types/collections` | import type | `Collection`, `CollectionItem`, `CollectionCreate`, `CollectionUpdate`, `CollectionItemCreate` |

## Consumers

Two pages (measured across `frontend/src`, `__tests__` excluded):

- `pages/TeamDetail.tsx` — `getTeam`, `updateTeam`, `deleteTeam`, `addMemberToTeam`,
  `removeMemberFromTeam`, `assignToolToTeam` (the tool picker), `assignToolboxToTeam` (the toolkit
  picker), `removeToolFromTeam`, `removeToolboxFromTeam`, `syncTeamTools`. Owns the tab state; the
  Teams components below receive callbacks rather than the service.
- `pages/AgentProfiles.tsx` — `listTeams()` for the team filter dropdown.

`components/Teams/TeamToolsTab.tsx`, `TeamMembersTab.tsx`, `AddToolsModal.tsx` and
`AddToolboxesModal.tsx` do **not** import the service — they are fed by `TeamDetail`.

**No consumer:** `createTeam`, `getTeamMembers`, `getTeamTools`, `updateTeamTool`, `clearCache`.
Teams are created from `pages/TeamsManagement.tsx` through `collectionsService`, and `getTeam`
fetches members/tools itself rather than reusing the two getters.

## Usage Example

```ts
const teams = await teamToolService.listTeams()          // cached 2 minutes
const team = await teamToolService.getTeam('team-123')   // team + members + tools in one call
await teamToolService.assignToolToTeam(team.id, { tool_id: 'tool-1', source_type: 'direct', priority: 1 })
const result = await teamToolService.syncTeamTools(team.id)   // omit agentIds for all members
```

## Related

- [[atlas/ui/services/domain/CollectionsService|CollectionsService]] — the collection CRUD teams sit on
- [[atlas/ui/services/domain/ToolService|ToolService]] — the tool catalogue a team assignment names
- [[atlas/ui/services/domain/AgentToolService|AgentToolService]] — where a synced assignment lands per agent

## Deprecation / Obsolete Notes

Active — two pages, no deprecation markers. The toolkit surface the types anticipated now exists end to
end: the two methods above, the two routes, and the page's toolkit grouping with a remove-the-set
action.
