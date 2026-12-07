---
title: agentPackages
type: atlas-service
path: frontend/src/services/domain/agentPackages.ts
confidence: high
updated: 2026-12-07
verified: 2026-12-07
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
- **`adopt()` reads the response envelope.** `apiClient` resolves `{error}` rather than throwing, so
  the method rejects with the server's message on a refused POST and resolves only on a 2xx. Its only
  caller takes the rejection as its failure branch — see Consumers.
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
this tab's catalogue), and calls `adopt` from the confirm dialog. A resolved adopt shows "Package
adopted — the kit, skills, and llm_spec are now the agent's own" and reloads the profiles through
`profileService.loadFromBackend()`; a rejection shows "Package adopt failed" carrying the server's
message and leaves the confirm open.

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
