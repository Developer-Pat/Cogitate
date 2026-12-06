---
title: AgentTableFilters
type: atlas-component
path: frontend/src/components/AgentProfiles/AgentTableFilters.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# AgentTableFilters

**Path**: `frontend/src/components/AgentProfiles/AgentTableFilters.tsx`
**Last Updated**: 2026-12-02

## Purpose
Agents-table filter bar — search input, multi-select provider dropdown (checkbox list, with a count badge on the trigger), and an All/Active/Inactive status segmented control. A **Clear filters** button appears only while a filter is active and resets all three.

## Props Interface
```typescript
interface AgentTableFiltersProps {
  searchQuery: string
  providers: string[]
  providerFilter: string[]
  statusFilter: 'all' | 'active' | 'inactive'
  onSearch: (query: string) => void
  onProviderFilter: (providers: string[]) => void
  onStatusFilter: (status: 'all' | 'active' | 'inactive') => void
}
```

## Dependencies
None (pure JSX, controlled).

## Usage Example
```tsx
<AgentTableFilters searchQuery={q} providers={provs} providerFilter={pf} statusFilter={sf} onSearch={setQ} onProviderFilter={setPf} onStatusFilter={setSf} />
```

## State Used
None — fully controlled.

## Related Components
- AgentProfiles/AgentTable.tsx — owner
- pages/AgentProfiles.tsx — page wiring