---
title: AgentToolsTab
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentToolsTab.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# AgentToolsTab

**Path**: `frontend/src/components/AgentProfiles/AgentToolsTab.tsx`
**Last Updated**: 2026-12-02

## Purpose
Agent tools management tab — a thin wrapper that hosts `AgentToolManager` for one agent and turns its two callbacks into frontend-log entries plus toasts: "Tool Configuration Updated" on a config save, "Tools Updated" (naming the agent) on an assignment change.

## Props Interface
```typescript
interface AgentToolsTabProps {
  agentId: string    // Agent/Profile ID to manage tools for
  agentName: string  // Display name, used in the toast
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `AgentToolManager` (`../features/agentTools/AgentToolManager/AgentToolManager`) | Component | The tool management UI; receives `onConfigUpdate` + `onToolsChanged` |
| `useNotificationStore` (`@/stores/notificationStore`) | Store | The two success toasts |
| `frontendLoggingService` (`@/services/frontendLoggingService`) | Service | `AgentToolsTab` info entries for the same two events |

## Usage Example
```tsx
<AgentToolsTab agentId={agent.id} agentName={agent.name} />
```

## State Used
None — both callbacks are closures over the props.

## Related Components
- `frontend/src/components/features/agentTools/AgentToolManager/AgentToolManager.tsx` — hosted manager
- `frontend/src/components/AgentProfiles/ProfileDetail.tsx` — renders this tab