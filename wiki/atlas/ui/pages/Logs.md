---
title: Logs
type: atlas-page
path: frontend/src/pages/Logs.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Logs

**Component**: `frontend/src/pages/Logs.tsx`
**Route**: `/logs` (`frontend/src/config/routes.ts`, title "Logs", `requiresAuth: true`, breadcrumb "Logs")
**Last Updated**: 2026-12-01

## Purpose

The logging surface: backend logs (`app.log`) and browser logs (`frontend.log`) in one auto-refreshing table, with server-side search and time filtering, client-side level/source-type filtering, live file-size cards, and maintenance actions (clear files, generate test entries). The filters sit behind a collapsed expander, closed by default.

## Key Features

- **Size cards** — Backend, Frontend, Archives and Total (MB) from the stats endpoint; the active size is backend + frontend, archives = total − active.
- **Auto-refresh** — logs and stats both refetch every second while the tab is active; background tabs pause.
- **Filters expander** — a slim bar with a `Filters` badge, the active-filter count and a chevron; closed by default.
- **Header group** — `PageBanner` (with `hideCommand`) and, in order, the Exa pill (`ExaPromptFlyout`), Refresh, Help (context `logs`). Refresh sits here so it stays visible with the filters closed.
- **Search + Time on one line** — a 300 ms-debounced full-text search (server-side `search`) beside the time presets (All Time / 1h / 6h / 12h / 24h / 7d) and an advanced From/To picker; times go server-side as `from`/`to`.
- **Level + source controls** — level buttons (All / Debug / Info / Warning / Error / Critical) filter client-side; the `Source` select is server-side; the Both / Frontend / Backend segmented control filters client-side. Every selected control renders `btn-active btn-selected`.
- **Pagination** — client-side, page sizes 25 / 50 / 100 / 250 (default 50); resets to page 1 when search, source or time changes.
- **Clear row** — Clear Frontend / Clear Backend / Clear Archives as warning outlines, Clear ALL Logs as the one solid error button. Each clear uses a 5-second abort timeout and refetches on success; Clear Archives is disabled when the archive size is 0.
- **Test Logs dropdown** — generates a full DEBUG→CRITICAL spread into app.log, frontend.log, or both (All); the toast says where to look.
- **Log details modal** — timestamp, message, trace ID, session ID, URL, user agent and context JSON, each with a copy button.
- The page is wrapped in `ErrorBoundary`; title/meta come from `usePageTitle`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| ErrorBoundary | `frontend/src/components/ErrorBoundary.tsx` | Render containment |
| PageContainer | `frontend/src/components/ui/PageContainer.tsx` | Layout wrapper |
| PageBanner | `frontend/src/components/ui/PageBanner.tsx` | Title + tooltip; `hideCommand` seats the Exa pill in the page row |
| ExaPromptFlyout | `frontend/src/components/features/agentInteraction/ExaPromptFlyout.tsx` | The ask-Exa widget |
| HelpButton | `frontend/src/components/help/HelpButton.tsx` | Help drawer, context `logs` |
| LogFilters | `frontend/src/components/logs/LogFilters.tsx` | Filter body: search + time, level + source, advanced range, pagination |
| Pagination | `frontend/src/components/logs/Pagination.tsx` | Prev/next/page controls (inside LogFilters) |
| LogsTable | `frontend/src/components/logs/LogsTable.tsx` | Zebra table with level badges, frontend/backend icons, timestamps, empty/error states |
| LogDetailsModal | `frontend/src/components/logs/LogDetailsModal.tsx` | Full entry + copy buttons |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Document title and meta description |
| useLogs | `frontend/src/hooks/useLogs.ts` | `logsService.getLogs`; key `['logs', filters]`; 1 s refetch; no retry on error |
| useLogStats | `frontend/src/hooks/useLogs.ts` | `logsService.getLogStats`; key `['log-stats-v2']`; 1 s refetch |
| useLogsFilters | `frontend/src/hooks/useLogsFilters.ts` | Client-side level and source-type filtering; persists to sessionStorage under `cogitate_logs_filters` |
| useDebounce | `frontend/src/hooks/useDebounce.ts` | Debounces the search term (300 ms) |
| useQueryClient / useMutation | `@tanstack/react-query` | Mutations and query invalidation for clear/test actions |

## Data Flow

1. **Fetch logs** — `logsService.getLogs` → `GET /api/v1/logs/file/recent?n=1000` plus `search`, `from`, `to`, `source` when set; level and source-type filtering stay client-side. The service lowercases levels and returns `{data, pagination, has_more}`; on API failure it falls back to the in-memory `globalLogStore`.
2. **Fetch stats** — `logsService.getLogStats` → `GET /api/v1/logs/file/stats`; `files['frontend.log'].size_mb`, `files['app.log'].size_mb`, `total_size_mb`.
3. **Transform** — distinct `source` values populate the dropdown; `useLogsFilters` applies level/source-type; pagination slices the filtered array.
4. **Actions** — clears call `DELETE /api/v1/logs/file/clear?...` (frontend / backend / both / archives); tests call `POST /api/v1/logs/test`, `/test/frontend`, `/test/backend`. On success they invalidate the log queries, refetch, and write audit entries through `frontendLoggingService`.
5. **Details** — View opens `LogDetailsModal` with the selected entry.

## State

React Query holds the log and stats caches (the stats key is `log-stats-v2`; the mutation invalidation targets `log-stats` and `logs`). Local: `selectedLog`, `filtersOpen`, `searchTerm`, `fromTime`/`toTime`, `timePreset`, `showAdvancedTime`, `selectedSource`, `pageSize`, `currentPage`. `useLogsFilters` persists its state under `cogitate_logs_filters`; the in-memory `globalLogStore` is the API fallback.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/logs/file/recent?n=&search=&from=&to=&source=` | Recent entries (up to 1000) |
| GET | `/api/v1/logs/file/stats` | File sizes (frontend, app, archives, total MB) |
| DELETE | `/api/v1/logs/file/clear?frontend=true` | Clear the frontend log |
| DELETE | `/api/v1/logs/file/clear?backend=true` | Clear the backend log |
| DELETE | `/api/v1/logs/file/clear?frontend=true&backend=true` | Clear both active logs |
| DELETE | `/api/v1/logs/file/clear?archives=true` | Clear archived logs |
| POST | `/api/v1/logs/test` | Test entries in both files |
| POST | `/api/v1/logs/test/frontend` | Test entries in frontend.log |
| POST | `/api/v1/logs/test/backend` | Test entries in app.log |

Supporting endpoints used elsewhere in the logging subsystem: `GET /api/v1/logs/sources`, `GET /api/v1/logs/{id}`, `POST /api/v1/logs/frontend`, `POST /api/v1/logs/frontend/batch`, and the DB-backed `/api/v1/system/logs` (list / stats / sources / clear).

## Related Pages

- [[atlas/ui/pages/Dashboard|Dashboard]] — surfaces log-derived health signals.
- [[atlas/ui/pages/RagIndex|RAG Index]] — system health and status.
- [[atlas/ui/pages/SystemHistory|System History]] — log-pattern and message-frequency analysis over the same data.
