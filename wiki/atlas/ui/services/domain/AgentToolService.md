---
title: AgentToolService
type: atlas-service
path: frontend/src/services/domain/AgentToolService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# AgentToolService

**Path**: `frontend/src/services/domain/AgentToolService.ts`
**Type**: service (class + singleton)

## Purpose

Per-agent tool management over the `/api/v1/tools/agents/{agentId}/tools` routes: list an agent's
tools, enable one (with priority and config), update its configuration, disable it (soft), remove it
(hard), plus the convenience wrappers built on those calls.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `listAgentTools(agentId, filters?)` | `GET …/agents/{agentId}/tools` (`?is_enabled=` when given) | `AgentToolListResponse { tools, total }` |
| `getAgentTool(agentId, toolId)` | `GET …/agents/{agentId}/tools/{toolId}` | `AgentToolResponse` |
| `enableToolForAgent(agentId, request)` | `POST …/agents/{agentId}/tools` body `{ tool_id, priority?, config? }` (201) | `AgentToolResponse` |
| `updateAgentTool(agentId, toolId, data)` | `PUT …/agents/{agentId}/tools/{toolId}` | `AgentToolResponse` |
| `disableToolForAgent(agentId, toolId)` | `POST …/agents/{agentId}/tools/{toolId}/disable` (soft delete) | `AgentToolResponse` |
| `removeToolFromAgent(agentId, toolId)` | `DELETE …/agents/{agentId}/tools/{toolId}` (204) | `void` |
| `getEnabledTools(agentId)` | `listAgentTools(agentId, { is_enabled: true })` | `AgentToolResponse[]` |
| `getDisabledTools(agentId)` | `listAgentTools(agentId, { is_enabled: false })` | `AgentToolResponse[]` |
| `isToolEnabled(agentId, toolId)` | `getAgentTool`, read `is_enabled` | `boolean` |
| `enableToolsForAgent(agentId, toolIds, priority = 0)` | one `enableToolForAgent` per id, sequentially | the ones that succeeded |
| `disableAllToolsForAgent(agentId)` | `getEnabledTools`, then one `disableToolForAgent` per tool | `void` |

Base path: `/api/v1/tools/agents` — the full path, not auto-prefixed. `AgentToolsFilters` carries only
`is_enabled`, and that is the only query parameter the list call sends.

## Data Flow / Notes

- **`isToolEnabled` swallows errors as `false`.** A transport failure is indistinguishable from "not
  enabled" at the call site.
- **`enableToolsForAgent` is a partial success by design.** Each failure is logged as a warning and
  skipped; the return value is the tools that were enabled, so a caller that ignores the count reports
  a full enable over a partial one.
- **`disableAllToolsForAgent` is not atomic.** It reads the enabled list, then disables one at a time;
  a failure rethrows from the middle, leaving the earlier tools disabled and the caller with an error
  that says nothing about how far it got.
- Every other method throws the envelope's `error.message` and logs it through
  `frontendLoggingService` before rethrowing.
- `enableToolForAgent` takes the whole `AgentToolEnableRequest`, not a bare id — the caller supplies
  `priority` and `config`.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `../apiClient` | all requests |
| `frontendLoggingService` | `../frontendLoggingService` | info on success, error before each rethrow |
| `@/types/tools` | import type | `AgentToolUpdate`, `AgentToolResponse`, `AgentToolListResponse`, `AgentToolEnableRequest`, `AgentToolsFilters` |

## Consumers

**One render site**, measured across `frontend/src` (`__tests__` excluded):
`components/features/agentTools/AgentToolManager/AgentToolManager.tsx` — the agent's tool manager
(list after every mutation, enable from the toolbox picker, update priority/config, disable one,
disable all, and `enableToolForAgent` in bulk).

## Usage Example

```tsx
const { tools } = await agentToolService.listAgentTools(agentId)
await agentToolService.enableToolForAgent(agentId, { tool_id: tool.id, priority: 0, config: {} })
await agentToolService.disableToolForAgent(agentId, tool.id)   // soft: the row survives
await agentToolService.removeToolFromAgent(agentId, tool.id)   // hard: the join is gone
```

## Related

- [[atlas/ui/services/domain/AgentKitService|AgentKitService]] — the toolkit level above this per-tool
  surface (an agent's kits union into the tools this service manages)
- [[atlas/ui/services/domain/ToolService|ToolService]] — the tool catalogue itself
- [[atlas/ui/services/domain/ToolPermissionsService|ToolPermissionsService]] — per-agent permission
  overrides layered on the same tools

## Deprecation / Obsolete Notes

Active — one render site (`AgentToolManager`), no deprecation markers. The other tool lists in the app
(the tool catalogue page, the add-to-toolbox and add-to-team modals) read `ToolService` directly
rather than this per-agent surface.
