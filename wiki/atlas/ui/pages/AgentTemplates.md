---
title: Agent Templates
type: atlas-page
path: frontend/src/pages/AgentTemplates.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Agent Templates

**Component**: `frontend/src/pages/AgentTemplates.tsx`
**Route**: `/agents/templates` (`frontend/src/config/routes.ts`, title "Agent Templates", `requiresAuth: true`, icon `template`, breadcrumb "Agent Templates"; lazy-loaded)
**Last Updated**: 2026-12-01

## Purpose

Browsing, creating and applying reusable agent templates. A template captures a provider/model pair, a system prompt, a cognitive profile id, an execution mode and fallback/delegation flags, so an agent can be spun up in one step. The page is read-heavy: list from the backend, create through a modal, apply to instantiate an agent.

## Key Features

- **Header** — a "← Back to Agents" button to `/agent-profiles`, the title, and Help (context `agents`). `usePageTitle('Agent Templates', 'Browse and use agent templates')`; the page claims the declared primary input on mount (`claimDeclaredPrimaryInput`, the focus contract's page half).
- **Filter tabs (All / Public / Mine)** — a `join` group over the `filter` state. `All` and `Mine` send no filter param; `Public` adds `public=true`.
- **Server-side search** — `search=<url-encoded>`; the list re-fetches when `filter` or `search` changes.
- **Card grid** — responsive 1/2/3 columns. Each card shows the name, a `Public` badge (with a tooltip) when public, a 2-line-clamped description, provider/model/execution-mode/`profile #<id>` badges, up to five tags with `+N` overflow, the usage count and the created date.
- **Use Template modal** — agent name (required, prefilled `<template name> Agent`) and an optional description; a read-only summary of provider / model / execution mode / cognitive profile; applies through the endpoint and navigates to `/agent-profiles`.
- **Create Template modal** — name (required), provider select (DeepSeek / OpenRouter / Ollama / OpenAI / Anthropic), description, model, comma-separated tags, Execution Mode (Hybrid / Shallow), Cognitive Profile (Default plus ids 1–7: Conversational, Quick Response, Research Standard, Balanced Chat, Code Gen, Research Pro, System Admin), system prompt (required), and "Make template public".
- **Create payload** — name, description, provider, model, system prompt, `is_public`, `tags`, `cognitive_profile_id`, `execution_mode`, `fallback_enabled: true`, `allow_delegation: false`. **No sampling and no budget**: `parameters` is not sent (the form has no sampling control and a template must not hand an invented pair to every agent made from it); `behavior_config` and `preferred_providers` are not sent either.
- **Defaults** — the form starts on `deepseek` / `deepseek-v4-flash`; after a successful create, `resetCreateForm` restores `ollama` / `llama3.2` and clears the rest.
- **Empty states** — a spinner while loading; "No templates found" with a Create Template CTA, hidden while searching.
- **Feedback** — success/error toasts through `useNotificationStore.addNotification` (the backend `detail` is surfaced on error); failures also go to `frontendLoggingService.error`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| HelpButton | `frontend/src/components/help/HelpButton.tsx` | Help drawer, context `agents` |
| Modal | `frontend/src/components/ui/Modal.tsx` | The house shell behind both modals |
| Helmet | `react-helmet-async` (via `usePageTitle`) | Document title and meta description |

Both modals render through the house [[atlas/ui/components/ui/Modal|Modal]] shell at `--dialog-width-md`,
so Escape, the backdrop click, focus containment and focus return come from the native `<dialog>`.
All other UI — card grid, badges, `join` group, alerts, form controls — is inline daisyUI-styled JSX.

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| useState | react | Templates, loading, filter, search, modal visibility, use-form name/description, create-form fields |
| useEffect | react | `loadTemplates()` on mount and when `filter`/`search` change; the focus contract |
| useNavigate | react-router-dom | Back to agents and the post-apply redirect |
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Title "Agent Templates" and meta description |
| useNotificationStore | `frontend/src/stores/notificationStore.ts` | Success/error toasts |

## Data Flow

1. **List** — `loadTemplates()` builds `GET /api/v1/agents/templates?` plus `public=true` (Public tab) and/or `search=<encoded>`; `Mine` sends the same request as `All` (no owner filter). The response's `templates` go to local state.
2. **Create** — the modal form → `POST /api/v1/agents/templates` with the payload above; success toasts, closes, resets and reloads.
3. **Apply** — `POST /api/v1/agents/templates/{id}/apply` with `{name, description}` → success toast → `/agent-profiles`. The backend increments `usage_count`.
4. **Errors** — every failure logs through `frontendLoggingService.error('AgentTemplates', ...)` and shows an error toast whose message falls back to the backend `detail`.
5. **Transport** — `apiClient`: base `VITE_API_URL` (default `http://localhost:8000`), JSON, bearer token from `auth_token`, 10 s timeout, up to three retries with backoff (429 honours `Retry-After`), 401 clears auth and redirects to `/login`.

## State

Only `notificationStore` is shared (toasts). Templates, filters, search and all form state are local `useState`; nothing is cached globally.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/agents/templates?public=&search=` | List templates (server-side filters) |
| POST | `/api/v1/agents/templates` | Create from the modal |
| POST | `/api/v1/agents/templates/{id}/apply` | Create an agent from a template |

Not called here: `GET/PUT/DELETE /api/v1/agents/templates/{id}` and `POST /api/v1/agents/templates/from-agent/{agent_id}` (the save-an-agent-as-template flow on Agent Profiles).

## Related Pages

- [[atlas/ui/pages/AgentProfiles|Agent Profiles]] — back target, post-apply destination, and the `from-agent` flow.
- [[atlas/ui/pages/CognitivePipeline|Cognitive Pipeline]] — the profiles referenced by `cognitive_profile_id`.
- [[atlas/ui/pages/Dashboard|Dashboard]] — the navigation hub.
