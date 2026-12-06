---
title: The Pipeline Config tab sends nothing — four selectors, and a memory row that shows the wrong profile
type: issue
category: issues
order: 6
confidence: high
created: 2026-12-04
updated: 2026-12-04
tags: [type/issue, domain/cognitive-pipeline]
---

# The Pipeline Config tab sends nothing — four selectors, and a memory row that shows the wrong profile

**Status**: **LANDED — `bd5a173`** *(the tab, its test, and the atlas/help sweep; page `606a5c2`, ruling
`d2febb9`)*. Stage 1 only: the reads and the copy. Stage 2 — `memory_profile_strategy` on the response —
was not taken. The page survives stage 1 as a reader; whether it keeps its route long-term is still the
open question in **Fig. 3**.
**Found**: 2026-12-04, picking up the atlas component finding that `PipelineConfigTab` drops the profile's
memory choice. Every line number and
every count below was re-measured today against the working tree and the live `cogitate.db`, not carried over.
**Where**: `frontend/src/components/features/cognitive/PipelineConfigTab.tsx`,
`frontend/src/pages/CognitivePipeline.tsx`, `backend/app/api/v1/chat/router.py`,
`backend/app/api/v1/agent_chat/router.py`, `backend/app/services/cognitive_pipeline/`.

---

## The short version

The Pipeline tab is a preview that ends in React state. Four strategy selects and a profile picker write a
`PipelineConfig` into `CognitivePipeline`'s `useState` (`CognitivePipeline.tsx:34`, `:79`) and **nothing sends
it**: no request, no save, no agent write. The memory row is the sharpest instance — selecting a profile
writes `memory_manager: 'default'` (`PipelineConfigTab.tsx:102`) rather than the profile's own memory
profile, which on this install is `noop` for both agents that have a profile. What actually configures memory
is the agent's cognitive profile row, read at run time by both chat paths
(`chat/router.py:3421`, `agent_chat/router.py:248`): agent → cognitive profile → memory profile →
`strategy` → registry. So the tab neither carries the choice nor shows it. **The recorded finding is real but
mispriced:** the profile's memory choice *does* reach the pipeline — from the profile, not the tab — so
nothing is lost today, and this is P1 (a control and its copy disagree with the app), not P0.

## The evidence

*Measured 2026-12-04, before stage 1 landed. The rows are the record of what was true and why the page
exists; `PipelineConfigTab.tsx` no longer contains the selects, the Reset button or the draft.*

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `PipelineConfigTab.tsx:99-104` | profile pick writes 3 fields from the profile, `memory_manager: 'default'` | the page's own state |
| 2 | `PipelineConfigTab.tsx:44-48` | the memory select's options — `default`, `noop`, `kv_store` | the page's own state |
| 3 | `PipelineConfigTab.tsx:126-133` | Reset to Defaults writes `default` for all four | the page's own state |
| 4 | `CognitivePipeline.tsx:34`, `:79` | the draft is `useState<PipelineConfig>`, `onConfigChange={setPipelineConfig}` | `PipelineConfigTab`'s prop, and nothing else |
| 5 | `chat/router.py:3419-3427` | `config.memory_manager = profile.memory_profile.strategy` | every main-chat turn with an agent that has a profile |
| 6 | `agent_chat/router.py:246-249` | the same line, in the pipeline resolver | every agent-chat turn |
| 7 | `memory_manager.py:676-678` | the registry: `default`, `noop`, `kv_store` | `pipeline.py:293`, `chat/router.py:1748` |
| 8 | `cognitive_profile_service.py:39-41` | the API returns the memory profile's **name**, never its `strategy` | every `/api/v1/cognitive-profiles` response |
| 9 | `CognitiveProfileSelector.tsx:23` | a badge map keyed on the three profile names; any other name renders `?` | the agent-profile editor |
| 10 | `MemoryProfilesTab.tsx:106-108`, `:162-164` | the strategy select offers `default` only, in create AND edit | the memory-profile editor |
| 11 | `memory_profiles.py:39`, `:53` | `strategy: str = Field(default="default", max_length=50)` — no membership check | any API client |
| 12 | `pipeline.py:293-301` | an unregistered strategy is a hard error — "Memory manager 'X' not registered" | the pipeline path |
| 13 | `chat/router.py:1748-1754` | an unregistered strategy is a warning and memory is disabled | the main-chat path |
| 14 | `models.py:260-266` | `PipelineConfig.from_dict` defaults every missing key | any `cognitive_config` override |
| 15 | `agent_chat/router.py:414-419` | `ChatSession` has no config column; the override is stashed in `session.title` as `\|cfg:{json}` | nothing reads it back |

**How far the values actually travel** — followed at each site, because a constant with a caller that
overrides it would be harmless:

- **The draft:** nowhere. `grep -rn "PipelineConfig" frontend/src` returns exactly two files — the component
  and its page — and neither contains a request. `cognitive_config` appears in **no** frontend file, so the
  request-side transport (`agent_chat/schemas.py:26`, `:40`) has no caller in the app.
- **The profile's memory:** it travels, and only from the DB row. Both resolvers `selectinload` the
  relationship (`chat/router.py:3405`, `agent_chat/router.py:240`) and assign `.strategy`. Measured
  in the live DB: memory profiles are `default`→`default`, `stateless`→**`noop`**, `kv_store`→`kv_store`;
  cognitive profile 8 (`chat-skill`) references memory profile 2; agents **Bob (19)** and **Lois (56)** both
  carry profile 8 — so both run with `noop` while the tab would show `default`.
- **The name:** `memory_profile_name` is the only memory fact the profile API exposes, and the frontend uses
  it twice as if it were a vocabulary — the badge map (`CognitiveProfileSelector.tsx:23`) and the
  Cognitive Profiles table's display cell. Its actual vocabulary is the memory profile's *name*, which is
  user-definable; the strategy is a different column on a different row.
- **A session override:** half-built. The schemas accept it, the resolver replaces the whole config with
  `from_dict` (so a memory-only override silently resets the other three and drops `persistence`,
  `compaction_threshold` and `summarization`), and the session that would hold it has no column — the JSON is
  appended to `session.title`.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4","actorBkg":"#26324a","actorBorder":"#7aa2f7","actorTextColor":"#ffffff","actorLineColor":"#93a1c0","signalColor":"#c8d3e8","signalTextColor":"#e8ecf4","noteBkgColor":"#3d3418","noteTextColor":"#ffe9b3","noteBorderColor":"#c9a227","sequenceNumberColor":"#e8ecf4","altBackground":"#232936","loopTextColor":"#e8ecf4"}}}%%
flowchart LR
  A["agent row<br/>Bob 19 · Lois 56"] --> B["cognitive profile 8<br/>chat-skill"] --> C["memory profile 2<br/>stateless"] --> D["strategy: noop"] --> E["registry<br/>default · noop · kv_store"] --> F["the turn runs<br/>with memory off"]
  G["Pipeline tab<br/>profile dropdown"] --> H["config draft<br/>React state"] --> I["memory select<br/>reads default"] --> J["no caller<br/>no request<br/>no save"]
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  class A,B,C,D,E,F good
  class G,H,I,J bad
```

**Fig. 1 — one turn's memory, and the tab beside it.** Red: the draft nothing reads, whose memory row shows
`default` · green: the chain the app honours, ending in the `noop` that actually runs. The two chains never
meet: the tab cannot see the memory profile, and the profile never reads the tab.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph OA["A — reader (taken)"]
    direction LR
    A1["read the profile's values"] --> A2["point at Cognitive Profiles"] --> A3["page says what it is"]
  end
  subgraph OB["B — session override"]
    direction LR
    B1["send cognitive_config"] --> B2["replaces the whole config"] --> B3["agent-chat only"]
  end
  subgraph OC["C — save to the profile"]
    direction LR
    C1["Save to profile"] --> C2["needs a memory picker"] --> C3["built-ins refuse"]
  end
  subgraph OD["D — delete the tab"]
    direction LR
    D1["move the indicators toggle"] --> D2["no page explains the vocabularies"]
  end
  OA ~~~ OB ~~~ OC ~~~ OD
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef cand fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  classDef plain fill:#20242c,stroke:#6b7280,color:#d0d0d0
  class A1,A2,A3 good
  class B1,B2,B3 cand
  class C1,C2,C3 cand
  class D1,D2 plain
  style OA fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style OB fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style OC fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style OD fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the options, grouped vertically with the ruling marked.** Green: the taken option · blue: a
candidate that lost · grey: the alternative not taken.

| | A — reader | B — session override | C — save to profile | D — delete |
|---|---|---|---|---|
| sites touched | 1 component + its first test | 2 components + a config home for the session | 2 components + the built-in error path | 1 component removed + the toggle relocated |
| removes | the wrong memory value and four selects that edit nothing | the inert draft | the inert draft | the page |
| breaks down | nowhere at run time — it stops claiming to configure | `from_dict` replaces the whole config, so a memory-only override resets the other three and drops persistence/compaction/summarization; the main-chat path takes no override at all | 2 of 8 profiles are built-in and read-only; the memory control becomes a second picker of the same row the Cognitive Profiles tab already owns | loses the only page that describes the four vocabularies side by side |
| agrees with earlier readings | yes — the profile already owns the config, on both paths | no — invents a per-session home that has no column | yes | neutral |
| cost | a component edit + the folder's first test | a session column + migration + both paths | ~40 lines + error path | removal + a toggle to re-home |

**The ruling: A, staged** *(2026-12-04 — the user's words: "Option A looks good.")*. Stage 1: the four
selects turn into read-only rows showing the selected profile's resolved values, memory included (read via
`memoryProfileService.get(profile.memory_profile_id)` — no backend change, and the strategy's own description
stays under its row); the page's copy stops promising configuration and points at the Cognitive Profiles tab;
the indicators toggle stays. One component edit, one test — the first in
`frontend/src/components/features/cognitive/` (no test folder exists there today). Stage 2, optional: add
`memory_profile_strategy` to `CognitiveProfileResponse` so the row needs no second request — and the same
field retires the name-keyed badge map at `CognitiveProfileSelector.tsx:23`.

The step once proposed here — map `stateless` to `noop` in the tab — is not needed: the two vocabularies
already agree in the data, and mapping would have touched the profile's *name*, not its strategy.

**B** lost on its transport: `from_dict` replaces the whole config, so a memory-only override resets the
other three and drops persistence/compaction/summarization, the session that would hold it has no column, and
only one of the two chat paths accepts an override at all. **C** lost on its target: it would duplicate the
memory-profile picker `CognitiveProfilesTab` already owns, and the two built-in profiles refuse to be written.
**D** was not taken — whether the page keeps its route once it is honest is still open (**Fig. 3**), and
stage 1 does not settle it.

## The one decision left

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  Q{"once it is honest,<br/>does the page still earn a route?"} --> R1["a reader page<br/>plus the indicators toggle"]
  Q --> R2["the page goes<br/>the toggle moves to Settings"]
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef plain fill:#20242c,stroke:#6b7280,color:#d0d0d0
  class Q choice
  class R1 good
  class R2 plain
```

**Fig. 3 — what stage 1 leaves on the table.** Amber: the question · green: the answer that keeps the one
surface describing the four vocabularies · grey: the cheaper answer, which leaves a page with one control.
This is the ruling A does not settle by itself.

## What is already settled (do not re-litigate)

- **The cognitive profile is the config's home.** Both chat paths resolve `context_builder`, `executor`,
  `memory_manager` and `response_formatter` from the agent's profile row, and the profile's memory profile
  supplies the strategy — `chat/router.py:3421-3453`, `agent_chat/router.py:246-249`. That is the app's
  existing answer, not a proposal.
- **The four vocabularies are the registries, and the tab's lists already match exactly:** context builder
  4, executor 4, memory 3, response formatter 3 (`context_builder.py:321-324`, `executor.py:557-560`,
  `memory_manager.py:676-678`, `response_formatter.py:184-186`) against `PipelineConfigTab.tsx:31-54`'s
  4/4/3/3. There is nothing to map: memory profile **names** include `stateless`, and their **strategies**
  are `default`/`noop`/`kv_store` — the mapping originally proposed here is already in the seed row.
- **The atlas is not what needs correcting.** `wiki/atlas/ui/pages/CognitivePipeline.md:58` already says the
  draft "is not persisted to the backend from this page", and
  `wiki/atlas/ui/components/features/cognitive/PipelineConfigTab.md` says memory "is forced to `'default'`".
  Both pages are accurate; the severity and the mechanism recorded against this finding are what this page
  corrects.
- **Deliberately out of scope:** the tab's Tip promising a chat-header quick-toggle that does not exist —
  copy deletion, no ruling. It belongs in the same commit as stage 1.

## Filed, not taken — two defects this measurement raised

- **The same class, in the editor that CAN write: hand-copied option lists.** `CognitiveProfilesTab.tsx`
  offers **3** of the registry's **4** context builders in both its create form (`:111-113`) and its edit
  row (`:172-176`). Three profiles are `skill_aware`; two of them are editable — `system-admin` (7) and
  `chat-skill` (8), and **8 is the profile both Bob and Lois use**. On either row the edit select has no
  matching option and Save reads the browser's fallback — `default`. Editing anything else on that row
  silently resets its context builder. The class is every select whose options are typed out in TSX instead
  of read from the registry. Deserves its own page and, by the triage's own definition (a silent overwrite of
  configuration), a P0 look.
- **`strategy` is an unvalidated free string, and the two paths fail differently.** `memory_profiles.py:39`,
  `:53` accept any 50 characters; an unknown value is a hard error on the pipeline path
  (`pipeline.py:293-301`) and a warning with memory disabled on the main path (`chat/router.py:1748-1754`).
  The UI cannot author a bad value only because `MemoryProfilesTab.tsx:106-108` offers `default` alone —
  which is its own defect for anyone who wants a `kv_store` profile without the API.

## What shipped

`PipelineConfigTab.tsx` — the four selects became four read-only rows, and the memory row reads the
selected profile's linked memory profile through `memoryProfileService.get()` and shows its **strategy**;
`CognitivePipeline.tsx` — the tab is named **Inspector**, the page copy says it reads, and the
`PipelineConfig` type and its draft state are gone. `bd5a173` carries the component, its first test
(`frontend/src/components/features/cognitive/__tests__/PipelineConfigTab.test.tsx` — five cases, the
memory-strategy one pinned so `default` cannot come back), and the sweep of
`wiki/atlas/ui/pages/CognitivePipeline.md`,
`wiki/atlas/ui/components/features/cognitive/PipelineConfigTab.md` and
`wiki/help/cognitive-pipeline.md`.

Not taken: stage 2 (`memory_profile_strategy` on `CognitiveProfileResponse`, which would also retire the
name-keyed badge map at `CognitiveProfileSelector.tsx:23`), and the two defects filed above.
