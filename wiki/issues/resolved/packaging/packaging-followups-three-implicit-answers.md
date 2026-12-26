---
title: The packaging follow-ups — three answers the install leaves implicit (the chat service, the character tag, the desk's source key)
type: issue
category: issues
order: 11
confidence: high
created: 2026-12-25
updated: 2026-12-26
tags: [type/issue, domain/packaging, domain/agents]
---

# The packaging follow-ups — three answers the install leaves implicit

**Status**: **LANDED — all three seams ruled and built.** Seam 1 (the install's chat service) — ruled
2026-12-25, `fe1274d` … `ffbafbb`: a package declares the **model need**
it has (`requires.model`, package format 1.2 — tool calling · minimum context · a thinking ceiling ·
stream · modality), the install matches it to the offers this installation can dial (`setup_picks` in
order — the first dialable offer not failed by a fact), and `--provider/--model` override the match
against the provider's registered lists; a miss is refused before any claim, and the matched model is
proved by the POST (the agent self-test, `self-test <key>`). The contract is
`wiki/dev-notes/design/packaging.md` → *The model a package needs — the match, the override, the POST*.
Seam 2 (the character tag) — ruled 2026-12-26, `3450ebf`: **the tag is the version** — annotated
`v1.0.0` on both character repos, pushed, and the lockfile records the ref an unchanged-content
upgrade resolves. Seam 3 (the desk's source key) — ruled 2026-12-26, `c4fa1a2`: the desk resolves a
local git worktree to its origin URL, folded like the host folds a URL.
**Found**: 2026-12-25, at the arc's close, removing a scratch agent. Every line number and count below
was measured today against the live stack (app `:8000`, desk `:8787`) and the tree.
**Where**: `backend/app/domain/agents/package_install.py`,
`backend/app/domain/agents/shipped.py`, `backend/app/domain/agents/schemas.py`,
`scripts/core/install_agent.py`, the character repos `cogitate-newshound-bob` /
`cogitate-newshound-lois` (separate repos), `cogitate-news/app/db.py` (the desk — a separate repo),
`wiki/dev-notes/design/packaging.md`.

## The short version

The installer fetches a character package, writes the agent row, a lockfile and a staff card at the
desk (`install(source) → outcome`). Three answers that say what the install IS are left implicit:
**the chat service** comes from the global `chat` capability — measured today all five LLM capabilities
point at provider 6 `llama` / `Bonsai-27B-Q1_0`, so a fresh Bob or Lois lands there and both P6
reinstalls were restored by hand; **the version** has nowhere to live — neither character repo carries
a git tag (0 tags each; `git describe --tags --exact-match` fails), the manifest has no `version` key,
and both lockfiles record `ref: null`; **the source name** the desk keys its card on is folded by a
narrower rule than the host's — the desk lowercases and strips `.git` only
(`cogitate-news/app/db.py:137`), while the host resolves a local git clone to its origin URL
(`package_install.py:209`, `open_source` at `:294`), so a path and a URL name two different cards.

**Fig. 1** draws the three seams inside the install path.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `backend/app/domain/agents/package_install.py:817` | a NEW row's chat service resolves from the `chat` capability (`resolve_chat_service`, `shipped.py:242`) | every install that mints a new row |
| 2 | `capability_services` rows 33–37 (measured) | all five LLM capabilities — `title`, `chat`, `workflow-llm`, `memory`, `summary` — point at provider 6 `llama` / `Bonsai-27B-Q1_0` | every agent with no service of its own |
| 3 | `scripts/core/install_agent.py:85–93` | install flags: `source`, `--ref`, `--app`, `--adopt-archive` — **no provider or model** | the operator |
| 4 | `provider_model_cache` / `curated_models` (measured live) | per provider — cache: 2:457, 3:2, 4:15, 5:18, 6:1, **1 ollama: 0**; curated: 2:14, 5:6, 6:1 | the model browsers and curated list |
| 5 | the llama model rows (measured) | ONE model, FOUR spellings: cache `model_id` `$HOME/llama-models/Bonsai-27B-Q1_0.gguf` · curated `Bonsai-27B-Q1_0.gguf` · row `config.default_model` `Bonsai-27B-Q1_0` · agent row `Bonsai-27B-Q1_0` | any comparison of a model name |
| 6 | provider row 3 `deepseek` (measured) | its own `config.default_model` (`deepseek-v4-flash`) is **not** in its cache (`deepseek-flash`, `deepseek-v4-pro`) | "provider alone takes its default" |
| 7 | `schemas.py:315`, `domain/providers/services.py:403` | `AgentCreate` validates parameters and budget only; the one `validate_model` has **0 callers** | nothing validates a provider or model today |
| 8 | the character repos (measured) | `cogitate-newshound-bob` HEAD `be16f3b`, `-lois` `47370ac`; `git tag -l` empty on both; `package.json` has no `version` key | every install |
| 9 | `agents/{bob,lois}/package.lock.json` (measured) | `"ref": null`, `commit` set, `source` the canonical URL | the lockfile reader |
| 10 | `package_install.py:279` (`open_source`) | local dir: `ref` = `git describe --tags --exact-match HEAD` (`:292`); git URL: `git clone --depth 1 --branch <ref>` (`:265`) | install and upgrade |
| 11 | `package_install.py:279` | accepts a local directory or a git URL only — **no tarball source**; `tarfile` appears only in `career_bundle.py` (the design names a tarball, `wiki/dev-notes/design/packaging.md:171`) | the design's install contract |
| 12 | `cogitate-news/app/db.py:137` | the desk's `canonical_source`: lowercase, strip `/` and `.git` — nothing else; shared by the claim (`:518`) and the lookup (`:472`) | every staff claim |
| 13 | `package_install.py:209`, `:294`, `:491` | the host's canonical source: SCP/ssh → https, host+path lowercased; a local clone is replaced by its origin URL; `claim_staff_record` sends that string | the staff claim payload |
| 14 | the desk's `staff` table (measured) | 6 rows — 4 seeded `desk` (bob, lois, desk-check, reporter-probe) and cards **#19 bob / #20 lois** at the URL source; no local-path card today | the roster |

**How far the implicit answer travels (checked, because a default with a caller that overrides it
would be harmless):**

- **The chat service:** `package_install.py:817` is the install path's only caller (`shipped.py:501` is
  the shipped-agent seed); an adopted row's service is never rewritten (`package_install.py:848–869`).
- **The tag:** a local directory's tag is read off HEAD with no flag (`:292`); a git URL's ref is only
  what `--ref` says.
- **The source:** the host sends its canonical string; the desk is the only place that folds it again.

## The install, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4","actorBkg":"#26324a","actorBorder":"#7aa2f7","actorTextColor":"#ffffff","actorLineColor":"#93a1c0","signalColor":"#c8d3e8","signalTextColor":"#e8ecf4","noteBkgColor":"#3d3418","noteTextColor":"#ffe9b3","noteBorderColor":"#c9a227","sequenceNumberColor":"#e8ecf4","altBackground":"#232936","loopTextColor":"#e8ecf4"}}}%%
flowchart LR
  REPO["character repo<br/>cogitate-newshound-bob"] --> INST["install_agent.py install"]
  INST -- "1. what service?" --> CAP["chat capability (global)<br/>llama / Bonsai-27B-Q1_0"]
  CAP --> ROW["agent row<br/>service = the capability's"]
  INST -- "2. which version?" --> LOCK["package.lock.json<br/>ref: null · commit be16f3b"]
  INST -- "3. which source name?" --> DESK["desk POST /api/staff<br/>claim on (source, handle)"]
  DESK --> CARD["staff card<br/>fold: lowercase, strip .git only"]
  TAG["the repos carry no tag<br/>the manifest has no version"] -.-> LOCK
  PATH["a local clone path"] -. "not resolved to a URL" .-> CARD
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  class CAP,ROW,CARD,TAG,PATH bad
```

**Fig. 1 — the install path with the three answers it leaves implicit.** Red: the service the install
did not choose · the version nobody recorded · the desk's fold of a path into a different key.

## Seam 1 — the install's chat service

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — validated flags (recommended)"]
    direction LR
    A1["install --provider X --model Y"] --> A2{"provider row exists?<br/>model in cache ∪ curated?<br/>basename, no .gguf"}
    A2 -- "no" --> A3["rejected — nothing claimed<br/>no card at the desk"]
    A2 -- "yes" --> A4["row: provider / model as given"]
  end
  subgraph B["OPTION B — flags as given"]
    direction LR
    B1["install --provider X --model Y"] --> B2["provider must be a row"] --> B3["a model typo fails later, in a turn"]
  end
  subgraph C["OPTION C — live /models query"]
    direction LR
    C1["GET the provider's /models"] --> C2["listed → install<br/>not listed → reject<br/>unreachable → warn"]
  end
  subgraph D["OPTION D — status quo + lockfile"]
    direction LR
    D1["capability answers"] --> D2["row"] --> D3["lockfile service block"]
  end
  A ~~~ B ~~~ C ~~~ D
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style D fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the options for the install's service, grouped vertically with the recommendation marked.**

| | A — validated flags | B — flags as given | C — live query | D — status quo |
|---|---|---|---|---|
| what it needs | provider row + the model in its registered lists | the provider row only | the provider answering `/models` at install | the lockfile gains a `service` block |
| where it breaks down | a provider with no rows (ollama: 0) refuses until synced | the typo guard is absent | offline / daemon stopped; still needs the naming rule | fresh install still lands on the capability's model |
| agrees with earlier rulings | yes — the service is the host's, it travels in no package | yes | partially — it reads the live list, not the store | yes |
| cost | small-medium | tiny | medium | tiny |

**Recommendation: A, with both flags required together and a miss REFUSED.** A refusal uses the gate
that already exists for the chat-service resolve (`package_install.py:813–827`) — a refused install
leaves nothing claimed. The naming rule is what makes A safe: four spellings of one llama model
(evidence 5) would otherwise refuse the model the install itself picks.

**Ruled (2026-12-25) — A's validated flags, in front of a declared need, and a POST.** The host does not
guess the chat service and the operator does not have to name it: each package declares what it needs
from a model (`requires.model`: `tools` required; `context`, a `thinking` ceiling, `stream`, `modality`
optional), the install matches that need against the offers it can dial (`setup_picks` in `sort_order`
— the first dialable offer not failed by a fact; a missing fact stands), and the `--provider/--model`
flags validate the operator's explicit choice against the provider's registered models. A miss is
refused before any claim and announced as a warning; a choice is announced as a success (message
center, `kind: agent-install`). The matched model is proved by the **POST** — the agent self-test
(`domain/providers/model_self_test.py`, `self-test <key>`), whose verdict is cached per (provider row,
model, suite version) and recorded on the agent. B (a typo fails later in a turn), C (a live `/models`
query at install) and D (status quo + lockfile) were not taken. Seams 2 and 3 are untouched by this
ruling and remain open.

## Seam 2 — the character tag

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — tag v1.0.0 and push (recommended)"]
    direction LR
    A1["git tag -a v1.0.0 on both"] --> A2["git push --tags"] --> A3["upgrade bob --ref v1.0.0<br/>lockfile ref = v1.0.0"]
  end
  subgraph B["OPTION B — tag + manifest version"]
    direction LR
    B1["tag + package.json version"] --> B2["host compares the two"] --> B3["a format field to keep in step"]
  end
  subgraph C["OPTION C — tag + release tarball"]
    direction LR
    C1["tag"] --> C2["release tarball + .sha256"] --> C3["the tarball source type<br/>is built first"]
  end
  subgraph D["OPTION D — no tag"]
    direction LR
    D1["commit sha is the identity"] --> D2["lockfile ref: null<br/>design's version absent"]
  end
  A ~~~ B ~~~ C ~~~ D
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style D fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 3 — the options for the character version, grouped vertically with the recommendation marked.**

| | A — tag + push | B — tag + manifest version | C — tag + tarball | D — no tag |
|---|---|---|---|---|
| what it needs | two tags, two pushes, two upgrades | A + a format field and a comparison | A + a new tarball source type + a release process | nothing |
| where it breaks down | a tarball or directory copy carries no version | two versions to keep in step | the largest change of the four | no human-readable version |
| agrees with earlier rulings | yes — *the git tag is the version* (design) | yes, plus a new field | yes — the design's installable asset | no |
| cost | tiny | small | medium-large | none |

**Recommendation: A — annotated `v1.0.0` on both repos, pushed, then `upgrade <key> --ref v1.0.0` so
the lockfile records the ref.** C is the design's stated asset, but the tarball install path does not
exist in the built installer (evidence 11) — it is a separate piece, not a wrapping.

**Ruled (2026-12-26) — A: the tag is the version.** Annotated `v1.0.0` on both character repos
(`cogitate-newshound-bob` at `bd5809f`, `-lois` at `bf73f7d`), pushed to origin. B (tag + manifest
`version` — two versions to keep in step), C (tag + release tarball — a source type the installer does
not have) and D (no tag) were not taken. The two upgrades exposed the record step: the tag points at
the commit already installed, so the package digest was unchanged and `upgrade <key> --ref v1.0.0`
returned `present` without touching the lockfile (`ref: null` stayed). `_record_provenance`
(`package_install.py`) now writes `source` / `ref` / `commit` when they differ on the digest-equal
path — `present — recorded ref` —, no package file rewritten and no `upgraded_at` (`3450ebf`); both
installed agents' lockfiles carry `ref: v1.0.0`.

## Seam 3 — the desk's source key

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — the desk resolves a git origin (recommended)"]
    direction LR
    A1["claim: local clone path"] --> A2["canonical_source:<br/>git origin URL"] --> A3["the URL card is found"]
  end
  subgraph B["OPTION B — the host sends the key"]
    direction LR
    B1["claim: url + canonical_source"] --> B2["desk keys on the key when present"] --> B3["today's fold otherwise"]
  end
  subgraph C["OPTION C — document only"]
    direction LR
    C1["a path and a URL"] --> C2["two cards for one character"] --> C3["archive reattaches by id only"]
  end
  subgraph D["OPTION D — alias table"]
    direction LR
    D1["source_aliases"] --> D2["many spellings → one card"] --> D3["who populates the aliases?"]
  end
  A ~~~ B ~~~ C ~~~ D
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
  style D fill:#16233a,stroke:#5b9bd5,color:#dbeafe
```

**Fig. 4 — the options for the desk's source key, grouped vertically with the recommendation marked.**

| | A — desk resolves git | B — host sends the key | C — document only | D — alias table |
|---|---|---|---|---|
| what it needs | the desk can run `git` and see the path | one optional field on the claim + the host sending it | nothing | a table and an operator |
| where it breaks down | a desk that cannot see the path falls back to today's fold | an OLD host sends no such field — the P6 failure is not covered | a path and a URL split the card | the maintenance of the aliases |
| agrees with earlier rulings | yes — the desk owns its identity key | yes — the host owns the git knowledge, one owner | no — the seam stays | yes, as a record |
| cost | small (one function + tests; restart the desk) | small across two repos | none | medium |

**Recommendation: A — the desk's `canonical_source` resolves a local git worktree to its origin URL,
mirroring the host's folding.** The desk is the side that mints identity, and A covers any claimant —
including an older host that still sends a path.

**Ruled (2026-12-26) — A: the desk resolves the git origin.** `cogitate-news/app/db.py`
`canonical_source` reads `.git/config` (a worktree's `.git` file pointer is followed, parents walked)
and folds the origin the way the host folds a URL — scp/ssh/git become https, host and path lowercase,
no `.git`. A plain directory or a repo with no `origin` remote keeps the plain fold. B (the host sends
the key), C (document only) and D (alias table) were not taken. `c4fa1a2`; tests
`cogitate-news/tests/test_staff.py`. The running desk serves the previous code until it is restarted.

## What the recommendation still hands you

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TD
  R["the recommended set<br/>A · A · A"] --> Q1{"a model not in the provider's lists?"}
  Q1 -- "refuse" --> R1["a typo dies at install;<br/>an unsynced provider refuses too"]
  Q1 -- "warn and accept" --> W1["a typo reaches a turn later"]
  R --> Q2{"push v1.0.0 to origin?"}
  Q2 -- "push" --> P1["a URL install can name the version"]
  Q2 -- "local only" --> L1["the GitHub URL still has no tag"]
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  classDef neutral fill:#20242c,stroke:#6b7280,color:#d0d0d0
  class Q1,Q2 choice
  class R1,P1 good
  class W1,L1 neutral
```

**Fig. 5 — the two facets the recommendation leaves as a choice.** Amber: the decision · green: the
recommended outcome · grey: the alternative. Seam 3's facet (a `git` subprocess vs reading `.git/config`)
is mechanical.

**Recommendation: refuse on a miss, and push the tags** — both are the option that keeps the record the
one the host actually computed.

## What is already settled (do not re-litigate)

- **The provider does not travel in a package.** *Never in a package: an agent id, a
  service/provider/model, memory, state, filed news, tool definitions the system ships*
  (`wiki/dev-notes/design/packaging.md`). The service is the host's to choose.
- **Adoption is as-is.** An install that finds an existing row never rewrites its own configuration —
  only a missing field is filled from the package (`package_install.py:848–869`).
- **A package never carries a durable id.** The desk mints the staff card; the claim is idempotent on
  `(source, handle)`; a fork keeping the id still gets its own card.
- **The registration id (format 1.1)** is lineage, never authority — it recognises the character across
  a reinstall and the archive reattaches by it.
- **Deliberately out of scope:** validating provider/model on the generic agent-create API; a
  desk-side model catalogue; the News Desk gate remainder; the three provider/agent rulings raised by
  the removed scratch agent.

## Where the work would live if this is taken up

- **Seam 1 — LANDED:** `domain/agents/package_format.py` (`requires.model`, format 1.2),
  `domain/providers/agent_model_match.py` (`match_agent_model`, `service_override`),
  `package_install.py` (`_choose_service`, `install_notice`),
  `domain/providers/model_self_test.py` (the POST), `scripts/core/install_agent.py`
  (`--provider/--model`, `self-test <key>`); tests `test_shipped_agents.py`,
  `test_agent_model_match.py`, `test_package_install.py`, `test_model_self_test.py`,
  `test_notifications_test_endpoint.py`. The packages at 1.2: `chester` (in the host templates),
  `cogitate-newshound-bob`, `cogitate-newshound-lois`.
- **Seam 2 — LANDED:** the tags `v1.0.0` on `cogitate-newshound-bob` / `-lois` (annotated, pushed);
  `_record_provenance` in `backend/app/domain/agents/package_install.py` records the resolved
  source/ref/commit on an unchanged-content upgrade (`3450ebf`), test
  `test_upgrade_records_a_tag_cut_after_the_install`; the installed agents' lockfiles carry
  `ref: v1.0.0`.
- **Seam 3 — LANDED:** `cogitate-news/app/db.py` `canonical_source` (+ `git_origin_url`,
  `_remote_origin_url`, `_fold_url_source`) and `cogitate-news/tests/test_staff.py` (`c4fa1a2`); the
  desk's spec and README state the resolution. The desk must be restarted to serve it.
- **Checks:** `python3 scripts/testing/run_tests.py --file backend/tests/unit/test_package_install.py`;
  `uv run pytest` in the `cogitate-news` repo; `node scripts/dev/check_mermaid_fences.mjs <page>` for
  this page's figures.
