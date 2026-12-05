---
title: userStore
type: atlas-store
path: frontend/src/stores/userStore.ts
confidence: high
verified: 2026-12-05
updated: 2026-12-05
tags: [type/store, domain/atlas-ui]
---
# userStore

**Path**: `frontend/src/stores/userStore.ts`
**Type**: store (Zustand, `devtools`; no `persist`)

## Purpose

The signed-in user and the permissions copied from the user record. It has exactly two actions — `setUser` and `clearUser`; there is no login/logout here (auth requests live in `apiClient`).

## State Shape

```typescript
interface UserStore {
  user: User | null
  permissions: string[]

  setUser: (user: User) => void
  clearUser: () => void
}
```

Initial state: `user: null`, `permissions: []`.

## Actions

| Action | Behavior |
|---|---|
| `setUser(user)` | Stores the user and copies `user.permissions` into `permissions`. |
| `clearUser()` | Sets both back to `null` / `[]`. |

## Selectors / Exports

- `useUserStore` — the store.
- `useUser()` — `state.user`.
- `usePermissions()` — `state.permissions`.
- `useUserActions()` — `{ setUser, clearUser }`.

The three selector hooks (`useUser`, `usePermissions`, `useUserActions`) have no consumers today; `services/apiClient.ts` reads the store through `getState()`.

`devtools` is named `user-store`, enabled only when `import.meta.env.DEV`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`create`) | lib | Store factory |
| `zustand/middleware` (`devtools`) | lib | Devtools integration |
| `../types` (`User`) | types | User shape (carries `permissions`) |

## Usage Example

```tsx
const user = useUser()
const { clearUser } = useUserActions()
```

## Data Flow / Notes

- `services/apiClient.ts` imports the store directly: on a **401** for an authenticated request it calls `clearAuth()`, `useUserStore.getState().clearUser()` and redirects to `/login`.
- Nothing persists: the user is re-established from the API after a reload.

## Related

- `services/apiClient.ts` — the 401 path that clears the store
