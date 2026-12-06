---
title: PipelineConfigTab
type: atlas-component
path: frontend/src/components/features/cognitive/PipelineConfigTab.tsx
confidence: high
updated: 2026-12-04
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# PipelineConfigTab

**Path**: `frontend/src/components/features/cognitive/PipelineConfigTab.tsx`
**Last Updated**: 2026-12-04

## Purpose
The Cognitive Pipeline page's **Inspector** tab: a profile dropdown that fills four read-only rows —
context builder, executor, response formatter, and the memory manager with the linked memory profile's
name and strategy — plus the global "Show pipeline indicators" toggle. It derives no configuration and
sends none; the component keeps its historical name.

## Props Interface
None. The page renders it bare (`<PipelineConfigTab />`); the inspected profile is the component's own
state.

## Behaviour

- **Profile dropdown** (`— Choose a profile —` plus every profile, name and description): choosing one
  shows that profile's four strategies. Nothing is written, saved or applied anywhere.
- **Three strategy rows** — Context Builder, Executor, Response Formatter: the profile's stored value in
  mono, with the strategy's one-line description beneath, read from the backend component catalog
  (`GET /api/v1/cognitive-pipeline/components`). A value the catalog does not know renders as itself, with
  no description — the wording is a convenience, never an authority.
- **Memory row** — the sharpest one, and the reason the tab exists: the profile's `memory_profile_id` is
  read through `memoryProfileService.get()` and shown as that memory profile's **strategy** (`noop` for
  the `stateless` profile), with `Memory profile: <name>` beside it and the strategy's description below.
  It is the value both chat paths resolve at run time (`chat/router.py`, `agent_chat/router.py`), so the
  row shows what a turn runs rather than a default. A profile with no linked memory profile shows
  `default` and says the pipeline falls back to it; a failed fetch shows `unreadable`, says so, and logs
  through `frontendLoggingService` — the tab never guesses.
- **Empty state** — with no profile chosen, one line points at the **Cognitive Profiles** tab, where
  profiles are edited.
- **Show pipeline indicators** — a DaisyUI toggle writing `settings.general.showPipelineIndicators`
  through the settings store. It is the flag `ResponseStream` reads to draw the compact
  `CognitiveIndicator` on the last message.
- **The fetch is sequenced.** A `requestSeq` ref drops a stale memory-profile response, so switching
  profiles quickly cannot show the previous profile's strategy.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `cognitiveProfileService.list()` | Service | The profile dropdown's data |
| `cognitiveProfileService.getComponents()` | Service | The strategy catalog — each row's one-line description |
| `memoryProfileService.get(id)` | Service | The linked memory profile, for its `strategy` |
| `CognitiveProfile`, `MemoryProfile` | Service types | The shapes read and rendered |
| `useSettingsStore` | Store | `general.showPipelineIndicators`, read reactively and written with `updateSettings` |
| `frontendLoggingService` | Service | Logs a failed profile or memory-profile fetch |
| `useState`, `useEffect`, `useRef` (react) | Hooks | Profile list, selection, memory row, load state, the request sequence |

## Usage Example
```tsx
<PipelineConfigTab />
```

## State Used
- `profiles` — fetched once on mount; `selectedId` — the dropdown's own value; `memory` /
  `memoryState` — the linked memory profile and whether the read is idle, in flight, done or failed;
  `loading` — disables the select while the profile list arrives; `requestSeq` — guards the memory read.

## Related Components
- `frontend/src/components/features/cognitive/CognitiveProfilesTab.tsx` — the writer: the CRUD table
  that owns a profile's four parts and its memory-profile link.
- `frontend/src/pages/CognitivePipeline.tsx` — the parent; its first tab renders this component.
- `frontend/src/components/features/agentInteraction/ResponseStream.tsx` — consumes the indicators flag.
- `frontend/src/components/features/cognitive/CognitiveProfileSelector.tsx` — the radio-card picker used
  by the Agent Profiles page; this tab uses a plain `<select>`.
- `frontend/src/components/features/cognitive/__tests__/PipelineConfigTab.test.tsx` — pins the read-only
  contract, including the memory row showing the profile's strategy rather than `default`.
