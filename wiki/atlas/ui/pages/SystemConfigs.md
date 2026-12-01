---
title: System Configs
type: atlas-page
path: frontend/src/pages/SystemConfigsPage.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---

# System Configs

**Component**: `frontend/src/pages/SystemConfigsPage.tsx`
**Route**: `/system-configs` (`frontend/src/config/routes.ts`, title "System Configs", `requiresAuth: true`, icon `server`, breadcrumb "System Configs"); sidebar **Configuration**
**Last Updated**: 2026-12-01

## Purpose

The Configuration section's roundup: the backend's live status, its host/application details, and the pointers to the pages where configuration lives.

## Key Features

- **The system status card** — health (`healthy` in success, anything else in error), uptime formatted `Xd Xh Xm`, version, environment, Python version. Source: `GET /api/v1/system/status`.
- **The system info card** — application name + version, hostname, platform, architecture, Python implementation + version. Source: `GET /api/v1/system/info`.
- **The config surfaces card** — six links with one-line hints: Settings, Cloud Providers, Pipeline Config, Speech, Local Services, Notifications.
- **Refresh** — re-pulls both endpoints; the button reads "Refreshing…" while in flight.
- **Error** — an `alert-error` above the cards with the message; each card separately reads "Loading…" or "Unavailable" when its half has no data.
- The page is wrapped in `ErrorBoundary` and titled through `usePageTitle`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| ErrorBoundary | `frontend/src/components/ErrorBoundary.tsx` | Render containment |
| PageBanner | `frontend/src/components/ui/PageBanner.tsx` | Title + tooltip |
| Link | `react-router-dom` | The config-surface pointers |

## Data Flow

- Both endpoints are fetched in parallel on mount and on Refresh: `apiClient.get('/api/v1/system/status')` and `apiClient.get('/api/v1/system/info')`.
- The config-surface list is a static array rendered as router links.

## State

Local: `status`, `info`, `error`, `loading`.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/system/status` | Health, uptime, version, environment, Python |
| GET | `/api/v1/system/info` | Application, host, platform, architecture, Python |

## Related Pages

- [[atlas/ui/pages/Settings|Settings]] · [[atlas/ui/pages/ProviderDashboard|Cloud Providers]] · [[atlas/ui/pages/CognitivePipeline|Pipeline Config]] · [[atlas/ui/pages/Speech|Speech]] · [[atlas/ui/pages/LocalServicesPage|Local Services]] · [[atlas/ui/pages/NotificationsConfig|Notifications]] — the pages this roundup points at.
