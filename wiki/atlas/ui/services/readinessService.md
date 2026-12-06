---
title: readinessService
type: atlas-service
path: frontend/src/services/readinessService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# readinessService

**Path**: `frontend/src/services/readinessService.ts`
**Type**: service — a plain object literal; one method, no state

## Purpose

"Can this install answer yet, and what is still owed" — one call, one verdict. The verdict is measured in the
backend (`backend/app/domain/providers/readiness.py`), not assembled in the browser: a page cannot know what it
has not asked, and the Setup checklist used to compute it from three browser calls and a hard-coded provider id.

## Exported API

```typescript
type ReadinessState = 'ok' | 'unmet' | 'blocked' | 'optional'

interface ReadinessItem {
  key: string
  label: string
  state: ReadinessState
  detail: string
  href: string       // where to go to fix it
  counted: boolean   // false for the optional runtime (Exa is a decision, not a requirement)
}

interface ReadinessReport {
  ready: boolean
  remaining: number
  items: ReadinessItem[]
}

readinessService.get(): Promise<ReadinessReport>   // GET /api/v1/setup/readiness
```

## Data Flow / Notes

- **`counted: false` is the Exa rule.** The optional runtime appears in `items` but is excluded from `remaining`
  and from `ready`, so an install without Exa can be ready.
- **`blocked` and `unmet` are different states.** Both keep the install from being ready; the card shows them
  with different treatment, so a caller must not collapse them.
- **`get()` has no error branch.** It returns `res.data as ReadinessReport`; `apiClient` reports failure in the
  envelope rather than throwing, so a failed read resolves `undefined` wearing the report's type. Every consumer's
  `try/catch` is therefore dead, and `ReadinessCard` — whose comment says a read failure "must not present as
  ready" — renders its perpetual `Checking…` state instead of its `failed` state. Treat an `undefined` return as
  a failure at the call site.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the single request |

## Consumers

Four: `components/dashboard/ReadinessCard.tsx`, `components/dashboard/SetupNavCard.tsx`,
`components/features/providers/SetupTiles.tsx`, `pages/SetupPage.tsx`.

## Usage Example

```tsx
const report = await readinessService.get()
if (!report) { /* the read failed — say unknown, never "ready" */ }
```

## Related

- [[atlas/ui/components/dashboard/ReadinessCard|ReadinessCard]] — the dashboard surface for the verdict
- [[atlas/ui/components/dashboard/SetupNavCard|SetupNavCard]] — the same verdict as a call to action
- [[atlas/ui/services/externalAgentService|externalAgentService]] — the optional runtime the `counted` flag exempts

## Deprecation / Obsolete Notes

Active — four consumers, one request. The missing error branch is a defect of the service, not a deprecation.
