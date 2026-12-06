---
title: agentService (root)
type: atlas-service
path: frontend/src/services/agentService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# agentService (root)

**Path**: `frontend/src/services/agentService.ts`
**Type**: service — a plain exported object literal (`export const agentService = { … }`), not a class instance

## Purpose

Agent management against `/api/v1/agents`: list, read, create, update, delete, lifecycle, a connectivity test,
and the type/capability lookups. **Nothing imports it for use.** The barrel reaches it only as
`legacyAgentService`, and that name has zero consumers anywhere in `frontend/src` — see the note below before
using it.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getAgents()` | `GET /api/v1/agents` | `AgentInfo[]` |
| `getAgentById(id)` | `GET /api/v1/agents/{id}` | `AgentInfo` |
| `getAgentMetrics(id)` | `GET /api/v1/agents/{id}/metrics` | `AgentMetrics` — the id is **required** |
| `createAgent(config)` | `POST /api/v1/agents` | `AgentConfig` |
| `updateAgent(id, config)` | `PUT /api/v1/agents/{id}` | `AgentConfig` |
| `deleteAgent(id)` | `DELETE /api/v1/agents/{id}` | `{ message }` |
| `startAgent(id)` | `POST /api/v1/agents/{id}/start` | `{ message, agent }` |
| `stopAgent(id)` | `POST /api/v1/agents/{id}/stop` | `{ message, agent }` |
| `restartAgent(id)` | `POST /api/v1/agents/{id}/restart` | `{ message, agent }` |
| `testAgent(id)` | `GET /api/v1/agents/{id}/test` | `{ connected, latency? }` |
| `getAgentTypes()` | `GET /api/v1/agents/types` | `string[]` |
| `getAgentCapabilities()` | `GET /api/v1/agents/capabilities` | `Record<string, string[]>` |

## Data Flow / Notes

- **Unreachable in practice.** `services/index.ts` imports the module as `* as legacyAgentService` and exports
  that name; no file imports `legacyAgentService`. The barrel's `agentService` export is
  `services/domains/llm/agentService`, so `import { agentService } from '@/services'` (as `hooks/useAgents.ts`
  does) gets the llm service, not this one.
- **`getAgents()` declares `AgentInfo[]` against an envelope.** `/api/v1/agents` answers
  `{ agents, total, … }`, so the type is wrong here for the same reason it is wrong on the llm service — this
  copy has no consumer, so nothing observes it.
- **`createAgent` / `updateAgent` are typed `AgentConfig`,** while the response bodies are agent records; the
  two types are not the same shape.
- All methods pass straight through to `apiClient` — no normalization, no error handling, no toasts.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | every request |
| `ApiResponse`, `AgentInfo`, `AgentConfig`, `AgentMetrics` | `@/types` | return envelope and payloads |

## Consumers

None. `services/index.ts` re-exports it as `legacyAgentService`; that export is imported by nothing.

## Usage Example

```tsx
const res = await agentService.getAgents()   // dead path — prefer services/domains/llm/agentService
if (res.error) return
setAgents(res.data)
```

## Related

- [[atlas/ui/services/domains/llm/agentService|agentService (llm)]] — the live service the barrel actually
  exports as `agentService`, and what `hooks/useAgents.ts` uses
- `frontend/src/services/index.ts` — the barrel that carries this one as `legacyAgentService`

## Deprecation / Obsolete Notes

Superseded by `services/domains/llm/agentService` and kept only as the barrel's `legacyAgentService`. With no
consumers, the module is dead weight and its `getAgents()` type is unverified against the live envelope.
