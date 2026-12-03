---
title: systemStore
type: atlas-store
path: frontend/src/stores/systemStore.ts
confidence: high
verified: 2026-12-03
updated: 2026-12-03
tags: [type/store, domain/atlas-ui]
---
# systemStore

**Path**: `frontend/src/stores/systemStore.ts`
**Type**: store (Zustand, `devtools`; no `persist`)

## Purpose

System status state — the health snapshot, the active-session list and the agent configurations — plus the hooks the system pages consume. It holds what the API returned; fetching lives in the hooks (`useSystemHealth`, `useAgents`).

## State Shape

```typescript
interface SystemStore {
  systemHealth: SystemHealth
  activeSessions: ActiveSession[]
  agentConfigurations: AgentConfig[]

  updateSystemHealth: (health: SystemHealth) => void
  setActiveSessions: (sessions: ActiveSession[]) => void
  addActiveSession: (session: ActiveSession) => void
  removeActiveSession: (sessionId: string) => void
  setAgentConfigurations: (configs: AgentConfig[]) => void
  updateAgentConfiguration: (config: AgentConfig) => void
}
```

`SystemHealth` (from `../types`) starts as a **placeholder with `status: 'unhealthy'`**, empty `services`, zeroed metrics (`cpu`, `memory`, `disk`, `network`), `uptime: 0`, `version: 'unknown'` — the first real fetch replaces it.

## Actions

| Action | Behavior |
|---|---|
| `updateSystemHealth(health)` | Replaces the snapshot. |
| `setActiveSessions(sessions)` | Replaces the list. |
| `addActiveSession(session)` | Appends one session. |
| `removeActiveSession(sessionId)` | Filters by `session.id`. |
| `setAgentConfigurations(configs)` | Replaces the list. |
| `updateAgentConfiguration(config)` | Replaces the entry whose `id` matches. |

## Selectors / Exports

- `useSystemStore` — the store.
- `useSystemHealth()` — `state.systemHealth`.
- `useActiveSessions()` — `state.activeSessions`.
- `useAgentConfigurations()` — `state.agentConfigurations`.
- `useSystemActions()` — an object of all six actions, selected from the store.

`devtools` is named `system-store`, enabled only when `import.meta.env.DEV`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `zustand` (`create`) | lib | Store factory |
| `zustand/middleware` (`devtools`) | lib | Devtools integration |
| `../types` (`SystemHealth`, `ActiveSession`, `AgentConfig`) | types | State shapes |

No service imports: the hooks call the API and write into this store.

## Usage Example

```tsx
const health = useSystemHealth()
const { updateSystemHealth } = useSystemActions()
```

## Data Flow / Notes

- `hooks/useSystemHealth.ts` polls health and calls `updateSystemHealth`.
- `hooks/useAgents.ts` writes `setAgentConfigurations` / `updateAgentConfiguration` from the agent queries.
- Nothing persists: a reload starts from the placeholder and refetches.

## Related

- `hooks/useSystemHealth.ts` — health polling consumer
- `hooks/useAgents.ts` — agent-config consumer
- [[atlas/ui/pages/SystemConfigs]], [[atlas/ui/pages/SystemHistory]] — system surfaces
