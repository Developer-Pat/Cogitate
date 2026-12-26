---
title: The API atlas names 439 endpoints and nothing checks one of them — four rows point at a router that does not exist
type: issue
category: issues
order: 4
confidence: high
created: 2026-11-30
updated: 2026-12-25
tags: [type/issue, domain/api-atlas]
---

# The API atlas names 439 endpoints and nothing checks one of them — four rows point at a router that does not exist

**Status**: **LANDED — `0859c4c`, `dcbafd6` (stages 1 and 3) + the completeness pass (stage 2)** *(ruled
2026-11-30: A, staged — the user's words: "D4, again option A again.")*. The differ is
`scripts/core/check_api_atlas.py` (a sweep check, with a test); the four dead rows are gone; the generator
is retired. The completeness pass is done: the differ now reports **0** omitted routes — 550 rows over 43
pages against 562 live routes (235 exact, 315 via mount, 0 suffix-only, 0 false).
**Found**: 2026-11-30, measuring the API atlas's tables against the routes the app actually mounts, on
opening D4. Every count below was **measured** today against the imported app and the tree.
**Where**: `wiki/atlas/api/**` (46 pages), `backend/app/api/v1/router.py` (the mounts),
`scripts/core/gen_api_atlas.py` (the generator), `scripts/core/check_atlas_validation.py` (the gate),
the wiki-corpus triage roadmap (untracked; D4 and B4).

---

## What this page is

The **endpoint truth** of the API atlas: the 439 `| method | path |` rows across its 42 table pages,
how many of them name a route the app serves, and what would make that checkable. It is not about the
atlas's prose (Purpose, grouping), which no differ can judge.

## The short version

The API atlas carries **439 endpoint rows**. Compared against the **518** `/api/v1` routes the app
mounts: **179 are exact**, **256 match only by path suffix** (the mount is unverified — the rows are
written router-relative), and **4 match nothing at all**. Those four are the whole `/api/v1/messages`
family in `routers/messages.md`, a router that does not exist — the live surface is `/messaging`.
Nothing catches any of it: the gate validates each page's `path:` **file**, never a claim. And the
generator that looks like it owns these pages writes `wiki/api-atlas/routers/`, a directory that does
not exist, so it cannot have produced them and nothing refreshes them.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `wiki/atlas/api/**` (**measured**) | **46** pages, `type: atlas-api`; **42** carry endpoint tables; **439** rows (438 distinct) | agents and developers writing against the API |
| 2 | the same rows, by shape (**measured**) | **182** written absolute (`/api/v1/…`), **257** written router-relative (`/agents/{agent_id}`) | whoever reads them — the shape decides which mount the reader has to know |
| 3 | the imported app (**measured**) | **518** routes under `/api/v1` over **64** router includes | the running backend |
| 4 | comparison (**measured**) | **179** exact · **256** suffix-only (mount unverified) · **4** no route at all | — |
| 5 | `wiki/atlas/api/routers/messages.md` (**measured**) | `GET`/`DELETE /api/v1/messages`, `POST /api/v1/messages/read`, `POST /api/v1/messages/clear` — no such router; `backend/app/api/v1/` has no `messages/` package, `git log --all --name-only` has no file at `api/v1/messages/*`, and `/messaging` serves one SSE route. **The page was deleted (`dcbafd6`)**; after it, the atlas is 435 rows over 41 pages | a reader following the atlas to a 404 |
| 6 | `scripts/core/gen_api_atlas.py:28,71` (**source**) | writes `wiki/api-atlas/routers/<domain>.md`; **`wiki/api-atlas/` does not exist** (**measured**) | nothing ran it; nothing owns the live pages |
| 7 | `scripts/core/check_atlas_validation.py` (**source**) | validates `path:` existence/kind/subject, links, fences, `verified:` — **no claim check** | the gate passes a row naming a route that never existed |
| 8 | churn census (**measured**) | **41 of the 46** pages sit in the cold tail (1–2 commits since `updated:`) while the routers under them move weekly | every feature commit |

The roadmap quotes **747 claims**; that figure counts prose mentions and table rows together. This
page's measurement is of the **table rows only** (439) because a claim check needs a shape it can
parse. Which mentions count as claims is itself part of what the differ decides.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  ROWS["439 table rows<br/>42 pages"]
  EX["179 exact<br/>path and method match"]
  SUF["256 suffix-only<br/>the mount is unverified"]
  MIS["4 no route at all<br/>the /api/v1/messages family"]
  GEN["gen_api_atlas.py writes<br/>wiki/api-atlas/ — absent"]
  GATE["the gate checks path: files<br/>never a claim"]

  ROWS --> EX
  ROWS --> SUF
  ROWS --> MIS
  GEN -.->|"cannot have produced them"| ROWS
  GATE -.->|"passes every row"| ROWS
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class EX good
  class SUF choice
  class MIS bad
  class GEN,GATE bad
```

**Fig. 1 — where the 439 rows stand.** Red: the four dead claims, and the two instruments that
cannot see them (the generator writes elsewhere; the gate validates files) · amber: 256 rows whose
mount nobody has checked · green: the 179 that are exactly right.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — build the differ first (RULED)"]
    direction LR
    A1["mount-aware check from app.openapi()<br/>absolute, /api/v1-relative, router-relative"] --> A2["fix what it names, then repair<br/>or retire the generator"]
  end
  A ~~~ C
  subgraph C["OPTION B — generate the tables"]
    direction LR
    C1["never stale again"] --> C2["loses the sentence<br/>saying what a router is for"]
  end
  A ~~~ E
  subgraph E["OPTION C — leave it"]
    direction LR
    E1["no work"] --> E2["agents keep citing<br/>/api/v1/messages"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style C fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style E fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the three dispositions; A ruled 2026-11-30.**

| | A — differ, then fix | B — generate | C — leave |
|---|---|---|---|
| claims made checkable | all 439 (and the prose mentions the differ chooses to count) | all of them | none |
| where it breaks down | the prose stays hand-written — but prose is not what a differ judges | a generated table cannot say *why* a route exists | the four dead rows stay, and the class recurs |
| agrees with earlier rulings | yes — D3 made every API page name its router module, so the mount is derivable | partly — it agrees with "a count is a measurement" but not with the atlas's purpose | no |
| cost | ~2 h for the differ, then one fix pass | ~2 h, one-way | zero, and the debt compounds |

**Recommendation: A, staged.** Build the differ first, because it is the only part that changes the
*class* and it needs neither a server nor a database (`app.openapi()` is importable, which is how
every measurement on this page was taken). Then fix what it reports — the four dead rows and any
mount the differ resolves. The generator goes last and only once the differ exists to check whatever
it writes: repairing a generator to the dead path is how it produced nothing for a year.

**RULED — A (2026-11-30).** Stages: **(1)** the differ — `app.openapi()` vs the tables, mount-aware,
`{param}` as a wildcard, run beside `check_atlas_validation.py`; **(2)** fix what it names, starting with
the four `messages` rows and any mount it resolves; **(3)** the generator is repaired to write
`wiki/atlas/api/` or deleted — it cannot have produced the live pages. **B** lost because a generated
table cannot say why a route exists; **C** lost because the class recurs and the dead rows stay.

## What is already settled (do not re-litigate)

- **B4 exists and names this differ** — the triage roadmap (untracked) → B4: *"Build the
  differ first (`/openapi.json` vs the tables, mount-aware): accept a claim written absolute, relative
  to `/api/v1`, or relative to the router's own mount; treat `{param}` as a wildcard."* This page
  prices that item; it does not re-open whether it should exist.
- **D3 — the API pages carry a code `path:`** (41 of them name their router module under
  `backend/app/api/v1/`). That is what makes the mount derivable without a lookup table.
- **The generator's dead output path is a filed finding**, not a new one: `gen_api_atlas.py` writes
  `wiki/api-atlas/`, which does not exist. Repair-or-retire is the piece this ruling decides.
- **Deliberately out of scope:** the prose on those pages. Whether a "Purpose" sentence is accurate is
  a B3/B7 walk, per page, and no differ can gate it.

## Where the work would live if this is taken up

The triage roadmap (untracked) — B4, and the first half is **landed**:

- **Landed (`0859c4c`):** `scripts/core/check_api_atlas.py` — reads `app.routes`, derives the mount from
  the router module a page names *including the sub-routers it composes*, classifies every row
  (exact / via mount / suffix-only / FALSE), wired into both sweep lists and covered by
  `backend/tests/test_api_atlas_claims.py`. The residue after the fix: **435 rows over 41 pages — 179
  exact, 256 via mount, 0 suffix-only, 0 false.**
- **Landed (`dcbafd6`):** `routers/messages.md` deleted — the page described a router that never existed.
- **Landed (`0859c4c`):** `scripts/core/gen_api_atlas.py` retired. It wrote `wiki/api-atlas/routers/`
  (absent) with `path: wiki/api-atlas/...` frontmatter — a form D3 forbids — so it cannot have produced
  the live pages; the script catalog is regenerated and the scripts guide names the differ instead.
- **B4 carries the rest:** the differ reports **20 pages omitting 305 live routes** (providers 54,
  agents 46, workflows 36, tools 32, macros 29, cognitive 23, logs 19, agent-chat 19, …). That list is
  the batch's work list, and the check keeps it honest as the routers move.
- **Landed — the completeness pass (B4):** the omission list went from **20 pages / 305 routes** to
  **0** — 550 rows over 43 pages against 562 live routes (235 exact, 315 via mount, 0 suffix-only, 0
  false); the last row added was the settings page's `GET /api/v1/settings/limits`.
