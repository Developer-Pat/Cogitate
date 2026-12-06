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
- **A failed read rejects.** `apiClient` reports failure in the envelope rather than throwing, so `get()` checks
  it and throws `Readiness check failed: <code> — <message>`, and throws again when the body carries no verdict.
  All four consumers catch that: `ReadinessCard` shows `Readiness unknown`, `SetupNavCard` drops its badge,
  `SetupTiles` renders nothing, and `SetupPage` shows its own failure state. Without the check the failure
  resolved `undefined` wearing the report's type, the catches were dead, and the card sat on `Checking…` forever.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the single request |

## Consumers

Four: `components/dashboard/ReadinessCard.tsx`, `components/dashboard/SetupNavCard.tsx`,
`components/features/providers/SetupTiles.tsx`, `pages/SetupPage.tsx`.

## Usage Example

```tsx
try {
  const report = await readinessService.get()
  // …
} catch {
  // the read failed — say unknown, never "ready"
}
```

## Related

- [[atlas/ui/components/dashboard/ReadinessCard|ReadinessCard]] — the dashboard surface for the verdict
- [[atlas/ui/components/dashboard/SetupNavCard|SetupNavCard]] — the same verdict as a call to action
- [[atlas/ui/services/externalAgentService|externalAgentService]] — the optional runtime the `counted` flag exempts

## Deprecation / Obsolete Notes

Active — four consumers, one request.
