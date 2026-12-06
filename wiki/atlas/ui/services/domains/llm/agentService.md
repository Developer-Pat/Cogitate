---
title: agentService (llm)
type: atlas-service
path: frontend/src/services/domains/llm/agentService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# agentService (llm)

**Path**: `frontend/src/services/domains/llm/agentService.ts`
**Type**: service — `class AgentService implements IAgentService`, exported as the singleton `agentService` (also the file's default export)
**Last Updated**: 2026-12-06

## Purpose

The typed agent client: agent CRUD, lifecycle (start / stop / restart), a connectivity test, and the
type/capability listings. Everything goes through `/api/v1/agents` and each method returns `ApiResponse<T>`.

**This is not the `AgentService` the session and team components use.** Those import the class from
`services/domain/AgentService.ts` and instantiate it themselves (`new AgentService()`); this module is the
barrel-wired singleton. Same noun, two modules — check which one a consumer names before crediting it here.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getAgents()` | `GET /api/v1/agents` | `AgentInfo[]` |
| `getAgentById(id)` | `GET /api/v1/agents/{id}` | `AgentInfo` |
| `getAgentMetrics(id)` | `GET /api/v1/agents/{id}/metrics` | `AgentMetrics` |
| `createAgent(config)` | `POST /api/v1/agents` | `AgentConfig` |
| `updateAgent(id, config)` | `PUT /api/v1/agents/{id}` | `AgentConfig` |
| `deleteAgent(id)` | `DELETE /api/v1/agents/{id}` | `{ message }` |
| `startAgent(id)` | `POST /api/v1/agents/{id}/start` | `{ message, agent }` |
| `stopAgent(id)` | `POST /api/v1/agents/{id}/stop` | `{ message, agent }` |
| `restartAgent(id)` | `POST /api/v1/agents/{id}/restart` | `{ message, agent }` |
| `testAgent(id)` | `GET /api/v1/agents/{id}/test` | `{ connected, latency? }` |
| `getAgentTypes()` | `GET /api/v1/agents/types` | `string[]` |
| `getAgentCapabilities()` | `GET /api/v1/agents/capabilities` | `Record<string, string[]>` |

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | all requests |
| `ApiResponse`, `AgentInfo`, `AgentConfig`, `AgentMetrics` | `@/types` | types |

## Usage Example

```tsx
import { agentService } from '../services'
const agents = await agentService.getAgents()
```

## Data Flow / Notes

- The module does no transformation — backend payloads are returned as typed. Shapes come from `@/types`.
- **`getAgents()`'s type does not match the endpoint.** `/api/v1/agents` answers `AgentListResponse`
  (`{ agents, total, page?, page_size? }`, full list by default; pagination is UI opt-in), while the method is
  declared `Promise<ApiResponse<AgentInfo[]>>`. A caller reading `.data` as an array gets an object. Nothing
  mounted does today — `useAgents` is the only consumer and no page imports it — but
  `providers/CognitiveHubProvider.tsx` works around the mismatch by reading `response.data?.agents`, and
  [[atlas/ui/services/domains/agents/agentRosterService|agentRosterService]] exists as the correctly typed read
  for new callers.
- Exported from the `@/services` barrel as `agentService`, and returned by `ServiceFactory.getAgentService()`;
  `IAgentService` is re-exported as a type from the same barrel.

## Related

- `frontend/src/hooks/useAgents.ts` — the consumer: all twelve methods, through the `@/services` barrel
- `frontend/src/services/index.ts` — barrel export + `ServiceFactory.getAgentService()`
- `frontend/src/services/domain/AgentService.ts` — the other agent client: a class the session and team
  components instantiate directly (`SessionFilters`, `SessionTable`, `SessionDetailsModal`, `TeamMembersTab`);
  it is not this module
- [[atlas/ui/services/domains/llm/sessionService|sessionService (llm)]] — the sibling facade pattern

## Deprecation / Obsolete Notes

Active — one consumer (`useAgents`) plus the barrel. No deprecation markers.
