---
title: MemoryProfileService
type: atlas-service
path: frontend/src/services/domain/MemoryProfileService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# MemoryProfileService

**Path**: `frontend/src/services/domain/MemoryProfileService.ts`
**Type**: service (class + singleton)

## Purpose

Memory profile CRUD — the memory dimension a cognitive profile points at: strategy, window size,
persistence backend, compaction threshold and summarization flag.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `list(includeBuiltin = true)` | `GET /api/v1/memory-profiles` (`?include_builtin=false` when the flag is false) | `MemoryProfile[]` |
| `get(id)` | `GET /api/v1/memory-profiles/{id}` | `MemoryProfile` |
| `create(data)` | `POST /api/v1/memory-profiles` | `MemoryProfile` |
| `update(id, data)` | `PUT /api/v1/memory-profiles/{id}` | `MemoryProfile` |
| `delete(id)` | `DELETE /api/v1/memory-profiles/{id}` | `void` |

The backend's `list_profiles` accepts `include_builtin` as a query parameter; the service omits it
when the argument is true.

```typescript
interface MemoryProfile {
  id: number; name: string; description?: string | null
  strategy: string; window_size: number; persistence: string
  compaction_threshold?: number | null; summarization: boolean
  config?: Record<string, unknown> | null; is_builtin: boolean
  created_at?: string | null; updated_at?: string | null
}
```

`MemoryProfileCreate` requires only `name`; every other field carries the backend's default
(`strategy: 'default'`, `window_size: 50`, `persistence: 'memory'`, `summarization: false`).
`MemoryProfileUpdate` is the all-optional twin.

## Data Flow / Notes

- Every method throws `response.error.message` on the envelope's error and logs it through
  `frontendLoggingService` before rethrowing; `delete` returns nothing.
- There is no cache and no shared state — unlike `CognitiveProfileService.getComponents()`, every
  call reaches the backend.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | Requests |
| `frontendLoggingService` | `../frontendLoggingService` | Error log before each rethrow |

## Consumers

Three render sites, all in the cognitive settings surface:

- `components/features/cognitive/MemoryProfilesTab.tsx` — `list`, `create`, `update`, `delete`
- `components/features/cognitive/CognitiveProfilesTab.tsx` — `list` (joins profile and memory-profile
  listings before rendering the table)
- `components/features/cognitive/PipelineConfigTab.tsx` — `get` (resolves the memory profile a
  cognitive profile references)

## Usage Example

```tsx
const profiles = await memoryProfileService.list()
```

## Related

- [[atlas/ui/services/domain/CognitiveProfileService|CognitiveProfileService]] — the profile that
  references a memory profile by id

## Deprecation / Obsolete Notes

Active — three render sites, no deprecation markers.
