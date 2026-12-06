---
title: capabilitiesService
type: atlas-service
path: frontend/src/services/domains/providers/capabilitiesService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# capabilitiesService

**Path**: `frontend/src/services/domains/providers/capabilitiesService.ts`
**Type**: service — `class CapabilitiesService`, exported as the singleton `capabilitiesService` (and the class itself)
**Last Updated**: 2026-12-06

## Purpose

The capability read-out's client: "which service does each part of the app actually use, and what are its
backups?" — the ordered resolution chain per capability, read and replaced. Backed by
`/api/v1/providers/capabilities`.

**The paths carry the full `/api/v1` prefix** because `apiClient` does not auto-prefix. A bare
`/providers/capabilities` 404s **silently** through the vite proxy, and a caller that swallows the failure
renders an empty page with no error — which is why every method here throws on `response.error` instead of
returning the envelope.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getCapabilities(agentId?)` | `GET /api/v1/providers/capabilities[?agent_id=]` | `CapabilityReadoutResponse` |
| `getCapability(key)` | `GET /api/v1/providers/capabilities/{key}` | `CapabilityReadout` |
| `updateCapability(key, update)` | `PUT /api/v1/providers/capabilities/{key}` | `CapabilityReadout` |

**`agentId` asks the read-out through the ladder's AGENT rung** — *"what will this agent use?"*. The backend
applies it only to the capabilities a live consumer passes an agent for, so a card never shows a chain the
capability would not use; every other card answers as the sessionless view does. Omit it for the sessionless
view. **An unknown id is a 404**, which arrives as a thrown error rather than a silent sessionless answer.

**Return shape:** these three return the payload, not an `ApiResponse` — the envelope is unwrapped here and the
failure is thrown, so a caller's `try/catch` is the only error path.

`updateCapability` replaces the whole ordered chain. A **400** is a candidate that cannot be attempted and names
which one; a **404** is a key that is not a capability. Both throw the server's own detail, because that message
is what tells the user which attempt to fix.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the two reads and the write |
| `CapabilityReadout`, `CapabilityReadoutResponse`, `CapabilityUpdate` | `@/types/capabilities` | types |

## Usage Example

```tsx
const response = await capabilitiesService.getCapabilities(selectedAgentId)
```

## Related

- `frontend/src/pages/ProviderCapabilities.tsx` — `getCapabilities`, with the agent picker's id
- `frontend/src/components/features/providers/CapabilityEditModal.tsx` — `updateCapability`
- [[atlas/ui/services/domains/agents/agentRosterService|agentRosterService]] — the picker's agent list
- [[atlas/ui/services/domains/providers/Providers Index|domains/providers]]

## Deprecation / Obsolete Notes

Active — two consumers, no deprecation markers.
