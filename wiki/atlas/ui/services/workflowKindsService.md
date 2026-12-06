---
title: workflowKindsService
type: atlas-service
path: frontend/src/services/workflowKindsService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# workflowKindsService

**Path**: `frontend/src/services/workflowKindsService.ts`
**Type**: service — one exported async function plus three types; no object, no class

## Purpose

Reads the workflow-kind registry. The registry itself is **code-defined** — the kinds and their behaviour are
declared in the backend's source, and these endpoints only serve that declaration. The page is a catalogue
browser: it never writes and never invents a kind.

## Exported API

```typescript
interface KindInput  { name: string; type: string; description: string; default?: unknown; required: boolean }

interface WorkflowKind {
  name: string
  description: string
  builder_key: string     // the builder that renders this kind's form
  product_type: string
  inputs: KindInput[]
}

interface KindListResponse { kinds: WorkflowKind[]; total: number }

fetchWorkflowKinds(params?: { q?: string; product_type?: string }): Promise<WorkflowKind[]>
```

## Data Flow / Notes

- **Returns the array, not the envelope.** The response's `kinds` is unwrapped, defaulting to `[]` when the
  body carries none — so a failed read and an empty registry look the same to the caller. There is no error
  branch and no throw.
- **Filters are query params on the same route**: `q` (free text) and `product_type`, both omitted when falsy.
- **`inputs` is the kind's form schema** — that is what makes a kind renderable without a hand-written page.
- The backend also serves `GET /api/v1/workflow-kinds/{name}` for a single kind; this module does not expose it.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | the one request |

## Consumers

`pages/WorkflowKinds.tsx` — the only consumer, which calls `fetchWorkflowKinds({ q, product_type })` and renders
the returned kinds.

## Usage Example

```tsx
const kinds = await fetchWorkflowKinds({ product_type: 'report' })
```

## Related

- [[atlas/ui/pages/WorkflowKinds|WorkflowKinds]] — the catalogue page
- [[atlas/ui/services/domains/llm/workflowService|workflowService]] — runs a workflow; this module describes them

## Deprecation / Obsolete Notes

Active — one consumer, read-only.
