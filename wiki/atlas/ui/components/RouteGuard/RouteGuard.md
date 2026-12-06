---
title: RouteGuard
type: atlas-component
path: frontend/src/components/RouteGuard/index.tsx
confidence: high
updated: 2026-12-04
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# RouteGuard

**Path**: `frontend/src/components/RouteGuard/index.tsx`

## Purpose

**Wired and inert — nothing is refused today.** A props-driven route gate with two checks, in this order:

1. **Authentication** — when `route.requiresAuth` and `isAuthenticated` is false, it redirects to
   `/` with `state={{ from: location }}` and `replace`, so the redirect does not sit in history.
2. **Permissions** — when `route.permissions` is non-empty and the user holds **none** of them, it
   renders the Access Denied panel (or the caller's `fallback`).

The permission check is a UNION: `route.permissions.some(...)`, so any one required permission is
enough — the array is not an intersection.

## Where it is mounted

`App.tsx` wraps **every routed element** in a `RouteGuard`, and each guarded element sits in its own
page-level `ErrorBoundary` **inside** the guard — so a page that throws keeps the guard's frame. Every
route's `requiresAuth` / `permissions` metadata is consulted. It passes two constants:

```tsx
const userPermissions = ['admin', 'config_manager', 'developer'];
const isAuthenticated = true;
```

With those values the guard never refuses: the authentication branch cannot fire while
`isAuthenticated` is literal `true`, and the one route that declares `permissions` in
`config/routes.ts` declares exactly those three, which `.some()` satisfies. The gate is wired and
inert — the component's own docstring says so, and so does the metadata comment beside `RouteConfig`.

## The Access Denied panel

`min-h-64`, a warning triangle (`h-16 w-16 text-warning`), the heading `Access Denied`, "You don't
have permission to access this page.", `Required permissions: {route.permissions.join(', ')}`, and a
**Go Back** button that calls `window.history.back()`. A `fallback` prop replaces the whole panel.

## Props

```typescript
interface RouteGuardProps {
  children: React.ReactNode
  route: RouteConfig
  userPermissions?: string[]   // default []
  isAuthenticated?: boolean    // default true
  fallback?: React.ReactNode
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `Navigate`, `useLocation` | react-router-dom | Redirect target and the `from` it carries |
| `RouteConfig` | `@/config/routes` | `requiresAuth` / `permissions` metadata |

## Usage

```tsx
<RouteGuard route={route} userPermissions={perms} isAuthenticated={signedIn}>
  <PageComponent />
</RouteGuard>
```

## State

None — a pure function of its props.

## Related

- [[atlas/ui/components/RouteGuard/NavigationGuard|NavigationGuard]] — the other guard in this
  directory, for unsaved changes.
- `hooks/useRoutePermissions.ts` — a companion hook, consumed only by its own test.
