---
title: The cold tail is 388 pages, and 36 of them have no reader — what a stopping rule would have to say
type: issue
category: issues
order: 5
confidence: high
created: 2026-11-30
updated: 2026-11-30
tags: [type/issue, domain/wiki-corpus]
---

# The cold tail is 388 pages, and 36 of them have no reader — what a stopping rule would have to say

**Status**: **RULED — A (2026-11-30).** The arc finishes by area sweeps with the stopping rule written
down: every page ends with `verified:` or a stated reason it does not; `atlas/api` rides B4's differ.
*(The user's words: "D5, again option A again.")*
**Found**: 2026-11-30, re-measuring the churn bins and the link graph at the end of B3 batch 1. Every
count below was **measured** today with `git log --since` per page and the corpus census.
**Where**: `wiki/**` (653 pages), `scripts/analysis/wiki_corpus_census.py` (the instrument),
`local/roadmaps/wiki-corpus-triage.md` (D5, B7, the bins), `local/reports/corpus-census/` (this run).

---

## What this page is

The **stopping rule** for the wiki-corpus arc: the tail of 388 pages whose code moved once or twice
since the page was last touched, how many of them anyone actually opens, and what the arc may declare
finished. It is not about any one page's correctness — that is what a walk decides.

## The short version

**456 pages carry a code pointer.** By commits since their `updated:` date: **5** at 11+, **36** at
3–10, **388** at 1–2, **27** at 0. So the "hot" work is 41 pages and everything else is the tail.
Of the 388, **36 have no inbound wikilink at all** — they are reachable only from the sidebar the app
generates — and **73 of the 456 pointers name a directory**, which is why a naive "code moved" count
reads 416/456 stale: a directory pointer picks up every commit beneath it. Today's batch is the
evidence that churn rank predicts which pages lie (the two hottest prose pages were wrong in five
concrete claims each), and that the rank alone does not tell you what to *do* with the other 388.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `git log --since=<updated>` per page (**measured**) | **456** pages with a code pointer: **5** at 11+ commits · **36** at 3–10 · **388** at 1–2 · **27** at 0 | the arc's plan (B3, B7) |
| 2 | the 388 by type (**measured**) | components **159** · services **56** · api **42** · pages **40** · hooks **33** · indexes **26** · stores **14** · remainder **18** | — |
| 3 | inbound-link graph (**measured**) | **36** of the 388 have no inbound wikilink; **22** of those are `atlas/ui`; corpus-wide **97 of 653** pages have none | the sidebar only |
| 4 | census `stale_paths_git` (**measured**) | **416 / 456** pointers' code moved after `updated:` — but **73** pointers name a directory, so the count is an upper bound, not a work list | whoever reads the number as a queue |
| 5 | census `unverified_high_pages` (**measured**) | **432** pages claim `confidence: high` with no `verified:` — the arc's actual remaining honesty gap | every reader who trusts `high` |
| 6 | B3 batch 1 (`8f97cfe`, `bcaa80b`, `e61b6dc`) (**measured**) | 8 hottest pages → 2 prose pages wrong in ≥5 claims each; 6 indexes stale in their inventories | the proof that churn rank works on the hot end |

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  ALL["456 pages with a code pointer"]
  HOT["41 hot<br/>5 at 11+ commits, 36 at 3-10"]
  COLD["388 cold<br/>1-2 commits since updated:"]
  ZERO["27 at 0<br/>already re-verified"]
  NOR["36 of the cold have<br/>no inbound wikilink"]
  DIR["73 pointers name a directory<br/>so 416/456 stale is an upper bound"]

  ALL --> HOT
  ALL --> COLD
  ALL --> ZERO
  COLD --> NOR
  COLD --> DIR
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class HOT,ZERO good
  class COLD choice
  class NOR,DIR bad
```

**Fig. 1 — the shape of the tail.** Green: the pages that are already either done or genuinely hot ·
amber: the 388 the rule has to price · red: the two facts that make "walk everything" the wrong
answer — 36 pages nobody links, and a staleness number inflated by directory pointers.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — area sweeps + stated skips (RULED)"]
    direction LR
    A1["walk by area, hot first<br/>components, services, pages, hooks"] --> A2["api rides B4's differ<br/>36 no-reader pages get a stated reason"]
  end
  A ~~~ C
  subgraph C["OPTION B — verify every page"]
    direction LR
    C1["388 walks"] --> C2["30-40 h,<br/>36 pages nobody links"]
  end
  A ~~~ E
  subgraph E["OPTION C — freeze the tail"]
    direction LR
    E1["declare atlas/ui leaves untrusted"] --> E2["the tree developers browse first<br/>is officially unread"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style C fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style E fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the three stopping rules; A ruled 2026-11-30.**

| | A — area sweeps + stated skips | B — verify every page | C — freeze |
|---|---|---|---|
| pages that leave "unknown" | every page reaches a **state**: `verified:` or a stated reason | 388 | 0 |
| where it breaks down | 36 pages stay honestly unverified — the rule has to allow that in writing | 30–40 h on pages with no reader; the arc never ends | `atlas/ui` becomes a tree nobody may cite |
| agrees with earlier rulings | yes — D1's `verified:` is exactly a per-page state | yes, but spends the signal's value on pages nobody reads | contradicts D1 (it makes `high` meaningless everywhere) |
| cost | ~4 areas × 1–2 sessions, then a mechanical api pass | 30–40 h | one edit, and the corpus loses its claim to be useful |

**Recommendation: A, with the stopping rule written down.** Stage it in the order the readers are:

1. **The areas with readers and real churn** — pages (40), components (159, by feature area),
   hooks (33), services (56). A page whose diff is cosmetic (rename, format, test-only) gets
   `verified:` **by diff read**, and says so in the commit.
2. **`atlas/api` (42) rides B4** — the differ makes endpoint truth mechanical, so those pages are
   checked by a tool, not a walk.
3. **The 36 no-reader pages get a stated state**, not a walk: `confidence: medium` plus one line
   saying why (no inbound link, generated sidebar only). That is the honest answer and it is cheap;
   what it must not be is silence.

**The rule:** an area is DONE when every page in it either carries `verified:` or carries a stated
reason it does not. The arc stops when the eight groups in the evidence table are DONE. A group's
count is re-measured at its start — never carried from this page.

**RULED — A (2026-11-30).** The rule above stands as the stopping condition. **B** lost because 30–40 h
on 36 pages nobody links never terminates the arc; **C** lost because it makes `high` meaningless in the
tree a developer browses first, which contradicts D1.

## What is already settled (do not re-litigate)

- **D1 — `verified:` is the honesty signal**, `confidence` is the author's claim; the gate enforces
  the former per area (`wiki/SCHEMA.md`). The rule above is that ruling applied to a stopping
  condition.
- **D3 — `path:` is code-only** and the corpus measures **0** wiki-pointing pointers; the staleness
  counts here are therefore about code, not about the wiki's own edit activity.
- **B3's method works and is not in question:** the hottest 8 pages were walked in one batch and every
  one of them needed a change. Churn rank is a good *ordering*; this page is about the *stopping*.
- **"A count is a measurement"** — the 337 in the roadmap, the 448 that came with the handoff and the
  416 stale-by-git here are three different measures. The one to carry is the command beside it.
- **Deliberately out of scope:** the `type:` vocabulary drift (`atlas-devnote` / `dev-note` /
  `devnote`) and the 19 pages with no `confidence:` at all — both visible in this run's census and
  both someone else's item.

## Where the work would live if this is taken up

`local/roadmaps/wiki-corpus-triage.md` — D5's ruling, then B7 (the cold tail). The per-page state
lives in the page's own frontmatter; the arc's ledger row carries the group counts and the last run
date, re-measured, never inherited.
