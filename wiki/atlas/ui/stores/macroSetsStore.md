---
title: macroSetsStore
type: atlas-store
path: frontend/src/stores/macroSetsStore.ts
confidence: high
verified: 2026-12-22
updated: 2026-12-22
tags: [type/store, domain/atlas-ui]
---
# macroSetsStore

**Path**: `frontend/src/stores/macroSetsStore.ts`
**Type**: store (Zustand; no `persist` middleware — the selections are written to localStorage by hand)

## Purpose

Macro sets and meta-topics for the F/M topic flyout and the A1–A5 action keys. The store holds the fetched lists, the active **surface** (`agent` or `exa`), and four independent selections: the F selection, the F fallback default, the A-key source, and the shipped pack bindings that supply the out-of-box answer.

Every fetch is a raw `fetch` with an 8 s `AbortController` timeout and no `apiClient`; failures go to the message center through `notificationStore.addError`, throttled to one per 10 s.

## State Shape

```typescript
interface SystemMacrosState {
  macroSets: any[]
  metaTopics: any[]
  surface: MacroSurface                 // 'agent' | 'exa' — set on mount
  setSurface: (surface: MacroSurface) => void
  agentId: string | null                // the selected agent (agent surface) — Track D
  setAgentId: (id: string | null) => void
  selectedMappingIndex: number          // the M-key index of the active meta topic
  selectMappingIndex: (index: number) => void
  selectedMetaTopicId: number | null    // the F/M topic (surface-scoped)
  defaultMetaTopicId: number | null     // the F fallback (GLOBAL, not surface-scoped)
  aKeysMetaTopicId: number | null       // the A-key source (surface-scoped)
  packBindings: PackBindings            // the shipped pack's F/A ids per surface
  isLoading: boolean
  isLoadingMetaTopics: boolean
  hasNoTopics: boolean
  loadMetaTopics: () => void
  selectMetaTopic: (id: number | null) => void
  setAsDefaultTopic: (id: number | null) => void
  setAKeysDefault: (id: number | null) => void
  loadAllMacros: () => void
  reloadMacros: () => void
  macros: Record<string, string>[]
  error: string | null
  clearErrors: () => void
  clearData: () => void
}
```

`PackBindings` is `{ agent: { f, a }, exa: { f, a } }`, fetched from `GET /api/v1/macros/macro-packs` alongside the topic list.

## Actions

| Action | Behavior |
|---|---|
| `setSurface(surface)` | Flips the active surface, then re-resolves the F-selection and the A-source from that surface's saved keys against the current `metaTopics` (no refetch — the list is surface-independent). Saves the resolved F id. |
| `setAgentId(id)` | Sets the agent the reads carry as `agent_id` (only the agent surface; Exa clears it) and calls `reloadMacros` — the API then composes the agent's Personal meta topic from `agents/<key>/macros/` and serves its selection. |
| `loadMetaTopics()` | Fetches `/api/v1/macros/meta-topics` and the pack bindings in parallel. Resolves the F selection (the agent's server selection → saved → pack's F binding → `'System Guide'` → first topic → null), warns when the list is empty, and runs the A-source cascade. |
| `selectMetaTopic(id)` | Saves the F selection under the surface's key and sets it (resets the M index); on the agent surface writes it through to the agent's selection (`POST /api/v1/macros/agent-selection`). |
| `selectMappingIndex(i)` | Sets the M-key index; when the active topic is the Personal bank (`id -1`) it writes the chosen set through to the agent's selection. |
| `setAsDefaultTopic(id)` | Saves the **global** F fallback (`cogitate_default_meta_topic`) and sets `defaultMetaTopicId`. |
| `setAKeysDefault(id)` | Saves the A-source under the surface's key and sets `aKeysMetaTopicId`. |
| `loadAllMacros()` | Fetches `/api/v1/macros?all=true` (plus `agent_id` on the agent surface — the agent's personal sets) into `macroSets`. |
| `reloadMacros()` | Refetches topics, bindings and macro sets together; the agent's server selection PREFERS over the current/local pick, else the current topic is kept when it still exists; the event-driven refresh path (`useMacroSync`). |
| `clearErrors()`, `clearData()` | `clearErrors` sets `error: null`; `clearData` empties `macroSets` and `metaTopics` and clears `hasNoTopics`. |

**The agent's selection** (Track D, `applyPersonalSelection`): the meta-topics response's
`personal_selection` (`{meta_topic_id, set}`) maps to a topic + M-index — `set` names a set in
the synthesized **Personal** topic (`PERSONAL_META_TOPIC_ID = -1`, matched by each mapping's
`label`), a plain id names a DB meta-topic. It prefers over localStorage for the selected agent;
localStorage stays the fallback.

The **A-source cascade** (`resolveAKeysSource`, `utils/aKeysSource.ts`): explicit saved A-default → the shipped pack's A binding for the surface → the seeded `'A-Key Macros'` topic → `null` (deactivated). The A source never reads the F selection, and the F paths never write the A keys.

## Persistence (the surface split)

| key | agent surface | exa surface |
|---|---|---|
| F selection | `cogitate_selected_meta_topic` (bare — legacy) | `cogitate_selected_meta_topic:exa` |
| A source | `cogitate_akeys_meta_topic` (bare) | `cogitate_akeys_meta_topic:exa` |
| F fallback default | `cogitate_default_meta_topic` — **one global key, shared by both surfaces** | same key |

Four selections never read each other; the agent surface keeps the legacy bare keys (no migration).

## Selectors / Exports

- `useSystemMacrosStore` — the only export.
- `PackBindings` — the binding interface.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `./notificationStore` | store | Error/warning toasts on load failure and empty topic lists |
| `../utils/macroSurface` | utils | `loadScopedId` / `saveScopedId` over the base keys; `F_DEFAULT_KEY` |
| `../utils/aKeysSource` | utils | The A-source cascade resolver |
| `zustand` (`create`) | lib | Store factory |

## Usage Example

```tsx
const { metaTopics, selectedMetaTopicId, aKeysMetaTopicId, selectMetaTopic, setSurface } = useSystemMacrosStore()
// ChatInterface sets the surface on mount: setSurface(agentId === 'exa' ? 'exa' : 'agent')
```

## Data Flow / Notes

- Raw `fetch`, deliberately: the store calls `/api/v1/macros/meta-topics` and `/api/v1/macros/macro-packs` itself; no service module fronts them.
- The F side and the A side are independent (the conflation guard); only the global F default is shared across surfaces.
- `useMacroSync` calls `reloadMacros` on the backend's `macro:<id>:<event>` / `meta-topic:*` publishes, so there is no visible refresh button.

## Related

- [[atlas/ui/pages/Macros]] — topic and macro-set management
- [[atlas/ui/pages/AgentInteraction]] — mounts the chat that sets the surface
- `components/features/agentInteraction/TopicFlyoutButton.tsx` — the F flyout
- `hooks/useModeMacros.ts`, `hooks/useMacroSync.ts` — readers and the event-driven reload
