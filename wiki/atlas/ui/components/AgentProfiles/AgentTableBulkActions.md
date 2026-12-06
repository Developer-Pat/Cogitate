---
title: AgentTableBulkActions
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentTableBulkActions.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# AgentTableBulkActions

**Path**: `frontend/src/components/AgentProfiles/AgentTableBulkActions.tsx`
**Last Updated**: 2026-12-02

## Purpose
Bulk-action bar for the agents table — the selected count, **Clear selection**, and **Delete N**, which asks a native `window.confirm` (not a `<dialog>`) and awaits `onBulkDelete` only on OK. The bar's own visibility is the parent's call.

## Props Interface
```typescript
interface AgentTableBulkActionsProps {
  selectedCount: number
  onBulkDelete: () => Promise<void>
  onClearSelection: () => void
}
```

## Dependencies
None (window.confirm for delete).

## Usage Example
```tsx
<AgentTableBulkActions selectedCount={sel.size} onBulkDelete={bulkDelete} onClearSelection={clearSel} />
```

## State Used
None — controlled.

## Related Components
- AgentProfiles/AgentTable.tsx — owner
- Tools/ToolsTableBulkActions.tsx — parallel pattern