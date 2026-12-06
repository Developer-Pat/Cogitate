---
title: DefaultProviderConfig
type: atlas-component
path: frontend/src/components/features/providers/DefaultProviderConfig.tsx
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/component, domain/atlas-ui]
---
# DefaultProviderConfig

**Path**: `frontend/src/components/features/providers/DefaultProviderConfig.tsx`
**Last Updated**: 2026-12-02

## Purpose
Controlled provider + model selector panel used to configure the install's default provider. Renders a provider dropdown and a **searchable model picker** (filter input + select), loading the managed providers and the selected provider's models from the backend. Selections are reported upward via `onProviderChange` / `onModelChange` — the component persists nothing; the parent saves with `PUT /api/v1/providers/default`. Named export, no default.

**Defaults are empty, not guesses.** Every `current*` prop defaults to `''` and the select starts at 0. When the providers arrive and the current selection is not among them — a fresh install, with no default yet — the **first provider** is selected and reported upward. It never seeds `1` / `llama3.2:latest`.

**The stored model is always an option.** If the current model is not in the provider's catalogue (`deepseek-v4-flash` against a list carrying `deepseek-flash`), it is offered explicitly as `<name> (current)`; a select with no matching option renders blank and the first Save would silently replace a working model string.

Provider labels print the type only when it differs from the name, and a `• Current Default` marker rides the provider that carries the flag.

## Intuitiveness changes (2026-08-03, Phase 3)
- **Provider labels** no longer show the type parenthetically when it equals the name (`ollama` instead of `ollama (ollama)`); the type is shown only when it differs (`openrouter (openrouter)` → `openrouter`).
- **Model selection is searchable**: a filter input (`modelSearch` state) narrows the provider's catalog by name/display-name before rendering the select; resets on provider change. This fixes the previous 341-option unscrollable native select.
- The model dropdown still loads via `GET /api/v1/providers/managed/{providerId}/models` — which now returns Ollama Cloud models too (discovery dispatch gained the `ollama_cloud` branch; see discovery_service atlas note).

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
  name: string;
  display_name?: string;
}
```

Destructuring defaults: every `current*` prop defaults to `''`; `currentProviderType` is captured as `_currentProviderType` and unused; `className = ''`.

## Dependencies
| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useEffect`) | Hooks | Local state for provider/model lists, loading flags and selections; loads providers on mount, syncs internal state when props change, reloads models whenever `selectedProviderId` changes |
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

All state is local via `useState`; no stores or context are used.

## Related Components
- `frontend/src/components/features/setup/SetupDefaultModel.tsx` — its only consumer; renders it on the
  Setup page's Model tab, owns the stored default, and performs the save (`PUT /api/v1/providers/default`)
  followed by a re-read.
- `frontend/src/pages/SetupPage.tsx` — the page that hosts `SetupDefaultModel`.
- `frontend/src/services/apiClient.ts` — shared HTTP client used for fetching providers and models.
