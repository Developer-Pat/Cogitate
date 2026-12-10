---
title: ProviderConfigModal
type: atlas-component
path: frontend/src/components/features/providers/ProviderConfigModal.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---
# ProviderConfigModal

**Path**: `frontend/src/components/features/providers/ProviderConfigModal.tsx`
**Last Updated**: 2026-12-02

## Purpose

Add / edit a provider configuration (Ollama, OpenAI, Anthropic, OpenRouter, Deepseek, …). A react-hook-form form behind a Zod schema, and **no API calls of its own** — persistence is the caller's `onSave`. In `add` mode it collects a `ProviderConfigCreate`; in `edit` mode a partial `ProviderConfigUpdate` (name and provider_type are immutable once created). The API key is masked with a Show/Hide toggle; on edit the hint follows `provider.has_api_key` ("leave blank to keep it…" vs "No key stored yet…"), and on add it reads "Your API key is stored in the project's .env (gitignored)" — the same plaintext `EnvKeyStore` path `ProviderKeyManager` documents.

**The dialog is the shared `ui/Modal` shell** — a native `<dialog>` + `showModal()`, the panel
sized `56rem` (the width the old `max-w-4xl` meant; measured 896px), with Escape and focus
containment from the browser. It is non-dismissible while `loading`.

**The address is prefilled from the registry.** In `add` mode the modal reads `GET /api/v1/providers` once and fills `base_url` when the picked type has a registry row; a type the registry does not carry (llama.cpp — a server the user runs) keeps the address manual, and its **name still fills from the type**.

**A caller that already knows the state opens it filled.** `initial` seeds the type and address at mount (the first-run Local LLM tab's "Add a provider by hand", which arrives with the server it just dialled). Without `initial` the form behaves as it always has: type `ollama`, the registry's address.

A `HelpButton` (context `providers-config`) sits in the header beside the close button.

## Props Interface

```typescript
interface ProviderConfigModalProps {
  provider: ProviderConfig | null;
  mode: 'add' | 'edit';
  onSave: (config: ProviderConfigCreate | ProviderConfigUpdate) => Promise<void>;
  onCancel: () => void;
  loading?: boolean;
  /** The class seam: limits the provider-type options to the page's class. */
  location?: 'cloud' | 'local';
  /** Opens the form filled instead of empty — the first-run local door's deep link. */
  initial?: { provider_type?: string; base_url?: string };
}
```

Supporting types (from `frontend/src/types/providers.ts`, Phase 4 section):

```typescript
export interface ProviderConfig {
  id: number;
  name: string;
  display_name: string | null;
  provider_type: string;
  base_url: string | null;
  is_active: boolean;
  priority: number;
  config: Record<string, unknown> | null;
  has_api_key: boolean;
  created_at: string;
  updated_at: string;
}

export interface ProviderConfigCreate {
  name: string;
  display_name?: string;
  provider_type: string;
  base_url?: string;
  api_key?: string;
  is_active?: boolean;
  priority?: number;
  config?: Record<string, unknown>;
}

export interface ProviderConfigUpdate {
  display_name?: string;
  base_url?: string;
  api_key?: string;
  is_active?: boolean;
  priority?: number;
  config?: Record<string, unknown>;
}
```

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `react` (`useState`, `useEffect`) | Hook | `showApiKey` visibility toggle; populates form fields when `provider`/`mode` change in edit mode |
| `react-hook-form` (`useForm`, `SubmitHandler`, `Resolver`) | Library | Form state, registration, `handleSubmit`, `onChange` validation mode, `isValid` gate for the submit button |
| `@hookform/resolvers/zod` (`zodResolver`) | Library | Bridges the Zod schema into react-hook-form as the resolver |
| `zod` (`z`) | Library | `configFormSchema` — field validation (name min/max, base_url URL format, priority 1–999) |
| `../../../types/providers` | Types | `ProviderConfig`, `ProviderConfigCreate`, `ProviderConfigUpdate` |

## Usage Example

Used by four surfaces:

- `pages/ProviderDashboard.tsx` — the add/edit provider form.
- `pages/LocalProviders.tsx` — the same form for a local provider.
- `components/features/providers/ProviderKeyManager.tsx` — the first-provider form on the empty
  install's API Keys tab (the create payload carries `api_key`, so the row and its key are made in one
  press).
- `components/features/setup/LocalLLMTab.tsx` — "Add a local provider by hand", opened with
  `initial` set from the server the tab just dialled.

```tsx
import ProviderConfigModal from '../components/features/providers/ProviderConfigModal';

{showConfigModal && (
  <ProviderConfigModal
    provider={editingProvider}
    mode={modalMode}                 // 'add' | 'edit'
    onSave={handleSaveProvider}      // async (config) => Promise<void> — calls the provider config service API
    onCancel={handleCancelModal}
    loading={providersLoading}
  />
)}
```

## State Used

- `showApiKey` (`useState<boolean>`, default `false`) — toggles the API key input between `password` and `text` types.
- `useForm<ConfigFormData>` state — all form field values (`name`, `display_name`, `provider_type`, `base_url`, `api_key`, `is_active`, `priority`), plus `errors` and `isValid` from `formState`. Defaults: `name: ''`, `display_name: ''`, `provider_type: 'ollama'`, `base_url: ''`, `api_key: ''`, `is_active: true`, `priority: 99`.
- `useEffect` — in `edit` mode, seeds the form from `provider` via `setValue` (name, display_name, provider_type, base_url, is_active, priority). Note: `api_key` is intentionally NOT populated on edit — it is write-only.
- Local Zod schema `configFormSchema` (module scope) — `name` (required, ≤100 chars), `display_name` (optional, ≤100), `provider_type` (required), `base_url` (optional URL or empty string), `api_key` (optional), `is_active` (default `true`), `priority` (number 1–999, default 99).
- Local `providerTypes` list (module scope inside component) — `ollama` (Ollama (Local)), `openai`, `anthropic`, `openrouter`, `deepseek`.

## Related Components

- `frontend/src/pages/ProviderDashboard.tsx` — parent page; owns the modal's open state, `editingProvider`, `modalMode`, and the `handleSaveProvider` callback that performs the actual create/update API call.
- `frontend/src/types/providers.ts` — source of `ProviderConfig`, `ProviderConfigCreate`, `ProviderConfigUpdate`, and the `IProviderConfigService` interface (`createProvider` / `updateProvider` methods backing the save flow).
