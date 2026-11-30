---
title: The wiki corpus
type: atlas-devnote
path: scripts/core/check_atlas_validation.py + scripts/analysis/wiki_corpus_census.py
category: dev-notes
confidence: high
verified: 2026-11-29
updated: 2026-11-29
tags: [type/dev-notes, domain/dev-notes, domain/wiki]
---

# The wiki corpus

`wiki/` is the project's statement about itself: 652 tracked markdown pages that a reader browses,
the help drawer answers from, and the agents search. This page is the corpus's own contract — what a
page declares, what each field is read by, the two instruments that measure it, and the batch flow
used to correct it.

It is a dev note about the *machinery*. What the machinery is for is
[[dev-notes/system-expertise/System Expertise Index|System Expertise]].

## One corpus, five readers

```mermaid
flowchart LR
    W[("wiki/<br/>652 pages")]
    W --> V["viewer"]
    W --> H["help drawer"]
    W --> S["search tools"]
    W --> R["RAG ingest"]
    W --> G["graph leg"]
```

| reader | surface | what it takes from the page |
|---|---|---|
| the viewer | `/wiki/*` (`WikiViewer`) | title, body, the `confidence` badge, `tags`, `updated` |
| the help drawer | `GET /api/v1/wiki/help?context=` | pages whose `category` matches, sorted by `order`, with `subtopic` and `summary` |
| search | `GET /api/v1/wiki/search` | ranked over title + body (a title hit weighs 3×) |
| RAG | the ingest (`INGESTION_DIRS`) | chunks each file and embeds it into the vector index |
| the graph | `WikiGraphProvider` | a node per page; its wikilinks are the edges |

On the Python side every reader parses the same `---` frontmatter block with its own line-splitter —
there is no YAML library and no schema object anywhere in that chain. A field nothing reads is a field
nothing checks.

## The page contract

| field | what it says | read by |
|---|---|---|
| `title` | the page's name, as a reader sees it | viewer, help drawer, search, graph |
| `type` | the page's kind — see the vocabulary below | the gate, the atlas conventions, index detection (`type` ending `-index`) |
| `category` | the help context, or the dev-note grouping | the help drawer (`?context=`), the atlas indexes |
| `order` | position within its category | the help drawer, index pages |
| `subtopic`, `summary` | the help drawer's grouping line and its one-line preview | help pages only |
| `path` | **the code this page describes** | the census's staleness rule, the gate's sync check |
| `confidence` | the author's opinion of the page's completeness | the viewer badge, the census |
| `verified` | the date someone last checked it against the code or the running surface | the gate (see below) |
| `updated` | the date the page's content last changed | humans and the census |
| `created` | when the page was made | nothing |
| `tags` | free-form facets (`type/…`, `domain/…`) | the viewer badge, nothing else |

## `path:` — the one field with a rule

`path:` names the code unit the page describes: a file, a directory when the page covers a package, or
several joined by `+`. It exists for exactly one question:

```mermaid
flowchart TD
    A["a page"] --> B{"path:"}
    B -->|"absent"| G["unmeasured"]
    B -->|"names code"| C["resolve it"]
    B -->|"missing, or names wiki/"| X["the gate fails"]
    C --> D["git log since updated:"]
    D --> E["current — or SUSPECT"]
```

Three rules follow, and they are the whole of it:

1. **Code only.** A `path:` that resolves inside `wiki/` is a wikilink in the wrong field. A page
   pointing at itself always "exists", so an existence check alone never catches it.
2. **Required only where the subject is code.** `PATH_REQUIRED_TYPES` in the gate lists the doc types
   whose subject is a code unit (`atlas-api`, `atlas-component`, `atlas-service`, `atlas-hook`,
   `atlas-page`, `atlas-store`, `atlas-architecture`, `atlas-messaging`, `atlas-entity`). Index pages
   index wiki pages and carry none; prose pages describe no single unit and carry none.
3. **A removal record keeps its marker.** `path: foo.tsx (DELETED <date>)` is exempt from both checks
   on purpose — it names a file that is gone, which is the point of the record.

## `confidence` and `verified` are two different claims

- **`confidence` is opinion.** `high` means "this was checked and is complete", `medium` means
  "written, plausible, unchecked", `stub` means "coverage, not a page". Nothing enforces it, which is
  why the wording matters.
- **`verified` is a date, and it is the honest signal.** A page claiming `high` without `verified:` is
  reported as a warning, and as a failure once its area is in `VERIFIED_ENFORCED_AREAS` — enforcement
  is added area by area, when a batch has visited every page in it, so an absence is always the
  truthful "never checked" rather than a gate nobody can pass.
- **`updated` moves when the prose moves** — never to make a census number look better. A page whose
  pointer was corrected and whose text did not change keeps its `updated` and gains only `verified`.

## The two instruments

```mermaid
flowchart LR
    W[("wiki/")] --> G["gate"]
    W --> C["census"]
    G -->|"must be zero"| SW["the sweep"]
    C -->|"worst first"| P["what to fix next"]
```

- **The gate** answers *is the corpus internally sound?* — exit 1 on any failure, wired into the
  sweep (not the pre-commit hook). Two scripts. `check_atlas_validation.py`: frontmatter completeness
  for `atlas/`; a stale-name scan for removed features (removal records exempt); wikilink resolution;
  the `path:` sync + kind check; mermaid fence balance; the `verified:` rule above.
  `check_api_atlas.py`: the mount-aware claim differ — every `| method | path |` row under
  `atlas/api/` is resolved through the router mount the page names and matched against the routes the
  app itself serves. A row no mount serves **fails**; pages that omit live endpoints are listed, never
  failed (an atlas may be incomplete without being wrong).
- **The census** answers *which page is lying, and how badly?* — read-only, three defect classes with
  named lists: confidence distribution, broken and unreachable wikilinks, and `path:` staleness by
  file mtime and by git date. It is what orders a batch.

Both resolve wikilinks the way the app does — exact path → directory index → directory index by
frontmatter type → recursive stem → `.html` — and the frontend's `utils/wikiLinks.ts` is the third
implementation of that same chain. Three copies is a standing invitation to drift: if a link rule
changes, it changes in all three.

## The type vocabulary is open, which is a wart

Measured across the corpus: `atlas-component` 176, `atlas-devnote` 72, `atlas-index` 66,
`atlas-service` 59, `atlas-api` 52, `atlas-page` 45, `atlas-hook` 33, `dev-note` 23, `issue` 19,
`atlas-store` 14, `atlas-entity` 11, `atlas-architecture` 8, `devnote` 8, `atlas-docs` 4,
`atlas-example` 3, `atlas-note` 2, `wiki-index` 1, `atlas-reference` 1, `atlas-messaging` 1,
`howto` 1 — plus 52 pages with frontmatter but no `type:` and one page with no frontmatter at all.

Three spellings of the same idea (`atlas-devnote`, `dev-note`, `devnote`) and two index vocabularies
(`atlas-index`, `wiki-index`) exist because the field is a label, not an enum. The tools only ever
switch on two things: `type` ending in `-index`, and membership in `PATH_REQUIRED_TYPES`. So:

- **reuse an existing type** rather than inventing a friendlier one;
- a new code-subject type means a new entry in `PATH_REQUIRED_TYPES`, or its pages go unmeasured;
- help pages are their own contract — `category` + `subtopic` + `order` + `summary`, no `type:`.

## The batch flow

A batch is how the corpus gets corrected: the census picks, the gate proves.

```mermaid
flowchart TD
    C["census"] --> W["walk the pages<br/>worst first"]
    W --> F["write frontmatter<br/>then commit"]
    F --> G{"gate"}
    G -->|"red"| W
    G -->|"green"| C
```

The rules that keep a batch from becoming decoration:

- **A count is a measurement.** Route counts, table counts, node counts and file counts drift without
  anyone editing a sentence — re-derive each one before quoting it, or drop it.
- **Worst first by churn**, not by feeling: `git log --oneline --since=<updated:> -- <the code the
  page names>`. A page whose code has not moved in three months can be confirmed in a minute.
- **A page is not "updated" because you looked at it.** Looked at is `verified:`; changed is
  `updated:`.
- **Do not rewrite the cold tail for its own sake** — the census ranks; the ranking is the plan.

## Pitfalls

- **A wikilink is not a path.** The two fields look interchangeable and are not; the corpus had 115
  pages where `path:` held the page's own name, and every instrument was blind to it because the file
  existed.
- **`stub` is a page kind, not a to-do.** The scaffolder writes it for indexes and short notes; a
  bucket of "stubs" is not automatically a backlog.
- **A red gate nobody reads is worse than no gate** — and a watch that reassures ("harmless, watched")
  is worse still. A detector is not a remedy: when a check finds something, someone must fix it, file
  it, or fail loudly.
- **Removal records are load-bearing.** They are the only pages allowed to name gone code, and the
  stale-name scan depends on that marker staying.
- **Mermaid fences must balance** — an unbalanced block is reported, and the page then renders the
  rest of itself as code.

## Where the machinery lives

| piece | home |
|---|---|
| the corpus | `wiki/` — `atlas/` (components, pages, api, services), `dev-notes/`, `help/`, `docs/`, `entities/`, `concepts/`, `issues/`, `references/` |
| the gate | `scripts/core/check_atlas_validation.py` (structure) and `scripts/core/check_api_atlas.py` (endpoint claims) — both sweep checks |
| the census | `scripts/analysis/wiki_corpus_census.py` (read-only; `--out` for its report) |
| the API | `backend/app/api/v1/wiki/router.py` — page, help, search |
| the link converter | `frontend/src/utils/wikiLinks.ts` (mirrored by the router and both scripts) |
| the ingest surface | `INGESTION_DIRS` in `backend/app/domain/rag/service.py` |
