---
title: AgentMemoryTab
type: atlas-component
path: frontend/src/components/features/cognitive/AgentMemoryTab.tsx
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/component, domain/atlas-ui]
---
# AgentMemoryTab

**Path**: `frontend/src/components/features/cognitive/AgentMemoryTab.tsx`
**Last Updated**: 2026-12-07

## Purpose

Memory profile tab for deep agents ("Agent Memory" tab on the Cognitive Pipeline page). Loads the list of provisioned deep agents from the server and shows a per-agent memory card containing: session/turn counts, summary count, fact count, and vector-index status (the badge row). Expanding a card (`Details`) reveals the maintenance actions: Clear Sessions, Clear All Memory, Prune (30d), and Clear Vectors (only when `has_vector_index`), plus a facts-extracted note that appears only when `fact_count > 0`. **Prune acts on the card's agent**: the request carries the card's `agent_folder`, and the endpoint prunes
that agent's own `cognitive_memory.db` only — it used to send `max_days` alone and wipe every agent's memory.
The toast names the folder; the button's `data-tip` says the same. An Export button downloads the agent's memory as JSON.

Every action reads its response before reporting: a refusal that carries a JSON body (`{detail}`) is an
**error** toast carrying that detail, and a failed export downloads no file. Only a 2xx toasts success.

The component takes **no props** — it is self-contained. Agents are fetched dynamically from the backend and keyed by their `folder` (the per-agent directory, e.g. the deep-agent folder that backs the per-agent `cognitive_memory.db` and `agent_{id}:facts` fact store); the UI surfaces those facts via the `fact_count` field of each agent's status payload.

## Props Interface

No props. The component is exported as a default function component with an empty signature:

```typescript
export default function AgentMemoryTab()
```

It is rendered by the parent page without any props (see Related Components).

Internal data shapes (defined in this file, not exported):

```typescript
interface MemoryStatus {
  agent_folder: string
  has_cognitive_memory_db: boolean
  session_count: number
  turn_count: number
  has_summaries: boolean
  summary_count: number
  fact_count: number
  has_vector_index: boolean
  vector_turn_count: number
}

interface DeepAgent {
  folder: string
  name: string
  description: string
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useEffect`, `useState`) | Hook | Load agents/statuses on mount and manage local UI state (agents, statuses, expanded, loading) |
| `useNotificationStore` (`@/stores/notificationStore`) | Zustand store | `addSuccess`/`addError` toasts for memory actions, prune and export |
| `frontendLoggingService` (`@/services/frontendLoggingService`) | Service | A warning per failed fetch (agents, status, action, export) |

### API calls (cognitive memory endpoints, base `/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/cognitive/memory/agents` | Load the list of deep agents (`DeepAgent[]`) on mount |
| `GET` | `/api/v1/cognitive/memory/{folder}/status` | Load per-agent `MemoryStatus` for each agent folder |
| `DELETE` | `/api/v1/cognitive/memory/{folder}/clear/sessions` | Clear session history for an agent (via `doAction`) |
| `DELETE` | `/api/v1/cognitive/memory/{folder}/clear/all` | Clear all memory for an agent (via `doAction`) |
| `POST` | `/api/v1/cognitive/memory/prune` | Prune entries older than 30 days FOR THIS AGENT; body `{ "max_days": 30, "agent_folder": "<folder>" }` |
| `DELETE` | `/api/v1/cognitive/vectors/{folder}/all` | Clear the agent's vector index (shown only when `has_vector_index`) |
| `GET` | `/api/v1/cognitive/memory/{folder}/export` | Fetch agent memory as JSON; downloaded client-side as `{folder}-memory-export.json` |

## Usage Example

```tsx
// Rendered by the Cognitive Pipeline page under the 'agent-memory' tab.
// No props required.
import AgentMemoryTab from '../components/features/cognitive/AgentMemoryTab'

// in CognitivePipeline.tsx:
{activeTab === 'agent-memory' && <AgentMemoryTab />}
```

## State Used

Local component state only (no external/global state besides the notification store side effects):

| State | Type | Purpose |
|---|---|---|
| `agents` | `DeepAgent[]` | Deep agents loaded from `GET /api/v1/cognitive/memory/agents` |
| `statuses` | `Record<string, MemoryStatus>` | Per-folder memory status, keyed by `agent.folder` |
| `expanded` | `string \| null` | Folder of the currently expanded card (Details/Collapse toggle) |
| `loading` | `boolean` | True until the agents request settles; renders "Loading agents..." while true |

An empty agent list renders the provisioning hint: "No deep agents provisioned — Use `POST /api/v1/agents/{name}/provision` to create one".

## Related Components

- Parent page: `frontend/src/pages/CognitivePipeline.tsx` — renders `AgentMemoryTab` when the active tab is `'agent-memory'` (the page's four tabs are `pipeline`, `memory`, `cognitive`, `agent-memory`); the other tab bodies are `PipelineConfigTab`, `MemoryProfilesTab` and `CognitiveProfilesTab` in this directory.
- Notification store: `frontend/src/stores/notificationStore.ts` — source of `useNotificationStore` used for action result toasts.
