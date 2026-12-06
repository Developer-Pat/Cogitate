---
title: AgentToolManager
type: atlas-component
path: frontend/src/components/features/agentTools/AgentToolManager/AgentToolManager.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# AgentToolManager

**Path**: `frontend/src/components/features/agentTools/AgentToolManager/AgentToolManager.tsx`

## Purpose

The table-based management surface for ONE agent's tools: it lists the whole tool catalog against
that agent's associations, so a tool can be assigned, enabled, disabled, prioritised and configured
in place. It also carries search / tag / status filters, four live counts, bulk enable and disable,
pagination, and the `ToolConfigModal` door for tools that publish a `config_schema`.

Data comes from two calls on mount: `agentToolService.listAgentTools(agentId)` and
`toolService.listTools()`. Only the agent's associations are re-fetched after a mutation, and not
after every one — assign/enable/disable and both bulk buttons re-read the list, while a priority edit
and a config save patch the local row instead.

## Header

- Title `Agent Tool Manager`, subtitle `Manage tools for agent: {agentName ?? "#<agentId>"}` — the
  name is what the user chose, the id is the fallback.
- **Enable All (N)** — `btn-success btn-sm`, disabled when nothing is disabled; the handler loops
  `enableToolForAgent` over the disabled associations.
- **Disable All (N)** — `btn-error btn-outline btn-sm`, disabled when nothing is enabled; delegates
  to `agentToolService.disableAllToolsForAgent`.
- Both show a `loading-spinner` and "Enabling…" / "Disabling…" while `bulkOperation` matches.
- Counts: Assigned · Enabled · Disabled · Available, each with a tooltip.

## Filters and paging

- Search over the catalog; a tag dropdown (`selectedTags`, `showTagDropdown`); a status filter
  `all | assigned | available`.
- Any filter change resets to page 1. Page sizes 5 / 10 / 20 / 50, default 10; first / previous /
  next / last controls with "Page N of M" between them.

## The row

Icon (the `TOOL_ICONS` lucide map, `Wrench` for an unknown icon name), name and description, tags,
assigned/enabled state, a priority number input (it commits `updateAgentTool(..., { priority })` on blur
or Enter, and only when the value differs), the enable/disable action, and Configure — which opens
[[atlas/ui/components/features/agentTools/AgentToolManager/ToolConfigModal|ToolConfigModal]] for the
selected association.

## Write failures

Every write on the surface — enable, disable, priority, config save, both bulk buttons — reports its own
failure: `frontendLoggingService.error` plus an error toast naming what did not happen. The load panel's
error state is only the initial read's.

## Load failure

An error panel with the message and a **Retry** button that calls `window.location.reload()` — the
whole app reloads rather than re-running the fetch.

## Props

```typescript
export interface AgentToolManagerProps {
  agentId: string
  /** The agent's name — the header names WHO the tools belong to. */
  agentName?: string
  onConfigUpdate?: (toolId: string, config: unknown) => void
  onToolsChanged?: () => void
}
```

## Calls made

Base path `/api/v1/tools/agents`.

| Service method | Endpoint | Used for |
|---|---|---|
| `listAgentTools(agentId)` | `GET /{agentId}/tools` | Initial load and refresh after every mutation |
| `enableToolForAgent(agentId, { tool_id, priority, config })` | `POST /{agentId}/tools` | Assign, per-row enable, and the Enable All loop |
| `disableToolForAgent(agentId, toolId)` | `POST /{agentId}/tools/{toolId}/disable` | Per-row disable (soft) |
| `updateAgentTool(agentId, toolId, { priority })` | `PUT /{agentId}/tools/{toolId}` | Priority edits |
| `updateAgentTool(agentId, toolId, { config })` | `PUT /{agentId}/tools/{toolId}` | Config saves from the modal |
| `disableAllToolsForAgent(agentId)` | `GET` then one `disable` per enabled tool | Disable All |
| `toolService.listTools()` | `GET /api/v1/tools` | The catalog (5-minute in-memory cache when unfiltered) |

## Local state

`agentTools`, `allTools`, `loading`, `error`, `configModalOpen`, `selectedTool`, `bulkOperation`
(`'enable' | 'disable' | null`), `searchQuery`, `selectedTags`, `filterStatus`, `showTagDropdown`,
`currentPage`, `pageSize`. Filtering, the paginated rows and `allTags` are `useMemo` derivations; the
four counts are computed inline.

## Related

- [[atlas/ui/components/features/agentTools/AgentToolManager/ToolConfigModal|ToolConfigModal]] — the
  config editor.
- `components/AgentProfiles/AgentToolsTab.tsx` — the wrapper that passes `agentName` and adds the
  "Tools Updated" toast.
- `pages/AgentProfiles.tsx` — the "Manage Tools" modal, which passes `agentId` + `agentName` +
  `onToolsChanged`.
- `components/features/agentTools/index.ts` — the barrel re-export.
