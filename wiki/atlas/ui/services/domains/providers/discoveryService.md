---
title: discoveryService
type: atlas-service
path: frontend/src/services/domains/providers/discoveryService.ts
confidence: high
updated: 2026-12-09
verified: 2026-12-09
tags: [type/service, domain/atlas-ui]
---
# discoveryService

**Path**: `frontend/src/services/domains/providers/discoveryService.ts`
**Type**: module of types + two exported functions (not a singleton class)

## Purpose

The first-run local door's two calls: what local servers answer on this machine (row or no row), and
the press that adopts one server's model as the install's. It is the ROWLESS counterpart of
[[atlas/ui/services/domains/providers/occupancyService|occupancyService]], which reports only over
provider rows and therefore says nothing on a fresh install.

## Exported API

```typescript
type LocalCandidateState = 'healthy' | 'down'
type LocalCandidateSource = 'default' | 'typed'

interface LocalCandidate {
  provider_type: string         // 'ollama' | 'llama'
  base_url: string
  source: LocalCandidateSource  // 'typed' names the address the caller supplied (the LAN case)
  state: LocalCandidateState
  models: string[]              // the CATALOGUE, not what is resident
  configured_as: string | null  // the row already at this address, or null
}

interface LocalDiscovery {
  candidates: LocalCandidate[]
  running: string[]             // the provider types that answered
  generated_at: string
}

interface AdoptResult {
  adopted: { provider_type: string; base_url: string; model: string }
  log: string[]                 // one line per write: row, chains, default, agents
  readiness: ReadinessReport    // re-measured AFTER the write
}

function providerTypeLabel(type: string): string   // 'ollama' → 'Ollama', 'llama' → 'llama.cpp'

function discoverLocal(target?: { base_url: string; provider_type: string }): Promise<LocalDiscovery>
  // GET /api/v1/providers/local/discover[?base_url=&provider_type=]

function adoptLocalModel(input: {
  provider_type: string; base_url: string; model: string; display_name?: string
}): Promise<AdoptResult>
  // POST /api/v1/providers/local/adopt
```

`models` is the catalogue because ollama loads on demand: a pulled-but-cold model is adoptable, and a
resident-set read would report nothing. A healthy candidate with an empty list is the honest
"running, nothing to run yet".

Both calls **throw on a refusal**: `apiClient` reports failure in its envelope rather than throwing,
so a `res.data as T` return would hand back `undefined` wearing the type and every caller's `catch`
would be dead. A 2xx with no body is refused for the same reason.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the GET (with `params`) and the POST |
| `readinessService` | `@/services/readinessService` | the `ReadinessReport` type the adopt response carries |

## Usage Example

```tsx
const read = await discoverLocal({ base_url: 'http://192.168.0.10:11434', provider_type: 'ollama' })
const result = await adoptLocalModel({
  provider_type: 'ollama',
  base_url: 'http://192.168.0.10:11434',
  model: read.candidates.at(-1)!.models[0],
})
```

## Related

- `components/features/setup/LocalLLMTab.tsx` — the consumer
- [[atlas/ui/services/domains/providers/Providers Index|domains/providers]]
- [[atlas/api/routers/providers|providers router]] — `/local/discover` and `/local/adopt`

## Tests

`src/services/domains/providers/__tests__/discoveryService.test.ts` — the two request shapes, and both
refusals (error envelope, empty body) proven to throw.
