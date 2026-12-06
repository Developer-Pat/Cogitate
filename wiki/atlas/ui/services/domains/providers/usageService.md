---
title: usageService
type: atlas-service
path: frontend/src/services/domains/providers/usageService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# usageService

**Path**: `frontend/src/services/domains/providers/usageService.ts`
**Type**: service — `class UsageService implements IUsageService`, exported as the singleton `usageService` (also
the default export)
**Last Updated**: 2026-12-06

## Purpose

Provider usage analytics over `usage_logs`: the summary for a period, breakdowns by provider and by model, a
trend series, and the cost breakdown.

## Exported API

| Method | Request | Returns |
|---|---|---|
| `getUsageSummary(period)` | `GET /api/v1/providers/usage?period=` | `UsageSummaryResponse` |
| `getUsageByProvider(period)` | `GET /api/v1/providers/usage/by-provider?period=` | `UsageByProviderResponse` |
| `getUsageByModel(period)` | `GET /api/v1/providers/usage/by-model?period=` | `ModelUsageResponse[]` |
| `getUsageTrend(days)` | `GET /api/v1/providers/usage/trend?days=` | `UsageTrendResponse[]` |
| `getCostBreakdown(period)` | `GET /api/v1/providers/usage/cost-breakdown?period=` | `CostBreakdownResponse` |
| `resetUsage(providerId)` | `POST /api/v1/providers/usage/{providerId}/reset` | void — **no caller** |

`period` is a `UsagePeriod` (`day` / `week` / `month` / …); the trend takes a day count instead. The two
array-returning reads fall back to `[]` when the payload is empty; every method throws the server's message on
`response.error`.

## Data Flow / Notes

- **Model labels are normalized server-side.** Old chat-path rows stored `{provider_id}/{provider}/{model}` (e.g.
  `3/deepseek/deepseek-v4-flash`); the backend strips the leading numeric segment at aggregation time so the UI
  shows `{provider}/{model}`. Display only — the stored rows are untouched.
- `resetUsage` is test-only surface: declared in the interface, implemented, and called by nothing.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the five reads (+ the reset write) |
| `IUsageService`, `UsagePeriod`, `UsageSummaryResponse`, `UsageByProviderResponse`, `ModelUsageResponse`, `UsageTrendResponse`, `CostBreakdownResponse` | `@/types/providers` | types |

## Usage Example

```tsx
const trend = await usageService.getUsageTrend(30)
```

## Related

- `frontend/src/hooks/useUsage.ts` — the only consumer
- `frontend/src/components/features/providers/UsageDashboard.tsx` — the UI, through the hook
- Backend: `backend/app/domain/providers/usage_tracker.py`

## Deprecation / Obsolete Notes

Active — one hook consumer, no deprecation markers. `resetUsage` has no caller: test-only surface, not deprecated.
