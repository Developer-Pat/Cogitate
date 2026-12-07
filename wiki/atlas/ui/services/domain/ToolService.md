---
title: ToolService
type: atlas-service
path: frontend/src/services/domain/ToolService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# ToolService

**Path**: `frontend/src/services/domain/ToolService.ts`
**Type**: service (class + singleton; two consumers instantiate the class instead)

## Purpose

The tool registry client: list (with a 5-minute cache on unfiltered listings), read by id or slug,
create/update/delete, plus search and four convenience reads.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `listTools(filters?)` | `GET /api/v1/tools` — or `GET /api/v1/tools/search?query=…` when `query` is set | `ToolListResponse { tools, total }` |
| `getTool(toolId)` | `GET /api/v1/tools/{toolId}` | `ToolResponse` |
| `getToolBySlug(slug)` | `GET /api/v1/tools/slug/{slug}` | `ToolResponse` |
| `createTool(data)` | `POST /api/v1/tools` (201) | `ToolResponse` |
| `updateTool(toolId, data)` | `PUT /api/v1/tools/{toolId}` | `ToolResponse` |
| `deleteTool(toolId)` | `DELETE /api/v1/tools/{toolId}` (204) | `void` |
| `searchTools(query, categoryId?, limit = 20)` | `GET /api/v1/tools/search?query=…` | `ToolResponse[]` |
| `getActiveTools()` | `listTools({ is_active: true })` | `ToolResponse[]` |
| `getBuiltinTools()` | `listTools({ is_active: true })` then `is_builtin` filter | `ToolResponse[]` |
| `getToolsByCategory(categoryId)` | `listTools({ category_id, is_active: true })` | `ToolResponse[]` |
| `getToolsByTags(tags)` | `listTools({ tags, is_active: true })` | `ToolResponse[]` |
| `clearCache()` | resets the cached list | `void` |

`ToolFilters` carries `category_id`, `is_active`, `provider`, `tags`, `query`, `limit` (default 100) and
`offset`. Every mutation clears the cache.

## Data Flow / Notes

- **The cache is per instance, 5 minutes, and only for unfiltered listings.** `useCache` is
  `!category_id && !is_active && !provider && !tags && !query && offset === 0`; a cache hit returns
  `total = the cached array length`, not the backend's `total`.
- **`tags` is sent as one comma-joined parameter** (`tags=a,b`), and the response is unwrapped to
  `{ tools, total }` whichever shape arrived (`tools` or `total` may be absent from a search response).
- **`getBuiltinTools()` re-filters client-side.** It asks for active tools, then keeps `is_builtin` —
  `is_builtin` is a field of `ToolResponse`, not of `ToolFilters`, so there is no query parameter for it.
- The class exports a singleton, but two consumers call `new ToolService()`; each instance carries its
  own cache, so the app can hold several lists that diverge for up to 5 minutes.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | all requests |
| `frontendLoggingService` | `../frontendLoggingService` | cache-hit debug, info on mutations, error before rethrow |
| `@/types/tools` | import type | `ToolCreate`, `ToolUpdate`, `ToolResponse`, `ToolListResponse`, `ToolSearchResponse`, `ToolFilters` |

## Consumers

**Four files** (measured across `frontend/src`, `__tests__` excluded), and only two methods are called
anywhere:

| Consumer | Instance | Methods |
|---|---|---|
| `pages/ToolManagement.tsx` | singleton `toolService` | `listTools`, `deleteTool` |
| `components/features/agentTools/AgentToolManager/AgentToolManager.tsx` | singleton `toolService` | `listTools` |
| `components/features/collections/AddToolsToToolboxModal.tsx` | `new ToolService()` | `listTools({ is_active: true })` |
| `components/Teams/AddToolsModal.tsx` | `new ToolService()` | `listTools({ is_active: true })` |

`getTool`, `getToolBySlug`, `createTool`, `updateTool`, `searchTools`, `getActiveTools`,
`getBuiltinTools`, `getToolsByCategory`, `getToolsByTags` and `clearCache` have **no consumer** —
the tool-management page writes through its own form path, not through `createTool`/`updateTool`.

## Usage Example

```tsx
const { tools, total } = await toolService.listTools({ is_active: true })
await toolService.deleteTool(tool.id)
```

## Related

- [[atlas/ui/services/domain/AgentToolService|AgentToolService]] — per-agent enable/disable over these tools
- [[atlas/ui/services/domain/TeamToolService|TeamToolService]] — the team-level tool grants
- [[atlas/ui/services/domain/ToolPermissionsService|ToolPermissionsService]] — per-agent permission
  overrides over the same catalogue

## Deprecation / Obsolete Notes

Active — four consumers, no deprecation markers. Most of the surface (search, read-by-slug, create,
update, the category/tag convenience reads) is unused, which is a cleanup decision, not a doc fix.
