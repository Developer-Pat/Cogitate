---
title: AgentListSelector
type: atlas-component
path: frontend/src/components/features/agentInteraction/AgentListSelector.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# AgentListSelector

**Path**: `frontend/src/components/features/agentInteraction/AgentListSelector.tsx`
**Last Updated**: 2026-12-06

## Purpose
The team (collection) selector on the Agent Chat page — a dropdown
of collections that FILTERS the agent list. Includes the VIRTUAL
**All Agents** option (the `''` sentinel): an agent outside any
collection is directly selectable — no team membership required.
Each team row renders the collection's `icon` emoji **verbatim**
(`{collection.icon}`) beside its name and `item_count`.

## Props Interface
```typescript
interface AgentListSelectorProps {
  selectedListId: string | null
  onSelectList: (listId: string) => void  // '' = All Agents
  userKey?: string
}
```

`userKey` is accepted and unused: the component destructures it as `_userKey = 'default'` and never reads it (the collection fetch takes no user key).

## Behavior
- Auto-selects the default team on load (or the first team).
- **All Agents** is always the first option — the parent's filter
  treats `''`/null as NO filter (the full pool).
- The button shows the selected team's icon/name/count, or
  "All Agents" when nothing is pinned.
- Closes on outside click or Escape (a document keydown listener while mounted).

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| `collectionsService` (`../../../services/domain/CollectionsService`) | domain service | `listCollections({ entity_type: 'agent' })` — loads the teams |
| `Collection` (`../../../types/collections`) | type | Team model (`id`, `name`, `icon`, `item_count`) |
| `useNotificationStore` (`../../../stores/notificationStore`) | store | Error toast when the team list fails to load |

## Usage Example
```tsx
<AgentListSelector selectedListId={selectedTeamId} onSelectList={setSelectedTeamId} />
```

## State Used
Local `useState`: `teams`, `loading`, `isOpen`; `useRef`: `dropdownRef` (outside-click detection). The selected list id itself is controlled via the `selectedListId` prop.

## Related Components

- `frontend/src/pages/AgentInteraction.tsx` — owner; sits beside `AgentSelector` in the page header, each wrapped in a `tooltip-bottom` ("Select agent team" / "Select an agent").
- `frontend/src/components/features/agentInteraction/AgentSelector.tsx` — the agent dropdown that consumes the filter this control sets.
- `frontend/src/components/features/agentInteraction/SessionManager.tsx` — side-panel layout sibling.