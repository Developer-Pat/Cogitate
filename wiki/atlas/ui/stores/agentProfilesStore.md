---
title: agentProfilesStore
type: atlas-store
path: frontend/src/stores/agentProfilesStore.ts
confidence: high
verified: 2026-12-05
updated: 2026-12-05
tags: [type/store, domain/atlas-ui]
---
# agentProfilesStore

**Path**: `frontend/src/stores/agentProfilesStore.ts`
**Type**: store (Zustand, `devtools` + `persist`)

## Purpose

The Agent Profiles page's UI state: which side rail is collapsed, list-versus-table view, the selected team, and which profile is open in the editor. It holds **no profile data** — the profiles themselves come from React Query and the API; this store remembers how the page is laid out.

## State Shape

```typescript
export type AgentProfilesViewMode = 'list' | 'table'

export interface AgentProfilesState {
  sidebarCollapsed: boolean
  viewMode: AgentProfilesViewMode
  selectedTeamId: string | 'all'
  selectedProfileId: string | null
  action: 'create' | 'edit'

  toggleSidebar: () => void
  setViewMode: (mode: AgentProfilesViewMode) => void
  setSelectedTeamId: (teamId: string | 'all') => void
  selectProfile: (profileId: string | null, action?: 'create' | 'edit') => void
  resetSelection: () => void
}
```

Initial state: `sidebarCollapsed: false`, `viewMode: 'list'`, `selectedTeamId: 'all'`, `selectedProfileId: null`, `action: 'create'`.

## Actions

| Action | Behavior |
|---|---|
| `toggleSidebar()` | Flips `sidebarCollapsed`; logs a debug line. |
| `setViewMode(mode)` | Sets `list` or `table`. |
| `setSelectedTeamId(teamId)` | Sets the team filter; `'all'` is the unfiltered value. |
| `selectProfile(profileId, action = 'edit')` | Writes the id and the action in one set; the default action is `'edit'` even when the id is `null`. |
| `resetSelection()` | `selectedProfileId: null`, `action: 'create'`. |

## Persistence

`persist` under the key `agent-profiles-storage` (default localStorage). `partialize` writes all five state fields — `sidebarCollapsed`, `viewMode`, `selectedTeamId`, `selectedProfileId`, `action` — so the page returns to the same view, team and open profile after a reload.

`devtools` is named `agent-profiles-store` and enabled only when `import.meta.env.DEV`.

## Selectors / Exports

- `useAgentProfilesStore` — the only export; no selector helpers.
- `AgentProfilesState`, `AgentProfilesViewMode` — the state and view-mode types.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`create`) | lib | Store factory |
| `zustand/middleware` (`devtools`, `persist`) | lib | Devtools + localStorage persistence |
| `../services/frontendLoggingService` | service | Debug/info lines on each action |

## Usage Example

```tsx
const viewMode = useAgentProfilesStore((s) => s.viewMode)
const selectProfile = useAgentProfilesStore((s) => s.selectProfile)
```

## Related

- [[atlas/ui/pages/AgentProfiles]] — the sole consumer
