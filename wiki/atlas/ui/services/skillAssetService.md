---
title: skillAssetService
type: atlas-service
path: frontend/src/services/skillAssetService.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/atlas-ui]
---
# skillAssetService

**Path**: `frontend/src/services/skillAssetService.ts`
**Type**: service — a plain object literal; two read methods, no state

## Purpose

The skills catalogue: browse the loader-validated list with its curated flag, filter it, and read which skills
are in use by which agents. **Read-only** — import, export and delete are not here; skills are directories with a
`SKILL.md` inside, not single files, so their write path has no image-management analogue to copy.

Each row carries the loader's own verdict (`valid`, `errors`, `warnings`), so the page shows what the backend
found rather than re-validating in the browser.

## Exported API

```typescript
interface SkillAsset {
  name: string
  description: string
  category: string
  tags: string[]
  version: string
  author: string
  related_skills: string[]
  curated: boolean
  valid: boolean          // the loader's verdict
  errors: string[]
  warnings: string[]
  path: string
  body: string            // the SKILL.md text
}

interface SkillAssignment {
  skill: string
  agents: string[]
  sources: { file: string[]; derived: string[] }   // declared on disk vs inferred
}

skillAssetService.listSkills(params?: { curated?: 'all' | 'true' | 'false'; q?: string }): Promise<SkillListResponse>
skillAssetService.listInUse(): Promise<SkillsInUseResponse>
```

## Data Flow / Notes

- **`curated: 'all'` is the default and sends no filter** — only `'true'` / `'false'` reach the query string.
- **Both methods return `data!`**, a non-null assertion on the envelope: a failed read resolves `undefined` while
  wearing `SkillListResponse`, so the caller sees a crash at destructuring rather than an error it can show.
- **`sources` on an assignment distinguishes declared from derived**: `file` is what an agent's config names,
  `derived` is what the backend inferred — the two are shown apart so a guess is not read as a declaration.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `apiClient` | `@/services/apiClient` | both reads |

## Consumers

`pages/SkillsManagement.tsx` — the only consumer.

## Usage Example

```tsx
const { skills, total } = await skillAssetService.listSkills({ curated: 'true', q })
```

## Related

- [[atlas/ui/pages/SkillsManagement|SkillsManagement]] — the catalogue page
- [[atlas/ui/services/domains/agents/agentRosterService|agentRosterService]] — the other agent-side read the
  capability picker uses

## Deprecation / Obsolete Notes

Active — one consumer, read-only by design.
