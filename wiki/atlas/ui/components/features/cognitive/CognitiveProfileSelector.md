---
title: CognitiveProfileSelector
type: atlas-component
path: frontend/src/components/features/cognitive/CognitiveProfileSelector.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# CognitiveProfileSelector

**Path**: `frontend/src/components/features/cognitive/CognitiveProfileSelector.tsx`
**Last Updated**: 2026-12-02

## Purpose
Table/card-based cognitive profile picker — each profile renders as a radio row with name, part-code (`ctx-exe-fmt-mem`), description, and pipeline dims (Context/Reasoning/Memory). Includes a '--- None ---' option for plain LLM chat. Used in the agent profile editor (a table beats a dropdown for a choice this consequential).

**Part codes** (`CODES`): context `d`efault / `m`inimal / `a`ugmented / `s`kill_aware; executor `d`efault / `f`ast / `h`ybrid / `s`tructured; formatter `d`efault / `y` (`direct_yield`) / `s`tructured; memory `d`efault (In-Memory 🧠) / `n`o state (`stateless`, `noop` — None) / `k`v_store (Persistent 💾). The table is display vocabulary, not the backend's catalog: a value it does not carry still renders, as its own first letter lower-cased, so a newly registered strategy degrades to a letter rather than reading as broken. Only a missing value (`null`/undefined) renders `?`.

The list is a scroll box (`max-h-80`); the selected row is bordered `primary`; the radio group is named `cognitive-profile`, so only one selector per form can hold a value.

## Props Interface
```typescript
interface CognitiveProfileSelectorProps {
  value: number | null | undefined
  onChange: (profileId: number | null) => void
  disabled?: boolean
}
```

## Dependencies
| Dependency | Type | Purpose |
|------------|------|---------|
| cognitiveProfileService.list() | Service | Fetches profiles |
| CognitiveProfile | Service type | Profile shape (context_builder, executor, response_formatter, memory_profile_name) |
| frontendLoggingService | Service | Error logging |

## Usage Example
```tsx
<CognitiveProfileSelector value={agent.cognitive_profile_id} onChange={(id) => updateAgent({ cognitive_profile_id: id })} />
```

## State Used
- profiles (list), loading (fetch state) — local useState

## Related Components
- `frontend/src/components/features/cognitive/CognitiveProfilesTab.tsx` — profile CRUD tab
- `frontend/src/components/AgentProfiles/ProfileDetail.tsx` — the only consumer (the agent profile editor's cognitive-profile field)