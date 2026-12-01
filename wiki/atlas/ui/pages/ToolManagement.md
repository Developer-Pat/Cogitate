---
title: Tool Management
type: atlas-page
path: frontend/src/pages/ToolManagement.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Tool Management

**Component**: `frontend/src/pages/ToolManagement.tsx`
**Route**: `/tools` (`frontend/src/config/routes.ts`, title "Tool Management", `requiresAuth: true`); sidebar **Utilities** → "Tool Management"
**Last Updated**: 2026-12-01

## Purpose

The flat tool-registry table: list every tool, select rows, duplicate (placeholder), and delete. Collections of tools live on Toolkits; per-agent assignment lives on Agent Profiles.

## Key Features

- Loads the registry on mount (`toolService.listTools()`); a spinner holds the table until the first response.
- **ToolsTable** — multi-select with a per-row action cell; the page supplies the duplicate/delete handlers, the selected-id set and the loading flag.
- **Duplicate** is a placeholder: an info toast, "Tool duplication is not yet implemented".
- **Delete** — success toast, then a reload. A failure toasts the error and rethrows so the table keeps its row state.
- Load failure — a dismissible `alert-error` above the table, plus a `frontendLoggingService.error` record.
- Help drawer (context `tools`) sits beside the page title.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| ToolsTable | `components/Tools/ToolsTable.tsx` | Table shell — selection, sorting, row actions |
| ToolsTableHeader | `components/Tools/ToolsTableHeader.tsx` | Column headers |
| ToolsTableFilters | `components/Tools/ToolsTableFilters.tsx` | Table filters |
| ToolsTableRow | `components/Tools/ToolsTableRow.tsx` | Row renderer |
| ToolsTableActions | `components/Tools/ToolsTableActions.tsx` | Per-row action buttons |
| ToolsTableBulkActions | `components/Tools/ToolsTableBulkActions.tsx` | Selection actions |
| ToolsTablePagination | `components/Tools/ToolsTablePagination.tsx` | Paging |
| HelpButton | `components/help/HelpButton.tsx` | Help drawer, context `tools` |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `hooks/usePageTitle.tsx` | Document title "Tool Management" |
| useNotificationStore | `stores/notificationStore.ts` | Success/error/info toasts |

## Data Flow

- **Load** — `toolService.listTools()` → `GET /api/v1/tools?limit=100&offset=0` → `setTools(response.tools)`. An unfiltered first page is cached by the service for five minutes; create, update and delete invalidate the cache.
- **Delete** — `toolService.deleteTool(id)` → `DELETE /api/v1/tools/{id}` → reload.
- **Duplicate** — no request; info toast.

## State

Local only: `tools`, `selectedToolIds`, `loading`, `error`. `notificationStore` carries the toasts.

## API Endpoints Called

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/tools` | List tools (`limit=100&offset=0`) |
| DELETE | `/api/v1/tools/{id}` | Delete a tool |

## Related Pages

- [[atlas/ui/pages/ToolCollectionsManagement|Toolkits]] — collections of tools.
- [[atlas/ui/pages/AgentProfiles|Agent Profiles]] — per-agent tool assignment.
