---
title: ToolPermissionsService
type: atlas-service
path: frontend/src/services/domain/ToolPermissionsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# ToolPermissionsService

**Path**: `frontend/src/services/domain/ToolPermissionsService.ts`
**Type**: service (class + singleton)

## Purpose

Tool permissions by collection: read a tool's permission table, set or remove one collection's level,
check a user's level, and list the tools a user can reach. The `getAvailableCollections` helper joins
this surface to `CollectionsService` so the permissions editor can offer only collections that do not
have access yet.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getToolPermissions(toolId)` | `GET /api/v1/tools/{toolId}/permissions` | `ToolPermissionsResponse` |
| `updateToolPermissions(toolId, data)` | `PUT /api/v1/tools/{toolId}/permissions` | `ToolPermissionsResponse` |
| `setCollectionPermission(toolId, collectionId, level)` | `POST …/{toolId}/permissions/collections/{collectionId}?permission_level=…` (201) | `ToolCollectionPermission` |
| `removeCollectionPermission(toolId, collectionId)` | `DELETE …/{toolId}/permissions/collections/{collectionId}` | `void` |
| `checkPermission(toolId, userId = 'default', requiredPermission = 'read')` | `GET …/{toolId}/check?user_id=…&permission=…` | `PermissionCheckResponse` |
| `getAccessibleTools(userId = 'default', minPermission = 'read', limit = 100, offset = 0)` | `GET …/tools/accessible?…` | `AccessibleToolsResponse` |
| `getAvailableCollections(toolId)` | `listCollections({ entity_type: 'tool' })` minus the tool's current permissions | `{ id, name }[]` |

Levels are `read | execute | write | admin | deny`; the backend validates the string on the POST.

## Data Flow / Notes

- **`checkPermission` is an async request, not a local comparison.** It takes a tool id (not a level),
  defaults to user `'default'` and level `'read'`, and returns the server's `PermissionCheckResponse`.
- **`setCollectionPermission` sends the level as a query parameter with no body.** The route requires
  `permission_level`, and answers 201 even when it updated an existing row.
- **`getAvailableCollections` swallows its failures as `[]`.** A failed collection list or permission
  read reads as "every collection already has access" — the picker simply offers nothing, with the
  cause only in `console.debug`.
- **The backend exposes more than this service uses**: a permission can also be read, updated and
  deleted by its own id (`…/permissions/{permission_id}`). No frontend path calls those.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | all requests |
| `frontendLoggingService` | `../frontendLoggingService` | debug on success, error before each rethrow |
| `CollectionsService` | `./CollectionsService` (dynamic import) | the tool-collection list behind `getAvailableCollections` |
| `@/types/toolPermissions` | import type | `PermissionLevel`, `ToolPermissionsResponse`, `ToolPermissionsUpdateRequest`, `PermissionCheckResponse`, `AccessibleToolsResponse`, `ToolCollectionPermission` |

## Consumers

**One render site**, measured across `frontend/src` (`__tests__` excluded):
`components/Tools/ToolPermissionsManager.tsx` — `getToolPermissions`, `getAvailableCollections`,
`setCollectionPermission` (once to change a level, once to grant `read`),
`removeCollectionPermission`, `updateToolPermissions`.

No consumer calls `checkPermission` or `getAccessibleTools`. There is no `AccessDeniedModal` in the
tree; the component names in the older pages do not correspond to files.

## Usage Example

```tsx
const { permissions } = await toolPermissionsService.getToolPermissions(toolId)
await toolPermissionsService.setCollectionPermission(toolId, collectionId, 'execute')
await toolPermissionsService.removeCollectionPermission(toolId, collectionId)
```

## Related

- [[atlas/ui/services/domain/ToolService|ToolService]] — the catalogue these permissions attach to
- [[atlas/ui/services/domain/CollectionsService|CollectionsService]] — the collection list
  `getAvailableCollections` filters

## Deprecation / Obsolete Notes

Active — one render site, no deprecation markers. `checkPermission` and `getAccessibleTools` are
exported and unused.
