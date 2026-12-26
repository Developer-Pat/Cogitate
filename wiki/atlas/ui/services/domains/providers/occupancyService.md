---
title: occupancyService
type: atlas-service
path: frontend/src/services/domains/providers/occupancyService.ts
confidence: high
updated: 2026-12-20
verified: 2026-12-20
tags: [type/service, domain/atlas-ui]
---
# occupancyService

**Path**: `frontend/src/services/domains/providers/occupancyService.ts`
**Type**: module of types + one exported function (`fetchLocalOccupancy`) — **not** a singleton class, unlike its
neighbours in this fold
**Last Updated**: 2026-12-06

## Purpose

The local-occupancy read behind the Local Providers page: which local daemons exist, whether each is running,
and **which models the daemon actually has loaded**. It answers the question the daemon's own config cannot —
a daemon that is up may be holding a different model than the app asked for.

## Exported API

```typescript
type LocalDaemonState = 'healthy' | 'down-by-occupancy' | 'down'

interface LocalDaemon {
  provider_id: number | null   // null for a daemon with no provider row
  name: string                 // the daemon's own name (ollama, llama.cpp, …)
  display_name: string
  provider_type: string
  kind: 'ollama' | 'llama'     // the adopt door's vocabulary for the row
  base_url: string | null
  state: LocalDaemonState
  loaded_models: string[]      // what the daemon holds now (llama router: loaded/loading entries)
  available_models: string[]   // what it can run: ollama's pulled catalogue, llama router's list
  default_model: string        // the row's config.default_model (the install's model once adopted)
}

interface LocalOccupancy {
  daemons: LocalDaemon[]
  running: string[]            // display names of the daemons currently up
  generated_at: string
}

function fetchLocalOccupancy(): Promise<LocalOccupancy>   // GET /api/v1/providers/local/occupancy
```

**`down-by-occupancy` is a distinct state, not a synonym for `down`**: the daemon is reachable but stood down
because something else holds the hardware — the case a swap resolves.

An empty response throws `The occupancy response was empty`; the fetch does not substitute an empty
`daemons` list, because "no daemons reported" and "the read failed" must not look the same to the page.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the single GET |

## Usage Example

```tsx
const data = await fetchLocalOccupancy()
```

## Related

- `frontend/src/pages/LocalProviders.tsx` — the only consumer
- [[atlas/ui/services/domains/providers/swapHandoff|swapHandoff]] — the write side this read informs (a user
  sees `down-by-occupancy` here, then queues a swap)
- [[atlas/ui/services/domains/providers/Providers Index|domains/providers]]

## Deprecation / Obsolete Notes

Active — one consumer, no deprecation markers.
