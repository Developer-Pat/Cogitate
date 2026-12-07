---
title: Wiki & Help Integration
type: atlas-architecture
path: backend/app/api/v1/wiki/router.py + frontend/src/components/help/
confidence: high
updated: 2026-12-07
verified: 2026-12-07
tags: [type/architecture, domain/atlas-ui]
---

# Wiki & Help Integration

**Path**: `backend/app/api/v1/wiki/router.py` + `frontend/src/components/help/`
**Type**: architecture

## Overview

The application embeds a full wiki viewer + contextual help system. The
backend serves the git-tracked `wiki/` directory (markdown + html) through a
small REST API; the frontend renders it with the wiki-style markdown viewer
(react-markdown + Mermaid) inside both the WikiViewer page and the
HelpModal drawer.

```mermaid
flowchart LR
    W[wiki/ dir - git tracked] --> R[backend wiki router]
    R -->|GET /api/v1/wiki| T[tree .md + .html]
    R -->|GET /api/v1/wiki/{path}| P[page content + siblings]
    R -->|GET /api/v1/wiki/help?context=| H[help pages for that category]
    R -->|GET /api/v1/wiki/search?q=| S[ranked matches - the agent's find path]
    T --> F[WikiViewer page]
    P --> F
    F --> V[wiki markdown renderer]
    H --> M[HelpModal drawer]
    M --> V
```

## API Surface

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/wiki` and `/api/v1/wiki/` | Wiki tree — directories plus `.md`/`.html` files, both suffixes, `_archive` and dotfiles skipped; a file's name is its frontmatter `title` |
| GET | `/api/v1/wiki/{path:path}` | One page: `content` with the frontmatter stripped, the parsed `frontmatter`, and its directory's other `.md` files as `children` |
| GET | `/api/v1/wiki/help?context=` | Every help page whose frontmatter `category` equals the context, sorted by `order` then title |
| GET | `/api/v1/wiki/search?q=&prefix=` | Ranked matches (title hits weigh 3×, body hits 1×); `prefix` scopes the scan to a namespace; the top 10 are returned |

### Path resolution semantics (backend)

1. **Exact `{path}.md`** under `wiki/`
2. **`{path}/index.md`**, then **`{path}/README.md`** (the old dir-index convention, retained for links)
3. **The directory's index by frontmatter** — the first `.md` whose `type` ends `-index` (the indices carry descriptive names: "Pages Index.md", "UI Atlas.md")
4. **Recursive stem match** — wikilinks may omit the directory prefix; the stem must match exactly, not partially
5. **`{path}.html`** — served raw as `HTMLResponse`
6. Security: `..` and absolute paths are refused, and the resolved file must stay inside `WIKI_ROOT`

## Help System Contract

`HelpModal` (635 lines) is a right-hand drawer with its own index, per-category grouping and
navigation history.

### Trigger
- Global event listener on `open-help-modal` — any component dispatches
  `window.dispatchEvent(new CustomEvent('open-help-modal', { detail: { context } }))`
  to open the drawer with a context.

### Fetch
- `GET /api/v1/wiki/help?context=<key>` returns `{context, pages[]}`: every help page whose
  frontmatter `category` equals the key, sorted by `order` then title. The drawer renders the first
  page and lists the rest of the category as related pages.
- A key with no matching page opens the drawer's index with that category expanded.
- The index is assembled client-side from `GET /api/v1/wiki` (the tree) plus one page fetch per
  help page; a page without a `category` groups under "other".

### Rendering
- react-markdown + Mermaid (same renderer as the wiki viewer)
- history stack + back navigation (Back button, Backspace and Alt+Left) that returns through the
  pages opened inside the drawer

### HelpButton
`components/help/HelpButton.tsx` — the trigger component. It carries the context key through its
`context` prop (alongside `label`, `size`, `tooltipPosition` and the icon/label toggles) and
dispatches `open-help-modal`. 26 non-test modules mount it: 24 pages and two components
(`agentPanel/AskExaButton`, `features/providers/ProviderConfigModal`).

## Context Keys

A context key IS a frontmatter `category` in `wiki/help/*.md` (39 pages) — one key addresses the
whole category, not a single file stem. The wiki sidebar nav is collapsible with auto-expand to the
active page (contextual atlas root pattern).

## Data Flow

```mermaid
sequenceDiagram
    participant B as HelpButton
    participant M as HelpModal
    participant API as wiki API
    participant W as wiki/help/*.md

    B->>M: dispatch open-help-modal (context)
    M->>API: GET /api/v1/wiki/help?context=key
    API->>W: resolve wiki/help/key.md
    W-->>API: markdown
    API-->>M: page content
    M->>M: render (react-markdown + Mermaid)
    M->>M: push history; enable back nav
```

## Wiki Viewer Page

`pages/WikiViewer.tsx` hosts the full wiki experience:
- sidebar tree (collapsible sections, default-collapsed, auto-expand to
  active page, manual-toggle preservation)
- content pane (markdown renderer + Mermaid)
- used for both the main wiki (`/wiki`) and the UI Atlas

## Related

- `backend/app/api/v1/wiki/router.py` — the API (index, page, help, search)
- `frontend/src/components/help/HelpModal.tsx` (635L) — drawer
- `frontend/src/components/help/HelpButton.tsx` — trigger
- `frontend/src/pages/WikiViewer.tsx` — full-page viewer
- `wiki/help/` — 39 help pages (markdown, git-tracked)
- `wiki/` — the wiki content root (git-tracked)
