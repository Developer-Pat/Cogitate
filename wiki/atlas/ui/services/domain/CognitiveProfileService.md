---
title: CognitiveProfileService
type: atlas-service
path: frontend/src/services/domain/CognitiveProfileService.ts
confidence: high
updated: 2026-08-01
tags: [type/service, domain/atlas-ui]
---
# CognitiveProfileService

**Path**: `frontend/src/services/domain/CognitiveProfileService.ts`
**Type**: service (class + singleton)

## Purpose
Cognitive profile CRUD — the capability-describing profiles (conversational, quick-response, research-std, etc.) attached to agents.

## Exported API
```typescript
export class CognitiveProfileService {
  list(): Promise<CognitiveProfile[]>
  get(profileId): Promise<CognitiveProfile>
  create(data): Promise<CognitiveProfile>
  update(profileId, data): Promise<CognitiveProfile>
  delete(profileId): Promise<void>
  getComponents(): Promise<ComponentCatalog>
}
export const cognitiveProfileService = new CognitiveProfileService()
```

`getComponents()` returns the pipeline component catalog — every slot with the strategies
its backend registry accepts and each strategy's one-line description. It is cached for the
session (one fetch, shared by the three consumers) and a failure is **not** cached, so the
next mount retries. Types `StrategyOption`, `ComponentSlot` and `ComponentCatalog` are
exported beside it.

## Endpoints
- `/api/v1/cognitive-profiles` (CRUD)
- `/api/v1/cognitive-pipeline/components` (read-only catalog)

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| apiClient | services/apiClient.ts | Requests |
| CognitiveProfile types | types | Data shapes |

## Usage Example
```tsx
const profiles = await cognitiveProfileService.list()
```

## Data Flow / Notes
- Profile part codes (ctx-exe-fmt-mem) / badges (CB/EX/MM/RF) defined in types

## Related
- features/cognitive/CognitiveProfileSelector.tsx — consumer (table picker)
- features/cognitive/CognitiveProfilesTab.tsx — consumer
- features/cognitive/PipelineConfigTab.tsx — consumer

## Deprecation / Obsolete Notes
Active service — 3 consumers. No deprecation markers.