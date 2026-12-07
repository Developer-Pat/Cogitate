---
title: AgentKitService
type: atlas-service
path: frontend/src/services/domain/AgentKitService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# AgentKitService

**Path**: `frontend/src/services/domain/AgentKitService.ts`
**Type**: service (class + singleton)

## Purpose

The frontend of the **agent_kits JOIN** — which toolkits an agent owns, and which agents own a
toolkit. A kit is a tool-typed collection, so this service spans two routers: the agent side
(attach/detach/read on the agents router) and the collection side (the owners read on the
collections router).

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getAgentKits(agentId)` | `GET /api/v1/agents/{agentId}/kits` | `KitSummary[]` |
| `attachKit(agentId, kitId)` | `POST /api/v1/agents/{agentId}/kits` body `{ kit_id }` (201) | the refreshed `KitSummary[]` |
| `detachKit(agentId, kitId)` | `DELETE /api/v1/agents/{agentId}/kits/{kitId}` (204) | `void` |
| `getKitOwners(kitId)` | `GET /api/v1/collections/{kitId}/agent-owners` | `AgentOwnerSummary[]` |

```typescript
interface KitSummary {
  id: string; name: string; description?: string | null
  color: string; icon: string
}
interface AgentOwnerSummary { id: number; name: string }
```

The response envelopes are `AgentKitsResponse { agent_id, kits }` and
`AgentOwnersResponse { kit_id, agents }`; every method returns only the list out of them.

## Data Flow / Notes

- **Attach and detach are idempotent on the server.** A repeat attach is a no-op that still answers
  201 with the refreshed list; detach answers 204 whether or not the pair existed. The client does not
  try to predict either case.
- **`getKitOwners` is tool-typed only.** The collections router raises 400 for a non-tool collection
  ("Only tool-typed collections (kits) have agent owners"), and this service surfaces that as a
  thrown error like any other.
- **A missing body reads as an empty list.** All three read paths return `response.data?.kits ?? []`
  (or `agents ?? []`): the envelope's error is thrown, but a success carrying no list is treated as
  "none owned" rather than as a failure.
- The two base paths are private constants (`/api/v1/agents`, `/api/v1/collections`); there is no
  shared prefix helper, so a route move must be edited here.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | all four requests |
| `frontendLoggingService` | `../frontendLoggingService` | Error log before each rethrow |

## Consumers

Three files, measured across `frontend/src` (`__tests__` excluded):

- `components/AgentProfiles/CollectionsTab.tsx` — the render site: `getAgentKits` for the owned
  list, `attachKit` from the picker (the picker is built from `collectionsService.listCollections({ entity_type: 'tool' })`
  minus the owned ids), `detachKit` behind a confirm.
- `pages/ToolCollectionsManagement.tsx` — `getKitOwners` once per kit on each load, merged into an
  owners map the cards render as "Owned by …". A failed owners read is swallowed: owners are
  decorative there, so the card renders without them.
- `components/features/collections/CollectionCard.tsx` — **type-only** import (`AgentOwnerSummary`).

## Usage Example

```tsx
const owned = await agentKitService.getAgentKits(agentId)
const owners = await agentKitService.getKitOwners('search-kit')
```

## Related

- [[atlas/ui/services/domain/CollectionsService|CollectionsService]] — a kit is a `'tool'`-typed
  collection; the attach picker comes from its `listCollections`
- [[atlas/ui/services/domain/AgentToolService|AgentToolService]] — the per-agent tool surface the
  kits union into

## Deprecation / Obsolete Notes

Active — one render site for the agent direction and one page for the owners direction. No
deprecation markers.
