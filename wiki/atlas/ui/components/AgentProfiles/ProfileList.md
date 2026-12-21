---
title: ProfileList
type: atlas-component
path: frontend/src/components/AgentProfiles/ProfileList.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/component, domain/atlas-ui]
---
# ProfileList

**Path**: `frontend/src/components/AgentProfiles/ProfileList.tsx`
**Last Updated**: 2026-12-02

## Purpose
The agent-profiles sidebar in its **card/list** view (`AgentTable` is the table view; the toggle switches). One selectable row per profile — thumbnail, name, health and service badges, provider • model, the declared→sent budget line, collection chips — plus per-row Add-to-collection and Duplicate, an Import door, a team filter, search, and the **Archived profiles** section.

## Props Interface
```typescript
interface ProfileListProps {
  profiles: Profile[]
  selectedProfileId?: string
  onSelectProfile: (profile: Profile) => void
  onCreateNew: () => void
  onDuplicate?: (profile: Profile) => void
  isLoading?: boolean
  viewMode?: 'list' | 'table'              // default 'list'
  onViewModeChange?: (mode: 'list' | 'table') => void
  teams?: Collection[]                     // default []
  selectedTeamId?: string | 'all'          // default 'all'
  onTeamChange?: (teamId: string | 'all') => void
  loadingTeams?: boolean
  totalProfiles?: number                   // default 0
  archivedAgents?: Array<Record<string, unknown>>
  onRestoreAgent?: (agentId: string, agentName: string) => void
  onHardDeleteAgent?: (agentId: string, agentName: string) => void
  showArchived?: boolean
  onToggleArchived?: () => void
  onImportBundle?: (file: File) => void
  seedNote?: string | null                 // default null — the empty roster's recorded reason
}
```

## Behaviour

- **Rows** sort alphabetically by name, then filter on the search box (name or description, case-insensitive).
- **Row contents** — 48 px thumbnail or 👤, with the `InstanceBadge` number on its corner when the name carries a clone marker (`Bob-2` → 2); name with `AgentHealthCell` and `AgentServiceBadge` (both compact); `provider • model`; the output-budget read `declared → effective · reason` (a `—` when nothing is declared, and `· last N` only when the last turn differed); the compact tool-record line (`{calls} calls · {blocked} refused · {failures}` — nothing when the agent has no recorded turn); `CollectionsBadges`.
- **Per-row actions** — Add to collection (opens `AddToCollectionModal`, `entityType="agent"`) and Duplicate; both icon buttons are named for assistive tech (`aria-label` names the profile). Duplicate calls `onDuplicate` when supplied; otherwise it calls `profileService.duplicateAgent`, whose new profile is prepended to the service's list and pushed to subscribers — no page reload.
- **Import** — renders only when `onImportBundle` is passed: a header button and an empty-state button, both opening one hidden `<input type="file" accept=".json">`. Import lives at list level because a fresh install has zero profiles and never reaches the detail pane where export/import used to be.
- **View toggle** — renders only when `onViewModeChange` is passed (unlike `AgentTable`, whose toggle is unconditional).
- **Team filter** — only when `onTeamChange` is passed; the options are "🌐 All Agents (totalProfiles)" plus each team with `team.items.length`.
- **Archived profiles** — a footer section with a count and a ▸/▾ toggle: empty copy, or each deactivated agent with **Restore** and **Delete permanently**. Always present (not only in the empty state), because deactivated agents are recoverable.
- **Empty state** — "No profiles yet" plus an explanation and the two doors (Create a profile / Import a bundle). The explanation is the sentence the shipped-agent seed RECORDED, when the page passes one (`seedNote`: *"Bob, Lois and Chester are waiting — No service is configured for the 'chat' capability…"*); with no record it falls back to "the shipped agents arrive once a chat model resolves". A filtered-empty list says "No profiles match your search".

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `profileService`, `archiveFolderName`, `budgetReasonLabel` (`@/services/domain/ProfileService`) | Service + helpers | The fallback duplicate call, the archive folder label, the budget reason copy |
| `frontendLoggingService` | Service | Logs a failed duplicate |
| `useNotificationStore` | Store | The "Duplicate Failed" toast |
| `AddToCollectionModal` (`../features/collections/AddToCollectionModal`) | Component | Add-to-collection |
| `CollectionsBadges` | Child | Collection chips on the row |
| `AgentHealthCell` | Child | Provider-health badge |
| `AgentServiceBadge` | Child | Service-availability badge (only the exception is drawn) |
| `ToolRecordReadout` | Child | The per-agent tool record's compact line (nothing when no turn is recorded) |
| `Profile` / `Collection` | Types | Row and team shapes |

## State Used
`searchQuery`, `duplicatingId` (the row's spinner and the re-entry guard), `addingToCollectionProfile` (the modal target), `importInputRef` (the shared hidden picker).

## Related Components
- `frontend/src/components/AgentProfiles/AgentTable.tsx` — table view variant
- `frontend/src/pages/AgentProfiles.tsx` — the owner; supplies every prop and owns the store
- `frontend/src/components/AgentProfiles/ProfileDetail.tsx` — the detail pane a row opens
