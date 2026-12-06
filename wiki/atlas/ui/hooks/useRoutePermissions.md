---
title: useRoutePermissions
type: atlas-hook
path: frontend/src/hooks/useRoutePermissions.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useRoutePermissions

**Path**: `frontend/src/hooks/useRoutePermissions.ts`
**Type**: hook

## Purpose
Route permission helpers over `config/routes` — the routes a user may reach, a per-path check, and the route table's own `hasRoutePermission`.

## Exported API
```typescript
export const useRoutePermissions = ({
  userPermissions = [],
  isAuthenticated = true,
}: { userPermissions?: string[]; isAuthenticated?: boolean } = {}) => ({
  accessibleRoutes, navigationRoutes, canAccessRoute, hasRoutePermission,
})
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| routes, getRouteByPath, hasRoutePermission | config/routes | Route config + permission checks |

## Usage Example
```tsx
const { canAccessRoute } = useRoutePermissions()
canAccessRoute('/agents') ? <NavLink .../> : null
```

## State / Data Flow
- `accessibleRoutes` is a `useMemo` over `routes`: the `*` catch-all is dropped, `requiresAuth` is checked against `isAuthenticated`, then `hasRoutePermission(route, userPermissions)`
- `navigationRoutes` is an alias of `accessibleRoutes` (same memo result, no separate filter)
- The defaults are PERMISSIVE — no permissions and `isAuthenticated = true` admits every route
- **No consumer in the app today**: nothing imports it (only the `hooks/index.ts` barrel re-exports it), so it filters nothing at runtime

## Related
- `config/routes.ts` — the route and permission table it reads
- [[atlas/ui/components/RouteGuard/RouteGuard|RouteGuard]] — the guard that wraps the routes