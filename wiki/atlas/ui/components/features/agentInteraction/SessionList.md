---
title: SessionList
type: atlas-component
path: frontend/src/components/features/agentInteraction/SessionList.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# SessionList

**Path**: `frontend/src/components/features/agentInteraction/SessionList.tsx`
**Last Updated**: 2026-12-02

## Purpose
The session rows: one `SessionListItem` per session, and the list-level state that makes them work — which row is being renamed, the shared rename draft, and which row's load is in flight.

## Props Interface
```typescript
interface SessionListProps {
  sessions: ConversationSession[]
  currentSession: ConversationSession | null
  onSessionSelect: (session: ConversationSession) => Promise<void>
  onSessionDelete: (sessionId: string) => void
  onSessionRename?: (sessionId: string, newTitle: string) => void
  onSessionSmartRename?: (session: ConversationSession) => void
  requireDeleteConfirm?: boolean      // default true
  isBulkDeleteMode?: boolean          // default false
  selectedSessions?: Set<string>      // default empty set
  onSessionToggleSelect?: (sessionId: string) => void
}
```

## Behavior

- **Select** awaits `onSessionSelect` and holds `loadingSessionId` for the duration, so the row shows its spinner and refuses a second click.
- **Rename** is begun by a row (`onRenameStart`) and the draft lives here, one shared `renameValue`; the row that owns it is the one flagged `isRenaming`.
- **Smart rename** goes to `onSessionSmartRename` when the parent supplies it; without it the row falls back to the inline editor.
- **Bulk mode** (`isBulkDeleteMode` + `selectedSessions` + `onSessionToggleSelect`) turns each row's click into a selection toggle instead of a session select.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `useState` (react) | Hook | `renamingId`, `renameValue`, `loadingSessionId` |
| `SessionListItem` (`./SessionListItem`) | Child | The row |
| `ConversationSession` (`@/types/agentInteraction`) | Type | The row's data shape |

## Usage Example
```tsx
<SessionList
  sessions={sessions}
  currentSession={current}
  onSessionSelect={select}
  onSessionDelete={del}
  onSessionRename={rename}
  onSessionSmartRename={smartRename}
/>
```

## Related Components
- `frontend/src/components/features/agentInteraction/SessionListItem.tsx` — the row
- `frontend/src/components/features/agentInteraction/SessionManager.tsx` — the panel that mounts this list
