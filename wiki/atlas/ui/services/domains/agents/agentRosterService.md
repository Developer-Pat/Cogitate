---
title: agentRosterService
type: atlas-service
path: frontend/src/services/domains/agents/agentRosterService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# agentRosterService

**Path**: `frontend/src/services/domains/agents/agentRosterService.ts`
**Type**: service — `class AgentRosterService`, exported as the singleton `agentRosterService` (and the class itself as `AgentRosterService`)
**Last Updated**: 2026-12-06

## Purpose

One correctly-typed agent read for a picker that must send the **backend** id: `listAgents()` returns
`{ id: number, name: string }[]`, unwrapped from the envelope `/api/v1/agents` actually answers.

It exists because the other agent client lies about its type. `domains/llm/agentService.getAgents()` is typed
`Promise<ApiResponse<AgentInfo[]>>`, but the endpoint answers `{ agents, total, page, page_size }` — so a caller
that reads `.data` as an array is handed an object. `frontend/src/providers/CognitiveHubProvider.tsx` works
around it by reading `response.data?.agents` itself; this service is the third caller's answer to that, so the
capability page's picker has one read that is right rather than another inline workaround.

## Exported API

```typescript
export interface AgentChoice { id: number; name: string }

class AgentRosterService {
  async listAgents(): Promise<AgentChoice[]>   // GET /api/v1/agents → client.data.agents ?? []
}
```

**Failure is a throw, not an empty list:** when the response carries `error`, `listAgents()` throws
`Could not list the agents — <server reason>`. A missing `agents` key (a well-formed but empty envelope) yields
`[]`. The distinction matters to the caller: an empty picker means no agents exist, a thrown error means the
read failed.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the single GET |

## Usage Example

```tsx
setAgents(await agentRosterService.listAgents())
```

## Related

- `frontend/src/pages/ProviderCapabilities.tsx` — the consumer: the capability read-out's agent picker
  (`?agent_id=<id>` on the capability endpoints), mocked in `pages/__tests__/ProviderCapabilities.test.tsx`
- `frontend/src/providers/CognitiveHubProvider.tsx` — the inline `data.agents` workaround this module replaces
  for new callers
- [[atlas/ui/services/domains/llm/agentService|agentService (llm)]] — the mistyped `getAgents()`
- [[atlas/ui/services/domains/providers/Providers Index|domains/providers]] — the fold the consumer lives in

## Deprecation / Obsolete Notes

Active — one consumer, no deprecation markers. The module has no pagination: it reads the full registry, which
is what the backend returns when `page` / `page_size` are omitted.
