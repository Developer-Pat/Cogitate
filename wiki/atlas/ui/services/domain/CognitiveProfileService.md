---
title: CognitiveProfileService
type: atlas-service
path: frontend/src/services/domain/CognitiveProfileService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# CognitiveProfileService

**Path**: `frontend/src/services/domain/CognitiveProfileService.ts`
**Type**: service (class + singleton)

## Purpose
Cognitive profile CRUD — the capability-describing profiles (conversational, quick-response, research-std, etc.) attached to agents. It also serves the pipeline component catalog the profile forms are built from.

## Exported API
```typescript
export class CognitiveProfileService {
  list(includeBuiltin = true): Promise<CognitiveProfile[]>
  get(id: number): Promise<CognitiveProfile>
  create(data: CognitiveProfileCreate): Promise<CognitiveProfile>
  update(id: number, data: CognitiveProfileUpdate): Promise<CognitiveProfile>
  delete(id: number): Promise<void>
  getComponents(): Promise<ComponentCatalog>
}
export const cognitiveProfileService = new CognitiveProfileService()
```

`list(false)` sends `?include_builtin=false`, which the backend's `list_profiles` accepts as a query
parameter; the default omits the parameter entirely.

`getComponents()` returns the pipeline component catalog — every slot with the strategies
its backend registry accepts and each strategy's one-line description. The singleton holds one
promise for the session, so the three surfaces that read it share a single fetch; a failure clears
that promise and rethrows, so the next mount asks again rather than inheriting one bad moment.
Types `StrategyOption`, `ComponentSlot` and `ComponentCatalog` are exported beside it.

## Endpoints
- `/api/v1/cognitive-profiles` (CRUD; list accepts `?include_builtin=`)
- `/api/v1/cognitive-pipeline/components` (read-only catalog)

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| apiClient | services/apiClient.ts | Requests |
| frontendLoggingService | services/frontendLoggingService.ts | Error log before each rethrow |
| CognitiveProfile types | this module | Data shapes |

## Usage Example
```tsx
const profiles = await cognitiveProfileService.list()
```

## Data Flow / Notes
- Every method throws `response.error.message` on the envelope's error; `delete` is the only one that
  returns nothing.
- The catalog path is a sibling of the profile path on the backend (`/api/v1/cognitive-pipeline/components`),
  not a child of `/api/v1/cognitive-profiles`.

## Related
- components/features/cognitive/CognitiveProfileSelector.tsx — consumer (`list`), the table picker
- components/features/cognitive/CognitiveProfilesTab.tsx — consumer (all six methods)
- components/features/cognitive/PipelineConfigTab.tsx — consumer (`list`, `getComponents`)

## Deprecation / Obsolete Notes
Active service — 3 render sites. No deprecation markers.