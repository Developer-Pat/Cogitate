---
title: apiClient
type: atlas-service
path: frontend/src/services/apiClient.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# apiClient

**Path**: `frontend/src/services/apiClient.ts`
**Type**: service — `class EnhancedApiClient`, exported as the singleton `apiClient` (named and default) and as the class itself so tests can build fresh instances

## Purpose

The one HTTP client for the backend, and the frontend's path locator for it. Every service and every direct
fetch site goes through this module: it owns the return contract
(`{ data, status, timestamp }` or `{ error, status, timestamp }`), the retry/backoff policy, the auth header,
the timeout, the SSE stream, and the backend-outage announcement.

`domains/shared/apiClient.ts` — a second client that once existed — does not exist. There is one.

## Exported API

| Method | Signature |
|---|---|
| `get<T>(endpoint, options?)` | `Promise<ApiResponse<T>>` |
| `post<T>(endpoint, data?, options?)` | `Promise<ApiResponse<T>>` |
| `put<T>(endpoint, data?, options?)` | `Promise<ApiResponse<T>>` |
| `patch<T>(endpoint, data?, options?)` | `Promise<ApiResponse<T>>` |
| `delete<T>(endpoint, options?)` | `Promise<ApiResponse<T>>` |
| `upload<T>(endpoint, formData, options?)` | `Promise<ApiResponse<T>>` — POST with a `FormData` body |
| `stream(endpoint, data?, options?)` | `Promise<Response>` — raw response, not the envelope |
| `setAuthToken(token)` / `clearAuth()` | writes / clears `localStorage['auth_token']` |

```typescript
export const API_BASE_URL = import.meta.env.VITE_API_URL || window.location.origin

interface RequestOptions extends RequestInit {
  timeout?: number                    // default 10000 ms
  retries?: number                    // default 3 — 4 total attempts
  requireAuth?: boolean               // default true
  params?: Record<string, unknown>    // merged onto any existing query string
  excludeFromOutageTracking?: boolean // telemetry opt-out
}
```

`API_BASE_URL` is a **same-origin absolute** (`window.location.origin`), never a relative base: a `/` base
turned `/api/...` into `//api/...`, a protocol-relative URL whose host is `api`. The vite proxy forwards the
same origin's `/api` to the backend.

## Data Flow / Notes

- **The clean join.** `request()` strips trailing slashes from the base and leading slashes from the endpoint
  before concatenating. `stream()` does not — it concatenates `baseUrl + endpoint` directly, so its callers
  must pass a leading slash.
- **Auth.** A `Bearer` header is added whenever `requireAuth` (default true) and a token is loaded or set.
  `requireAuth: false` is the opt-out, not a token check.
- **Status handling.** 401 with `requireAuth` clears auth, calls `useUserStore.getState().clearUser()` and
  sends the browser to `/login`, then leaves the loop. 429 waits `Retry-After` (or 1 s) and retries without
  consuming the backoff. Other non-OK statuses return an `ApiError` of `HTTP_<status>` and stop.
- **Backoff.** `min(1000 · 2^attempt, 30000)` between attempts; `AbortError` is never retried.
- **Two kinds of abort.** The client's own timeout and an external abort (a navigation cancelling in-flight
  fetches) are both `DOMException` `AbortError`, and only the first is a failure signal: a timeout counts
  toward the outage streak and logs once (`ABORTED`, `status: 0`, `details.timedOut: true`); an external
  abort returns the same shape but is silent — untracked, unlogged.
- **The outage streak.** Consecutive failures are counted; the toast fires on the **3rd** consecutive failure
  and every 5th after that, rate-limited to one per 10 s. Recovery is announced only after a streak of 3+.
  The edges are `notifyBus.error` / `notifyBus.success` through `outageGate`, which arbitrates an episode so
  the first down-detector announces and the rest stay quiet.
- **The cycle doctrine.** The logging and notification stacks import this client, so this client must not
  import them: its toast and log edges ride `notifyBus` (a leaf registered at app boot in `main.tsx`), and the
  telemetry flush opts out of outage tracking via `excludeFromOutageTracking`.
- **No interceptors.** The client has none; per-request behaviour is `RequestOptions` and the header passthrough.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `ApiResponse`, `ApiError` | `@/types` | envelope and error shapes |
| `useUserStore` | `@/stores/userStore` | `clearUser()` on 401 |
| `notifyBus` | `@/services/notifyBus` | the outage / recovery toasts, and the failure log |
| `outageGate` | `@/services/outageGate` | one announcement per outage episode |

## Consumers

**75 modules** import `services/apiClient` (test files excluded: 8 more): **23** in `services/domain/*`, **20**
in `services/domains/*`, the rest pages, components, hooks and providers. `API_BASE_URL` has 17 importers of
its own.

## Usage Example

```tsx
import { apiClient } from '@/services/apiClient'

const res = await apiClient.get<LogEntry[]>('/api/v1/logs', { timeout: 5000 })
if (res.error) return
setLogs(res.data)
```

## Related

- [[dev-notes/frontend/api-client]] — the current-state dev reference for the client's contract
- [[atlas/ui/services/notifyBus|notifyBus]] — the toast edge the client fires through
- [[atlas/ui/services/outageGate|outageGate]] — the episode gate behind those toasts
- [[atlas/ui/services/logsService|Logs Service]] — the funnel on the other side of `notifyBus.log`

## Deprecation / Obsolete Notes

Active — the only HTTP client in the frontend.
