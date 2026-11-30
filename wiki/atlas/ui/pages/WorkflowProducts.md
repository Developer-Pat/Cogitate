---
title: Workflow Products
type: atlas-page
path: frontend/src/pages/WorkflowProducts.tsx
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/page, domain/atlas-ui]
---

# Workflow Products

**Component**: `frontend/src/pages/WorkflowProducts.tsx`
**Route**: `/workflow-products` (title "Workflow Products", `requiresAuth: true`, icon `inbox`) — the
Workflows section of the sidebar (nav label "Products").
**Last Updated**: 2026-11-30

## Purpose

The **display channel** of the workflow product distribution layer: shows the products (digests,
alerts, reports) delivered by workflow runs. It reads the display index
(`data/monitor/products.json`) through `GET /api/v1/workflows/products`, which the
`DisplayDistributor` writes when a run delivers a product.

## Key features

- **The catalog table** — Type badge, Title, Workflow, Delivered, and View. Products proliferate (a
  5-minute trigger alone makes 288 a day), so the table carries the collection pattern: a search box
  (title or workflow), a type filter, and pagination at **20 rows a page**.
- **Auto-reload** — a silent 15 s poll re-reads the index so a new product appears without a manual
  refresh. Failures during the poll are swallowed: polling must never raise a toast.
- **Report modal** — View opens the product body through `ReportViewer` (ReactMarkdown + remark-gfm +
  rehype-highlight, the Wiki Viewer's rendering), headed by the title and a
  `type · from <template> · <delivered>` line.
- **Open full view** — the modal links to `/products/:path`
  ([[atlas/ui/pages/ProductViewer|ProductViewer]]), the addressable page for a report that outgrows
  the modal; the link carries the filename.
- **Clear** — the stale-data reset: the button appears when products exist, a confirmation dialog
  names that it cannot be undone, and `DELETE /api/v1/workflows/products` removes the product files
  and the index (the monitor's `state.json` is kept). The toast carries the number of files cleared.
- Both modals are plain styled panels inside their own overlay — not the DaisyUI `modal-box` class,
  which renders nothing without a `.modal` wrapper.

## Components used

| Component | Path | Purpose |
|---|---|---|
| ErrorBoundary | `frontend/src/components/ErrorBoundary.tsx` | Wraps the page |
| PageBanner | `frontend/src/components/ui/PageBanner.tsx` | Header + action slot (Refresh, Clear) |
| ReportViewer | `frontend/src/components/ReportViewer.tsx` | The product body (markdown, syntax-highlighted) |
| Link | `react-router-dom` | The full-view link |
| useWorkflowToastPreference | `frontend/src/stores/workflowToastPreference.ts` | Whether a delivered product also raises a toast |

## Data flow

1. **Mount** — `workflowService.getWorkflowProducts()` → `GET /api/v1/workflows/products?limit=50`
   into table state.
2. **Filter / paginate** — client-side `useMemo` (search, type filter, page slice).
3. **Poll** — every 15 s the same request refreshes the list silently, so new products arrive
   without a refresh.
4. **View** — `setViewing(product)` opens the report; **Open full view** navigates to
   `/products/<filename>` and closes the modal.
5. **Clear** — confirmation → `workflowService.clearWorkflowProducts()` →
   `DELETE /api/v1/workflows/products` → empty state + a toast carrying the cleared count.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/workflows/products?limit=50` | List products (display index); polled every 15 s |
| DELETE | `/api/v1/workflows/products` | Clear all product files and the index |

## Related

- [[atlas/ui/pages/ProductViewer|ProductViewer]] — the full page one product opens into.
- [[dev-notes/workflows/product-distribution|Workflow Product Distribution]] — the distribution layer.
- [[atlas/api/routers/workflows|Workflows API]] — products + executions endpoints.
- [[atlas/ui/pages/WorkflowAutomation|Workflow Automation]] — the triggered-execution sibling.
