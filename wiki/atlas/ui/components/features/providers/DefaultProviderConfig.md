---
title: DefaultProviderConfig
type: atlas-component
path: frontend/src/components/features/providers/DefaultProviderConfig.tsx
confidence: high
updated: 2026-12-08
verified: 2026-12-08
tags: [type/component, domain/atlas-ui]
---
# DefaultProviderConfig

**Path**: `frontend/src/components/features/providers/DefaultProviderConfig.tsx`
**Last Updated**: 2026-12-08

## Purpose
Controlled provider + model selector panel used to configure the install's default provider. Renders a provider dropdown and a **filtered model picker**, loading the managed providers and the selected provider's models from the backend. Selections are reported upward via `onProviderChange` / `onModelChange` — the component persists nothing; the parent saves with `PUT /api/v1/providers/default`. Named export, no default.

**Defaults are empty, not guesses.** Every `current*` prop defaults to `''` and the select starts at 0. When the providers arrive and the current selection is not among them — a fresh install, with no default yet — the **first provider** is selected and reported upward. It never seeds `1` / `llama3.2:latest`.

**The stored model is always an option.** If the current model is not in the provider's catalogue (`deepseek-v4-flash` against a list carrying `deepseek-flash`), or a filter hides it, it is offered explicitly as `<name> (current)` / `<name> (selected)`; a select with no matching option renders blank and the first Save would silently replace a working model string.

Provider labels print the type only when it differs from the name, and a `• Current Default` marker rides the provider that carries the flag.

## The list is narrowed before it is drawn

OpenRouter's catalogue is ~440 rows, so the picker offers four facets above the list plus a text search:

| Facet | Rule |
|---|---|
| **Free only** | both prices are declared zero (`is_free`, else the flat or nested `pricing` figures) |
| **Tools only** | `supported_parameters` contains `tools` (the field OpenRouter actually sends), else `function_calling` |
| **Minimum context** | `Any context` / `≥ 32k` / `≥ 128k` / `≥ 1M` against `context_length` |
| **Vendor** | the `vendor/` prefix of the model id; the control only renders when more than one vendor exists |

A live line reports `N of M models match`. Each option **carries the model id as its value** — the slug every other layer dials — and shows `display_name`/`name` with `· free` and `· no tools` markers. The marker for tools is omitted when the payload says nothing, never guessed.

## Props Interface
```typescript
interface DefaultProviderConfigProps {
  currentProviderId?: number;
  currentProviderName?: string;
  currentProviderType?: string;
  currentModel?: string;
  onProviderChange: (providerId: number, providerName: string, providerType: string) => void;
  onModelChange: (model: string) => void;
  className?: string;
}
```

Internal data shapes (not exported):
```typescript
interface ProviderInfo {
  id: number;
  name: string;
  provider_type: string;
  is_active: boolean;
  is_default: boolean;
}

interface ModelInfo {
  id: string;                    // the slug the option carries
  name: string;
  display_name?: string;
  description?: string;
  context_length?: number | null;
  pricing_prompt?: number | null;
  pricing_completion?: number | null;
  pricing?: { prompt?: number | null; completion?: number | null };
  is_free?: boolean;
  function_calling?: boolean;
  supported_parameters?: string[];
  top_provider?: string | null;
}
```

Destructuring defaults: every `current*` prop defaults to `''`; `currentProviderType` is captured as `_currentProviderType` and unused; `className = ''`.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useEffect`, `useMemo`) | Hooks | Local state for provider/model lists, loading flags, selections and the four facets; the vendor list and the filtered model list are memos over the loaded catalogue |
| `apiClient` (`../../../services/apiClient`) | Service | HTTP client used for the two read-only API calls below |

API calls made by this component (read-only):
- `GET /api/v1/providers/managed` → `{ providers: ProviderInfo[] }` — fetch managed providers on mount.
- `GET /api/v1/providers/managed/{providerId}/models` → `{ models: ModelInfo[] }` — fetch models for the selected provider (on failure, `models` is reset to `[]`).

Save behavior: saving is **not** performed here. The consumer (`SetupDefaultModel`) persists the
selection via `PUT /api/v1/providers/default` with body `{ provider_id, model }` and then re-reads the
stored default.

## Usage Example
```tsx
// Rendered by components/features/setup/SetupDefaultModel.tsx (the Setup page's Model tab).
// It mounts the selector only after the stored default has been read, keyed by that provider:
// the selector loads its model list from the provider it is given at mount.
<DefaultProviderConfig
  key={defaultProvider?.provider_id ?? 'none'}
  currentProviderId={defaultProvider?.provider_id}
  currentProviderName={defaultProvider?.provider_name}
  currentProviderType={defaultProvider?.provider_type}
  currentModel={defaultProvider?.model_name}
  onProviderChange={handleProviderChange}
  onModelChange={handleModelChange}
/>
```

## State Used
| State | Type | Notes |
|---|---|---|
| `providers` | `ProviderInfo[]` | Loaded once on mount from `/api/v1/providers/managed`; empty until fetch completes |
| `models` | `ModelInfo[]` | Reloaded whenever `selectedProviderId` changes; cleared on fetch failure |
| `loadingProviders` / `loadingModels` | `boolean` | Drive the `disabled` attribute and "Loading..." placeholder options |
| `selectedProviderId` | `number` | Initialized to `currentProviderId ?? 0`; re-synced from props; falls to the first provider when the current one is absent |
| `selectedModel` | `string` | Initialized to `currentModel`; reset to `''` when the provider changes |
| `modelSearch` | `string` | Filter text for the model picker; reset to `''` when the provider changes |
| `freeOnly` / `toolsOnly` | `boolean` | Facet checkboxes; `toolsOnly` keeps only rows that DECLARE `tools` |
| `minContext` | `number` | Context floor in tokens (`0` = none) |
| `vendor` | `string` | Vendor prefix filter, `''` = all |

All state is local via `useState`; no stores or context are used.

## Related Components
- `frontend/src/components/features/setup/SetupDefaultModel.tsx` — its only consumer; renders it on the
  Setup page's Model tab, owns the stored default, and performs the save (`PUT /api/v1/providers/default`)
  followed by a re-read.
- `frontend/src/pages/SetupPage.tsx` — the page that hosts `SetupDefaultModel`.
- `frontend/src/services/apiClient.ts` — shared HTTP client used for fetching providers and models.
