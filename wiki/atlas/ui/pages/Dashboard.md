---
title: Dashboard
type: atlas-page
path: frontend/src/pages/Dashboard.tsx
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/page, domain/atlas-ui]
---
# Dashboard

**Component**: `frontend/src/pages/Dashboard.tsx`
**Route**: `/` — the landing page (`frontend/src/config/routes.ts`, title "Dashboard", `requiresAuth: true`)
**Last Updated**: 2026-11-30

## Purpose

The landing page, and a composition only: the install's readiness verdict, quick navigation, the
shutdown control beside the last-exit record, the visual-check links, and a preview of the Message
Center. Each section is a card that owns its own data; the page's only own state is whether the
About dialog is open.

## Layout, top to bottom

**Header** — logo, "Cogitate Dashboard", the backend status pill (compact, bottom tooltip), the
version, the build-mode badge and switch, cache refresh, and Help (context `dashboard`).

The logo is a **button**: it opens the About dialog (`AboutModal`) — the app had no about surface,
so the version line was the only statement of what the thing is. The dialog carries the mark, the
tagline, the version, the licence, and four wallpapers served from `frontend/public/wallpapers/`
(WebP, 2560×1600, 28–64 KB each); each opens the full-size file in a new tab. The dialog is
rendered by the page (outside the padded container) while `aboutOpen` is true.

The version is read from the **build-time constant** `VITE_APP_VERSION` first, then
`localStorage.app_version` (written by `CacheBuster`'s effect), then `0.0.0` — the constant first so a
first render or a fresh browser profile does not print `v0.0.0` on a real release.

- **ReadinessCard** — first on the page, the install's one verdict (`readinessService` →
  `GET /api/v1/setup/readiness`). The state sits ON the card as one headline, red when something is
  owed; each item carries the door to the page that fixes it, and blocked items are listed without
  being phrased as instructions. An install that cannot answer a single message reads as unready here
  instead of looking healthy.
- **NavigationCards** — quick links (Agent Chat, Sessions, Logs, Wiki) beside a `SetupNavCard`.
- **LifecycleCard** — the shutdown button and the last-exit record on one surface
  (`lifecycleService`). The button produces the thing the card reports, which is what makes an unclean
  exit visible instead of buried in a log. A request that never gets a reply is the **expected**
  outcome of stopping the app: the service resolves it as `dropped: true` and the card says
  "stopping…", never an error toast.
- **VisualCheckCard** — a static list of pages to spot-check by eye (Component Gallery, Agent
  Profiles, Workflow Automation, Cloud Providers…), one link each with the reason to look.
- **MessagePreviewCard** — the five most recent system messages, the unread count, and a "View all"
  link to `/messages`; reads `messageStore` directly, no request of its own.

The whole page is wrapped in `ErrorBoundary`.

## Components used

| Component | Path | Purpose |
|---|---|---|
| BackendStatusIndicator | `components/ui/BackendStatusIndicator.tsx` | Live backend health pill (compact) |
| BuildModeBadge | `components/BuildModeBadge.tsx` | `DEV` / `PROD` — which build is served |
| BuildModeSwitch | `components/BuildModeSwitch.tsx` | The build-switch dialog |
| CacheBuster | `components/CacheBuster.tsx` | Version check, cache refresh, writes `app_version` |
| HelpButton | `components/help/HelpButton.tsx` | Help drawer, context `dashboard` |
| ReadinessCard | `components/dashboard/ReadinessCard.tsx` | The install verdict + the doors |
| NavigationCards | `components/dashboard/NavigationCards.tsx` | Quick navigation + Setup card |
| LifecycleCard | `components/dashboard/LifecycleCard.tsx` | Shutdown / restart + last-exit record |
| VisualCheckCard | `components/dashboard/VisualCheckCard.tsx` | Static spot-check links |
| MessagePreviewCard | `components/dashboard/MessagePreviewCard.tsx` | Recent messages + unread count |
| AboutModal | `components/dashboard/AboutModal.tsx` | The about box + the wallpapers, opened by the logo |
| ErrorBoundary | `components/ErrorBoundary.tsx` | Crash containment |

The logo's tooltip is the inline `tooltip tooltip-bottom` + `data-tip` idiom, not the `Tooltip`
component.

## Data flow

| Surface | Source |
|---|---|
| Readiness verdict | `readinessService.get()` → `GET /api/v1/setup/readiness` |
| Last exit | `lifecycleService.getLastShutdown()` → `GET /api/v1/system/shutdown/last` |
| Shutdown / restart | `lifecycleService.stop()` / `.restart()` → `POST /api/v1/system/shutdown`, `POST /api/v1/system/restart` (both send `confirm: true`) |
| Messages | `messageStore` (client state; no request from this page) |
| Navigation | Static list + `SetupNavCard` |
| Version | `VITE_APP_VERSION` → `localStorage.app_version` → `0.0.0` |

## State

No local page state. `messageStore` feeds the preview; `notificationStore` carries the lifecycle
card's outcomes; the readiness and exit cards hold their own `useState` and load on mount.

## Related pages

- `/setup` — the page the readiness doors open.
- [[atlas/ui/pages/Messages|Messages]] — the Message Center behind the preview.
- [[atlas/ui/pages/Logs|Logs]] · [[atlas/ui/pages/Analytics|Analytics]] · [[atlas/ui/pages/SystemHistory|SystemHistory]] — the detail pages behind the summary cards.
