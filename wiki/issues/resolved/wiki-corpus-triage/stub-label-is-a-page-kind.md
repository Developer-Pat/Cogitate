---
title: Sixty-one stubs, forty-nine of them working index pages — a confidence level doing a page kind's job
type: issue
category: issues
order: 3
confidence: high
created: 2026-11-30
updated: 2026-11-30
tags: [type/issue, domain/wiki-corpus]
---

# Sixty-one stubs, forty-nine of them working index pages — a confidence level doing a page kind's job

**Status**: **LANDED — `c15d2c0` `715f51b` (2026-11-30).** `confidence: stub` is retired as a page kind:
an index takes `high` + `verified:` from its inventory check, a leaf takes one read and then a verdict
with the reason. The rule is in `wiki/SCHEMA.md`; **39** complete indexes took `high` + `verified:`;
the **12 leaves were read** and are verified; the **10 incomplete indexes** dropped to `medium` (their
child lists are B5's). Frontmatter stubs: **61 → 0**. *(The user's words: "D2 Option A, label by
kind.")*
**Found**: 2026-11-30, by the corpus census re-run at the start of B3 batch 1. Every count below was
**measured** today against the tree, not carried over from the 2026-11-28 measurement.
**Where**: `wiki/atlas/ui/**` (the index pages), `wiki/dev-notes/**` (the leaf pages),
`scripts/analysis/wiki_corpus_census.py` (the instrument), `scripts/core/check_atlas_validation.py`
(the gate), `local/roadmaps/wiki-corpus-triage.md` (D2 and the bins table).

---

## What this page is

The stub label: the pages that declare `confidence: stub`, what they actually are, and what should
replace the label. It is not about the **content** of those pages — none of them is a placeholder
whose target vanished. It is about a field that reads as a backlog and is not one.

## The short version

**61 pages declare `confidence: stub`.** **49 of them are `type: atlas-index`** — directory indexes
whose child list is exactly what the census already checks mechanically — and **12 are short dev-note
prose leaves** (median 63 words, all under `dev-notes/`). **None is a placeholder with a dead
target**: 0 of the 61 has a `path:` that fails to resolve, and 10 of the 49 indexes are the only ones
with a real defect (an incomplete sibling list, which B5 fixes). So the bucket the roadmap has been
tracking as *"68 stubs — a disposition, not a fix"* is mostly **a page kind wearing a completeness
label**, and the fix is a labelling rule plus one sitting of reading — not 68 rewrites.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | census `confidence_pages.stub` (**measured**) | **61** pages: `atlas-index` **49**, `atlas-devnote` **12** (every leaf is under `dev-notes/`) | the roadmap's stub bin; every reader who sorts by confidence |
| 2 | census `dangling_paths` (**measured**) | **0** — no stub's target is missing. 33 of the 61 carry a `path:` at all | nobody: the premise "retire what is dead" has nothing to retire |
| 3 | census `stub_inbound` / `stub_unlinked` (**measured**) | 34 have an inbound link; **27** have none that resolves (sidebar only) | the sidebar, and the index that lists them |
| 4 | census `short_index_pages` (**measured**) | **11** indexes list an incomplete sibling set — **10 of them are stub-labelled** | a reader who trusts the index to be complete |
| 5 | `scripts/core/check_atlas_validation.py` (**source**) | no rule reads `confidence`; the gate enforces `verified:` per area and `path:` kind/subject | the gate — so the label is currently unmeasured by anything |
| 6 | `local/roadmaps/wiki-corpus-triage.md` (**source**) | the bins table reads *"Stubs 68 — not docs, coverage placeholders; 28 unlinked"* | the plan that budgets B6 as a batch |

The count moved from **68** (2026-11-28) to **61** today without anyone editing a stub deliberately:
B1/B2's walks promoted pages as a side effect. A bucket whose size drifts with unrelated work is not
a work item.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  ALL["61 pages declare<br/>confidence: stub"]
  IDX["49 are type: atlas-index<br/>child list is machine-checked"]
  OK["39 indexes: inventory complete<br/>nothing to fix"]
  SHORT["10 indexes: incomplete list<br/>a real defect — B5's job"]
  LEAF["12 dev-note leaves<br/>median 63 words, nothing dead"]
  DEAD["0 dead targets<br/>the retire option has no work"]

  ALL --> IDX --> OK
  IDX --> SHORT
  ALL --> LEAF
  ALL --> DEAD
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class ALL choice
  class OK,DEAD good
  class SHORT bad
```

**Fig. 1 — what the 61 actually hold.** Red: the only real defect inside the bucket (ten incomplete
indexes, B5's work) · green: what needs nothing · amber: the label itself, which is the decision.
The bucket is not a backlog; it is one page kind and one small reading job.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — label by kind (RULED)"]
    direction LR
    A1["index pages: confidence follows the inventory check<br/>high + verified once the census reports it complete"] --> A2["12 leaves: read once, then verify + promote<br/>or demote with the reason"]
  end
  A ~~~ C
  subgraph C["OPTION B — delete all 61"]
    direction LR
    C1["a smaller corpus"] --> C2["deletes 49 working indexes<br/>and the only prose for 12 topics"]
  end
  A ~~~ E
  subgraph E["OPTION C — refresh each into a real page"]
    direction LR
    E1["49 indexes + 12 notes rewritten"] --> E2["6-8 h for pages<br/>27 of which nobody links"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
  style E fill:#16233a,stroke:#5b9bd5,color:#dbeafe
```

**Fig. 2 — the three dispositions; A ruled 2026-11-30.** Red is not used here: none of the options is
a defect. A is green (ruled); B and C stay grey/blue as the rejected pair.

| | A — label by kind | B — delete | C — rewrite all |
|---|---|---|---|
| pages touched | 49 relabelled by a check · 12 read | 61 deleted | 61 rewritten |
| where it breaks down | a leaf that *is* unfinished still needs a human read — the 12 are cheap but not mechanical | removes the working indexes the sidebar and B5 depend on | spends the arc's hours on pages with no reader |
| agrees with earlier rulings | yes — D1 already made `verified:` the signal; this stops a second one competing | no — D3 kept index pages as the readers' map | yes, but out of proportion |
| cost | one rule + one sitting | one command, irreversible | 6–8 h |

**Recommendation: A, staged.** The index half is nearly free: **39** of the 49 already have a
complete inventory, so they can leave the bucket by rule once the check says so; the other **10** are
B5's list and get relabelled in the same pass that fixes their child lists. The leaf half is one
sitting — twelve pages, median 63 words, all in `dev-notes/`, each ending with either a `verified:`
date or a stated reason it stays unverified. The tempting minimum (relabel the indexes, leave the
leaves) is wrong because the leaves are the only pages here with actual prose a reader may trust.

**RULED — A (2026-11-30).** Stages, in order: **(1)** the 39 indexes whose inventory the census reports
complete take `high` + `verified:` from that check; **(2)** the 10 incomplete ones are relabelled in the
B5 pass that fixes their child lists; **(3)** the 12 leaves are read in one sitting and each ends with a
`verified:` date or a stated reason. **B** lost because it deletes 49 working indexes and the only prose
for 12 topics; **C** lost because it spends 6–8 h on pages 27 of which nobody links. The rule itself
goes in `wiki/SCHEMA.md` beside `verified:`, so a future `stub` means one thing.

## What is already settled (do not re-litigate)

- **D1 — `verified:` is the honesty signal** (`wiki/SCHEMA.md`, `check_verified` in
  `scripts/core/check_atlas_validation.py`). A page claiming `high` must carry a check date; the gate
  warns per area until the area is enforced. `confidence: stub` cannot also mean "unfinished".
- **D3 — `path:` is code-only**, enforced by kind and subject (`4eccef4`). None of these 61 has a dead
  target, so the "retire what is dead" half of the original option 1 has nothing to act on.
- **The census is the instrument**, not a reading: `scripts/analysis/wiki_corpus_census.py` produced
  every count on this page in one run.
- **Deliberately out of scope:** the pages' content. A stub index that lists the wrong siblings is
  B5's defect, and this page does not re-argue its fixes.

## Where the work would live if this is taken up

`local/roadmaps/wiki-corpus-triage.md` — B6 (stubs), and the index half rides B5. **Landed:**

- **`c15d2c0`** — the rule is in `wiki/SCHEMA.md` (Confidence Policy: `stub` is a leaf state, never an
  index; an index's confidence comes from its child list, which the census checks). **39** indexes took
  `confidence: high` + `verified: 2026-11-30` from that check — no prose rewrite.
- **Measured after:** stubs **61 → 22** (12 `dev-notes` leaves + the 10 indexes whose lists B5 must
  regenerate); `verified:` pages 69 → 108.
- **`715f51b`** — the 12 leaves read against the code and verified. Real corrections, not just dates:
  `navigation-routing` listed `/configuration` and `/system-info` (both gone) and called the sidebar
  generated (it is hand-authored JSX); `macro-development` named `/macros/sets` and `/macros/templates`
  (their real home is `/macros/export-import`) and a `meta_topics.slot_start` column (it lives inside
  the `topic_mappings` JSON); `error-handling` claimed a silent title-generation fallback (the service
  is loud by design); `dynamic-routing` named `router_node`/`classifier_node` modules that do not
  exist; `cognitive-hub` claimed a provider-health poll the code never does — the provider's own
  docstring said it too, now fixed; `policies` called `api_key_encrypted` "retired from new writes"
  (the column is gone) and had Ollama bootstrapping a fresh install (the packaged picks do). Four pages
  ended in garbled text; `scripts-guide` duplicated the generated catalog and now carries only the why.
- **The 10 incomplete indexes** are `medium`, not stub — partially verified is the honest label — and
  B5 regenerates their child lists. Frontmatter stubs after the pair: **0**; `verified:` pages 108 → 120.
