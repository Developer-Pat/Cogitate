---
title: useLogsFilters
type: atlas-hook
path: frontend/src/hooks/useLogsFilters.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useLogsFilters

**Path**: `frontend/src/hooks/useLogsFilters.ts`
**Type**: hook

## Purpose
Client-side log filtering — level, search term, and source-type filters over a log list with memoized filtered output.

## Exported API
```typescript
export function useLogsFilters(logs: LogEntry[]): {
  filters: { selectedLevel: string; searchTerm: string; sourceType: 'all' | 'frontend' | 'backend' }
  filteredLogs: LogEntry[]
  setSelectedLevel, setSearchTerm, setSourceType
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| LogEntry | types | Log data shape |
| frontendLoggingService | services | Warns when the stored filters cannot be read or written |

## Usage Example
```tsx
const { filteredLogs, setSelectedLevel, setSearchTerm } = useLogsFilters(allLogs)
```

## State / Data Flow
- **The filters survive a navigation**: initial state is read from `sessionStorage` (`cogitate_logs_filters`) and written back on every change.
- `filteredLogs` is a `useMemo` over `logs` + `filters`:
  - level: `all` or an exact `log.level` match;
  - search: case-insensitive substring of the message OR the source;
  - source type: a log counts as **frontend** when `log_type === 'frontend'`, or its source mentions
    navigation/performance/error, or it carries a truthy `user_agent`; **backend** is everything else.

## Related
- `pages/Logs.tsx` — the consumer
- `components/logs/LogFilters.tsx` — the UI binding