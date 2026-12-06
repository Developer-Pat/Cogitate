---
title: ProviderKeyManager
type: atlas-component
path: frontend/src/components/features/providers/ProviderKeyManager.tsx
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/component, domain/atlas-ui]
---

# ProviderKeyManager

**Path**: `frontend/src/components/features/providers/ProviderKeyManager.tsx`
**Last Updated**: 2026-12-02

## Purpose

The one place to see, set, rotate and clear provider API keys — the Setup page's **API Keys** tab.

**There is one key store: the project's gitignored `.env`.** A key source is therefore `env` or `none`; there is no database-stored key. Setting or rotating a key rewrites its `.env` entry through `PUT /api/v1/providers/managed/{id}/key`, and the backend's `EnvKeyStore` owns the write.

## Props

```typescript
interface ProviderKeyManagerProps {
  loading?: boolean                    // accepted, unused (`_loading`)
  location?: 'cloud' | 'local'         // the class seam: 'cloud' hides the keyless local rows
}
```

## Behaviour

- **Load** — `GET /api/v1/providers/managed/keys` returns every provider's key status (`provider_id`, `provider_name`, `provider_type`, `key_source: 'env' | 'none'`, `has_key`). The install's **total** is kept before the `location` filter, so a local page with no local rows is not mistaken for an install with no providers.
- **Table** — Provider / Type / Key Source badge / Actions. `env` is `badge-info badge-outline` "Env (.env)"; `none` is `badge-ghost` "None". Each badge carries its hint via `tooltip data-tip`.
- **Actions** — `Set Key` when there is no key, `Rotate` when there is; `Clear` only when a source exists. An `ollama` row with no key reads "No key needed (local)" instead of buttons.
- **Set / Rotate modal** — a fixed-overlay `div` (`role="dialog"`, backdrop click, no native `<dialog>`
  so no Escape path) around a panel `w-full max-w-[var(--dialog-width-sm)]` — the 500px
  `--dialog-width-sm` token, written as an arbitrary value because a named `max-w-*` key resolves
  against this project's spacing namespace rather than a content width. The form holds a password input with Show/Hide (the toggle is kept out of the Tab order), a line saying the key is written to `.env` and used on the next request, plus the precedence sentence when the provider already uses a `.env` key. `Store Key` / `Rotate Key`, `Saving...` while in flight; a blank key is refused with a toast.
- **Clear** — a native `window.confirm`, then `DELETE …/key`, a toast, and a reload.
- **Empty install** — `total === 0` renders "No provider on this install yet…" with **Add your first provider**, which opens `ProviderConfigModal` in `add` mode; the create payload carries `api_key`, so the provider row and its key are made in one press.

Every mutation emits a toast; errors go to `frontendLoggingService` and to an error toast.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/providers/managed/keys` | Every provider's key status |
| PUT | `/api/v1/providers/managed/{id}/key` | Write/rotate the `.env` entry (`{ api_key }`) |
| DELETE | `/api/v1/providers/managed/{id}/key` | Remove the `.env` entry |
| POST (via `providerConfigService.createProvider`) | the providers API | The first-provider form |

Route ordering matters on the backend: `/managed/keys` must be registered before `/managed/{provider_id}`, or FastAPI shadows it with an int-parse error.

## Tests

`frontend/src/components/features/providers/__tests__/ProviderKeyManager.test.tsx` (render, set, clear) and `ProviderKeyManager.empty.test.tsx` (the first-provider path).

## Related

- [[atlas/ui/pages/SetupPage|SetupPage]] — hosts it on the API Keys tab; the header carries the `setup-keys` help context.
- `frontend/src/components/features/providers/ProviderConfigModal.tsx` — the first-provider form.
- `frontend/src/utils/providerLocation.ts` — `providerLocationOf`, the cloud/local derivation behind the `location` filter.
