---
title: useUsage
type: atlas-hook
path: frontend/src/hooks/useUsage.ts
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/hook, domain/atlas-ui]
---
# useUsage

**Path**: `frontend/src/hooks/useUsage.ts`
**Type**: hook

## Purpose
Provider usage analytics — aggregate usage, per-provider/per-model breakdowns, trend, and cost breakdown.

## Exported API
```typescript
export const useUsage = (options?: { period?: UsagePeriod; trendDays?: number }) => ({
  usage, usageByProvider, usageByModel, usageTrend, costBreakdown,
  loading, error, refreshUsage,
})
// period defaults to 'monthly', trendDays to 30
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| usageService | domains/providers/usageService.ts | Usage endpoints (usage_logs backed) |

## Usage Example
```tsx
const { usage, costBreakdown, loading, refreshUsage } = useUsage({ period: 'weekly' })
```

## State / Data Flow
- One load = **five parallel calls** (`Promise.all`): summary, by-provider, by-model, trend, cost breakdown; a changing `period`/`trendDays` re-runs the whole set
- `error` holds the message when any call fails; `loading` brackets the set
- `refreshUsage` is the same load again — there is no cache of its own

## Related
- `pages/ProviderDashboard.tsx` — calls the hook and passes the data down
- `components/features/providers/UsageDashboard.tsx` — renders it (props, not the hook)