---
title: agentPackages
type: atlas-service
path: frontend/src/services/domain/agentPackages.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# agentPackages

**Path**: `frontend/src/services/domain/agentPackages.ts`
**Type**: service — an object literal exported as `agentPackagesService` (not a class, not a singleton instance)

## Purpose

The packages client. A **package** is an agent blueprint: a toolkit reference, a skillset list and an
advisory LLM contract. The service lists packages, reads one, and performs the **adopt** — copying a
package's kit, skills and spec into an agent's own fields.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `list()` | `GET /api/v1/agent-packages` | `AgentPackage[]` |
| `get(id)` | `GET /api/v1/agent-packages/{id}` | `AgentPackage \| null` |
| `adopt(agentId, packageId)` | `POST /api/v1/agents/{agentId}/adopt-package` body `{ package_id }` | `void` |

```typescript
interface AgentPackage {
  id: string; name: string; description?: string | null
  kit_id?: string | null
  skills: string[]
  llm_spec?: { kind?: string; thinking?: string; location?: string; min_context?: number } | null
  is_active?: boolean
}
```

## Data Flow / Notes

- **`list()` accepts either shape.** The response is read as `{ packages: [...] }` **or** a bare array,
  and anything else becomes `[]`. A failed read is indistinguishable from an empty catalogue.
- **`get()` returns `null` on a missing body** — its `try/catch` cannot fire for a transport failure,
  because `apiClient` resolves an error envelope rather than throwing; the `null` comes from the
  absent body instead.
- **`adopt()` does not inspect the response.** The POST's envelope is discarded, so the promise
  resolves whether the server copied anything or answered 4xx/5xx. Its only caller treats resolution
  as success and shows a success toast — see Consumers.
- The routes are split across two routers: packages live at `/api/v1/agent-packages`, the adopt at
  `/api/v1/agents/{agentId}/adopt-package`. The backend also exposes package create, update, delete and
  `provision`; no frontend path calls them.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | the three requests |
| `ApiResponse` | `@/types` | the generic envelope the methods cast through |

## Consumers

**One render site**, measured across `frontend/src` (`__tests__` excluded):
`components/AgentProfiles/PackageTab.tsx` — the agent's Package tab. It calls `list()` on mount and
again on every `useDomainSync('agent-package', …)` event (the packages' own CRUD elsewhere reloads
this tab's catalogue), and calls `adopt` from the confirm dialog. On resolution of the adopt it shows
"Package adopted — the kit, skills, and llm_spec are now the agent's own", then reloads the profiles
through `profileService.loadFromBackend()`.

## Usage Example

```ts
const packages = await agentPackagesService.list()
await agentPackagesService.adopt(agentId, packages[0].id)
```

## Related

- [[atlas/ui/services/domain/ProfileService|ProfileService]] — the agent's own fields the adopt writes,
  and the reload that follows it
- [[atlas/ui/services/domain/AgentKitService|AgentKitService]] — the kit a package references

## Deprecation / Obsolete Notes

Active — one tab, no deprecation markers. `get(id)` has no consumer; the tab reads the catalogue
through `list()` and adopts from the confirm dialog.
