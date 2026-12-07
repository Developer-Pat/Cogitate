---
title: PackageTab
type: atlas-component
path: frontend/src/components/AgentProfiles/PackageTab.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-06
tags: [type/component, domain/agent-profiles]
---

# PackageTab

**Path**: `frontend/src/components/AgentProfiles/PackageTab.tsx`
**Last Updated**: 2026-12-07

## Purpose

The agent profile's **Package** tab — the UI half of the agent package: the provenance of the agent's blueprint, the available packages, their contents previewed, and the adopt flow. The agent OWNS its copies (kit, skills, llm_spec); the package records where they came from.

## Props Interface

```typescript
interface PackageTabProps {
  profile: Profile   // supplies id (adopt target + current badge) and package_id
}
```

## Structure

- **Current package card** — the package named by `profile.package_id` with its description; the honest fallbacks "Package not found" (a stale id) and "No package — this agent was not provisioned from a blueprint".
- **Available packages table** — Name (with a `current` badge and the truncated description), **Toolkit** (the resolved collection NAME — the raw UUID is unreadable, so the ids are resolved once into a map and the id is only the fallback), Skills (count), LLM spec (`kind · thinking · location`). Empty state: "No packages defined yet". A row click opens the detail modal.
- **Detail modal** — the full contents via `PackageContents`: the toolkit name, the skillset chips, the LLM spec (`kind`, `thinking`, `location`, optional `min_context`), then Close and — unless this package is already current — **Adopt this package**.
- **Confirm modal** — "Now" (the agent's `kit_id` and `tools`) beside "After" (the package's `kit_id` and `skills`), then Cancel / Adopt (`Adopting…` while in flight). Both kit ids resolve to their collection names through the same `kitNames` map the table uses.
- **Adopt** — `agentPackagesService.adopt(profile.id, package.id)`. A success toast and `profileService.loadFromBackend()` follow a resolved adopt, so the subscribed pages repaint with the agent's new own copies; a rejection shows "Package adopt failed" with the server's message and leaves the confirm open for a retry.

Both modals follow the scheduler pattern (a plain `fixed` overlay + a styled container at `min(var(--dialog-width-md), 95vw)`, `p-6`) — **never `modal-box`**, which renders 48 px wide in this Tailwind v4 setup. The procedure lives at `wiki/dev-notes/frontend/modal-dialogs.md`.

## Data

| Call | Source | Purpose |
|---|---|---|
| `agentPackagesService.list()` | `@/services/domain/agentPackages` | The packages; reloaded on the `agent-package` domain sync |
| `collectionsService.getCollection(id)` | `@/services/domain/CollectionsService` | Kit id → name, once per referenced kit (`kitNames` map) and again inside the detail modal |
| `agentPackagesService.adopt(agentId, packageId)` | same service | `POST /agents/{id}/adopt-package` |
| `profileService.loadFromBackend()` | `@/services/domain/ProfileService` | Refresh after an adopt |
| `useDomainSync('agent-package', …)` | `@/hooks/useDomainSync` | Cross-window reload when the packages' CRUD changes elsewhere |

## State Used

`packages`, `loading`, `detailPkg` (the open detail modal), `kitNames`, `confirming` (the adopt confirm), `adopting` (in-flight guard that also blocks closing both modals), plus `attachKitId`-free local state inside `PackageContents` (its own `kitName`).

## Related Components

- `frontend/src/components/AgentProfiles/ProfileDetail.tsx` — the host; renders this tab with the profile
- `frontend/src/services/domain/agentPackages.ts` — `AgentPackage` type and the adopt endpoint
- `frontend/src/components/features/collections/AddToCollectionModal.tsx` — the same dialog pattern's sibling
