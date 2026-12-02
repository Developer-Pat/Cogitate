---
title: PipelineConfigTab
type: atlas-component
path: frontend/src/components/features/cognitive/PipelineConfigTab.tsx
confidence: high
updated: 2026-12-02
verified: 2026-12-02
tags: [type/component, domain/atlas-ui]
---
# PipelineConfigTab

**Path**: `frontend/src/components/features/cognitive/PipelineConfigTab.tsx`
**Last Updated**: 2026-12-02

## Purpose
The Cognitive Pipeline page's **Pipeline** tab: one strategy dropdown per pipeline component, a profile dropdown that fills them, Reset to Defaults, and the global "Show pipeline indicators" toggle.

## Props Interface
```typescript
export interface PipelineConfig {
  context_builder: string
  executor: string
  memory_manager: string
  response_formatter: string
}

interface PipelineConfigTabProps {
  config: PipelineConfig
  onConfigChange: (config: PipelineConfig) => void
}
```

## Behaviour

- **Profile dropdown** (`— Manual Configuration —` plus every profile, name and description): picking a profile writes its `context_builder`, `executor` and `response_formatter` into the config — and sets `memory_manager` to `'default'`, since the profile's own memory profile is not mapped here. Manual overrides stay allowed and do not clear the selection.
- **Strategy dropdowns** — the options per component, with the selected option's description under it:

| Component | Options |
|---|---|
| Context Builder 🔍 | default, minimal, augmented, skill_aware |
| Executor 🧠 | default, fast, hybrid, stub |
| Memory Manager 💾 | default (in-memory sliding window, 50 turns), noop, kv_store |
| Response Formatter ✍️ | default, direct_yield, structured |

- **Reset to Defaults** — clears the profile selection and sets all four components to `default`.
- **Show pipeline indicators** — a DaisyUI toggle writing `settings.general.showPipelineIndicators` through the settings store. It is the flag `ResponseStream` reads to draw the compact `CognitiveIndicator` on the last message.
- The tab's closing Tip promises "a quick-toggle icon in the Agent Chat header"; **no such control exists** — this toggle is the only one.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `cognitiveProfileService.list()` | Service | The profile dropdown's data |
| `CognitiveProfile` | Service type | Profile shape (`context_builder`, `executor`, `response_formatter`, `memory_profile_name`) |
| `useSettingsStore` | Store | `general.showPipelineIndicators`, read reactively and written with `updateSettings` |
| `frontendLoggingService` | Service | Logs a failed profile fetch |
| `useState`, `useEffect` (react) | Hooks | The fetched profile list, the selected profile id, the loading flag |

## Usage Example
```tsx
<PipelineConfigTab config={pipeline} onConfigChange={setPipeline} />
```

## State Used
- `profiles` — fetched once on mount; `selectedProfileId` — the dropdown's own value (not derived from `config`); `loading` — disables the profile select while fetching.

## Related Components
- `frontend/src/components/features/cognitive/CognitiveProfileSelector.tsx` — the richer radio-table picker used in the agent profile editor; this tab uses a plain `<select>`, not that component.
- `frontend/src/pages/CognitivePipeline.tsx` — the parent; its `pipeline` tab renders this component.
- `frontend/src/components/features/agentInteraction/ResponseStream.tsx` — consumes the indicators flag.
