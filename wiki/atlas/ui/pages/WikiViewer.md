---
title: Wiki Viewer
type: atlas-page
path: frontend/src/pages/WikiViewer.tsx
confidence: high
updated: 2026-12-21
verified: 2026-12-21
tags: [type/page, domain/atlas-ui]
---
# Wiki Viewer

**Component**: `frontend/src/pages/WikiViewer.tsx`
**Route**: `/wiki/*` — the tree at `/wiki`, a page at `/wiki/{path}`; and `/web/*` — the untracked project design site (`web/`, gitignored): its tree at `/web`, a page at `/web/{path}` (route config: `frontend/src/config/routes.ts`, `requiresAuth: false`)
**Last Updated**: 2026-12-21

## Purpose
Renders a markdown site: sidebar tree of files/directories, page content (with wikilinks, GFM, Mermaid diagrams), and HTML diagram files in iframes. One viewer serves two roots — the tracked wiki (`/wiki`, `/api/v1/wiki`) and the untracked project design site (`/web`, `/api/v1/web`); the site is derived from the pathname and sets the API base, the route base, the sidebar label and the root page.

## Key Features
- **WikiSidebar**: recursive tree from `GET /api/v1/wiki` (or `/api/v1/web` on the web site); directories expanded, active page highlighted
- **Markdown rendering**: ReactMarkdown + remark-gfm; wikilinks `[[page-name]]` converted to links inside the current site (`/wiki/{name}` or `/web/{name}`, Link component); external links open in new tab
- **Frontmatter display**: confidence badge (high/medium/low), tags, updated date
- **HTML diagrams**: served as text/html -> rendered in sandboxed iframe
- **Breadcrumb** navigation; browser back/forward via popstate handler
- Loading / error states (404 'Page not found', generic error)

## Components Used
| Component | Path | Purpose |
|-----------|------|---------|
| WikiSidebar | inline in page | Wiki tree navigation |
| ReactMarkdown | react-markdown (lib) | Markdown -> HTML |
| remarkGfm | remark-gfm (lib) | GitHub-flavored markdown |
| Link | react-router-dom | Internal navigation |

## Hooks Used
| Hook | Path | Purpose |
|------|------|---------|
| useLocation | react-router-dom | Current wiki path |
| useNavigate | react-router-dom | Breadcrumb navigation |

## Data Flow
- **Tree**: `fetch('/api/v1/wiki')` (or `/api/v1/web` on the web site) on MOUNT AND ON EVERY NAVIGATION (`currentPath` dependency) -> `{ tree: [...] }` -> sidebar state. Re-read per navigation because the corpus changes under a mounted view: a page added, moved or removed otherwise left the sidebar holding paths that 404 on click. The swap is in the background, and the sidebar's collapse state is local, so opened folders survive it.
- **Page**: `fetch('/api/v1/wiki/{path}')` (or `/api/v1/web/{path}`) -> WikiPage { path, title, content, frontmatter, children } OR HTML content (served as text/html for diagram files)
- Path resolution: the pathname minus the site's base (`/wiki/` by default, root page `Site Index`; `/web/` on the web site, root page `index`)
- Wiki pages include help pages (`wiki/help/*.md`) and the UI Atlas (`wiki/atlas/ui/*`); the help-context API (`/api/v1/wiki/help?context=`) is separate (used by HelpModal)
- The web site's pages live in the root's `web/` directory (gitignored); the backend serves them with the wiki's own reader (`backend/app/api/v1/wiki/site.py`)

## State Management
- Local state: tree, page, htmlContent, loading, error

## API Endpoints Called
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/v1/wiki` | Full wiki tree |
| GET | `/api/v1/wiki/{path}` | Page content (markdown or HTML) |
| GET | `/api/v1/web` | Project site tree (empty when `web/` is absent) |
| GET | `/api/v1/web/{path}` | Project page content (markdown or HTML) |

## Related Pages
- HelpModal (components/help) — right-drawer help using `GET /api/v1/wiki/help?context=`
- UI Atlas — developer docs rendered here