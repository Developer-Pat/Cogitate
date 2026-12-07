---
title: Team Tool Service
type: atlas-service
path: frontend/src/services/domain/TeamToolService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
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

- **There is no toolbox assignment in this service.** The module has an empty "Team Toolbox
  Management" banner (`TeamToolService.ts:404-408`) with no methods under it, and the backend has no
  `/api/v1/teams/{id}/toolboxes` route. `ToolboxAssignCreate` and `ToolboxAssignResponse` still exist
  in `types/team_tools.ts` but nothing produces them.
- **The team page's "add toolbox" path aims at the tool route.** `TeamDetail.handleAssignToolbox`
  calls `assignToolToTeam` with `tool_id: <toolbox id>, source_type: 'toolbox'`. The backend's
  `assign_tool_to_team` verifies the id against the `Tool` table first and answers 400 when it is
  not a tool — which a toolbox id never is. The handler catches and logs to the console only, so the
  modal stays open with no message.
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
| `types/team_tools` | import type | `TeamTool*`, `ToolboxAssign*` (unused), `TeamSync*`, `Team` |
| `types/collections` | import type | `Collection`, `CollectionItem`, `CollectionCreate`, `CollectionUpdate`, `CollectionItemCreate` |

## Consumers

Two pages (measured across `frontend/src`, `__tests__` excluded):

- `pages/TeamDetail.tsx` — `getTeam`, `updateTeam`, `deleteTeam`, `addMemberToTeam`,
  `removeMemberFromTeam`, `assignToolToTeam` (twice: the tool picker and the toolbox picker),
  `removeToolFromTeam`, `syncTeamTools`. Owns the tab state; the Teams components below receive
  callbacks rather than the service.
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

Active — two pages, no deprecation markers. The documented toolbox surface is absent: the types
remain, the methods and routes do not, and the page's toolbox button fails server-side without a
message.
