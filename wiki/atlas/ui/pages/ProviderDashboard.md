---
title: Provider Dashboard
type: atlas-page
path: frontend/src/pages/ProviderDashboard.tsx
confidence: high
updated: 2026-12-03
verified: 2026-12-03
tags: [type/page, domain/atlas-ui]
---
# Provider Dashboard

**Component**: `frontend/src/pages/ProviderDashboard.tsx`
**Route**: `/providers/cloud` — the cloud-class roof (title "Cloud Providers"). `/providers` and
`/provider-dashboard` are **redirects** to it (`replace`), kept for old links. The local daemons are
`frontend/src/pages/LocalProviders.tsx` at `/providers/local`.
**Last Updated**: 2026-11-30

## Purpose

Manages the **cloud-class** providers: configure them, check one on demand, see their usage, manage
the curated model list, and browse a provider's model catalogue. The two SETUP acts — the provider
keys and the default chat model — are deliberately NOT here: they live on the Setup page, one
implementation each, and this page hands the reader the door through the readiness tiles.

## The header

Title "Cloud Providers", the subtitle, and a cross-link line — *"Which service each capability uses,
and its fallbacks — see Capabilities"* — pointing at `/providers/capabilities`. On the right, the
**HelpButton** (which opens the active tab's help context) and **Add Provider**.

## The setup tiles

`SetupTiles` renders above the tabs: the readiness items (provider + key, chat model, agents, the
optional runtime) as cards whose `href` is the item's own. They are the same payload the Dashboard's
verdict card renders — not a second grade assembled in the browser.

## The tabs — three, in the URL

**Curated (the one that opens) · Overview · Usage.**

The active tab lives in the URL (`?tab=usage`), so a reload, a shared link or a Back/Forward move
lands on the same tab; an absent or unrecognised value falls back to Curated. Switches use `replace`,
so Back leaves the page rather than walking the tabs visited. `TAB_KEYS` is the union, and
`HELP_CONTEXT` is a `Record<ProviderTab, string>` — a tab added or removed without a help case is a
**type error**, where a chained ternary used to fall through to its last branch.

| Tab | Renders | Help context |
|---|---|---|
| Curated | `CuratedModelsManager` | `providers-curated` |
| Overview | the cloud provider cards and their actions | `providers-overview` |
| Usage | `UsageDashboard` | `providers-usage` |

## An Overview provider card

Name, an Active / Inactive badge, an API-Key badge when one is stored, the base URL, and its actions:

- **Edit** — `ProviderConfigModal` (display name, base URL, API key, active, priority).
- **Health** — opens [[atlas/ui/components/features/providers/ProviderHealthModal|ProviderHealthModal]],
  which runs the live check on open.
- **Models** — opens the model browser panel (below).
- **Sync Settings** — expands `ModelSyncScheduler` for that provider (the label flips to "Hide Sync
  Settings" while open).

The list is filtered by `providerLocationOf(p) === 'cloud'`, so a local daemon cannot appear here;
the filter tolerates a stale backend row with no location by falling back rather than dropping it.

## Usage

`UsageDashboard` receives the usage payloads and the loading flag, and reports period changes back to
the page. **The period is the page's state** (`usagePeriod`, `'monthly'` to start), handed to
`useUsage` as an argument, so the hook's own dependency reloads when it changes — the selection is not
kept inside the dashboard widget, where a change would repaint the control and refetch the same
figures.

## The modal shell

Every modal on this page renders through
[[atlas/ui/components/features/providers/ProviderModal|ProviderModal]]: a native
`<dialog className="modal">` opened with `showModal()`, holding the house PLAIN panel
(`--dialog-width-*` + `p-6`) and **never** `modal-box`. Native supplies Escape, focus containment,
focus return and the top layer; the panel takes the caret on open; `dialog.modal::backdrop` in
`frontend/src/index.css` supplies the house dim. The model browser takes the `xl` token (1000px), the health
modal the `md` token (600px).

## Model browser

Rendered inside `ProviderModal` (`xl`): `ModelFilters` (search, sort, free-only, capabilities) over
`ModelTable` (paginated). Its own state — filters, page, results, loading, error, cache flag — lives
on the page. Selecting a model writes it to `sessionStorage.selectedModel` and closes the panel.

## Components used

| Component | Path | Purpose |
|---|---|---|
| PageContainer / PageBanner | `components/ui/PageContainer.tsx`, `PageBanner.tsx` | Layout + error banner (providers, usage, schedule errors) |
| Tooltip | `components/ui/Tooltip.tsx` | Tab, action and header tooltips |
| HelpButton | `components/help/HelpButton.tsx` | Per-tab help context |
| SetupTiles | `components/features/providers/SetupTiles.tsx` | The readiness items and their doors |
| ProviderConfigModal | `components/features/providers/ProviderConfigModal.tsx` | Provider CRUD |
| ProviderModal | `components/features/providers/ProviderModal.tsx` | The modal shell |
| ProviderHealthModal | `components/features/providers/ProviderHealthModal.tsx` | The live health report |
| ModelSyncScheduler | `components/features/providers/ModelSyncScheduler.tsx` | Sync schedule per provider |
| CuratedModelsManager | `components/features/providers/CuratedModelsManager.tsx` | The curated list |
| UsageDashboard | `components/features/providers/UsageDashboard.tsx` | Usage stats |
| ModelFilters / ModelTable | `components/features/providers/ModelBrowser/` | The model browser panel |

## Hooks used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `hooks/usePageTitle.ts` | Document title ("Cloud Providers") |
| useProviderConfig | `hooks/useProviderConfig.ts` | Provider list + CRUD |
| useUsage | `hooks/useUsage.ts` | Usage metrics, keyed by the page's period |
| useSyncSchedule | `hooks/useSyncSchedule.ts` | Sync schedule + run status |

## Data flow

- Providers: `GET /api/v1/providers/config` (via `providerConfigService`), filtered to the cloud class
- Health: `POST /api/v1/providers/config/{id}/test` — from the health modal's own call
- Usage: `GET /api/v1/providers/usage`, re-requested when the period changes
- Sync: `GET/PUT /api/v1/providers/config/{id}/sync-schedule`
- Models: `modelBrowserService` over `GET /api/v1/providers/models`

## State

Component state holds the selected provider (whose sync panel is open), the config modal's mode and
target, the model browser's provider and its filters/page/results, the health modal's provider, and
`usagePeriod`. The active tab is **not** state — it is the URL. Toasts for CRUD outcomes come from
`notificationStore`; request failures are also logged through `frontendLoggingService`.

## Related pages

- [[atlas/ui/pages/LocalProviders|LocalProviders]] — the local counterpart (same `POST /{id}/test`
  check on its cards, no modal).
- [[atlas/ui/pages/ProviderModelsBrowser|ProviderModelsBrowser]] — a standalone model browser.
- [[atlas/ui/pages/ProviderCapabilities|ProviderCapabilities]] — the cross-linked capability surface.
