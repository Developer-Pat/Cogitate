---
title: The team toolbox flow cannot assign anything — a toolkit id goes to the tool route, and the schema refuses the source
type: issue
category: issues
order: 3
confidence: high
created: 2026-12-07
updated: 2026-12-07
tags: [type/issue, domain/teams, domain/tools]
---

# The team toolbox flow cannot assign anything — a toolkit id goes to the tool route, and the schema refuses the source

**Status**: **LANDED — `d3eb420`** *(ruled 2026-12-07: "Both look like option B — the recommended.")*. The
toolbox flow is a real backend seam: a toolkit assignment expands into per-tool rows carrying the toolkit as
their `source_id`, and a toolkit is removed as one act.
**Found**: 2026-12-07, reading the teams/tools family against the atlas, then probed against the running app.
Every line number below was re-measured today, not carried over; the two HTTP outcomes are live responses from
`localhost:8000`.
**Where**: `frontend/src/pages/TeamDetail.tsx`, `frontend/src/components/Teams/AddToolboxesModal.tsx`,
`frontend/src/services/domain/TeamToolService.ts`, `frontend/src/types/team_tools.ts`,
`backend/app/api/v1/teams/router.py`, `backend/app/domain/tools/team_tools_service.py`,
`backend/app/domain/tools/team_tools_schemas.py`, `backend/app/domain/tools/team_tools.py`.

---

## The short version

"Add toolboxes" is a control with no destination. The modal lists **toolkits** — collections of tools
(`entity_type: 'tool'`) — and hands each id to `handleAssignToolbox`, which posts it to
`POST /api/v1/teams/{id}/tools` as `tool_id` with `source_type: 'toolbox'`. That request cannot be accepted at
either layer: the Pydantic schema pins `source_type` to `^(direct)$` (**422**), and even spelled `direct` the
domain service looks the id up in the `tools` table and finds nothing (**400**). The page's catch writes both to
`console.error`, so the dialog closes on nothing and the team's tool list is unchanged. The `team_tools` table
has **0 rows**: this path has never produced one. The data model, meanwhile, anticipates the feature —
`source_type`/`source_id` exist with an index, and the frontend type calls the union `'direct' | 'toolbox'` —
so the flow was designed and never built. The choice is to build it (the table and the kits precedent both say
how) or to take the button away.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `frontend/src/pages/TeamDetail.tsx:141-154` | `handleAssignToolbox` posts `{tool_id: <toolkit id>, source_type: 'toolbox', priority}` | `AddToolboxesModal`'s `onAssign` (`TeamDetail.tsx:356`) |
| 2 | `frontend/src/pages/TeamDetail.tsx:120-122`, `:318` | the "Add toolboxes" opener and its prop `onAddToolboxes` | the Tools & Toolboxes card |
| 3 | `frontend/src/components/Teams/AddToolboxesModal.tsx:36` | lists `collectionsService.listCollections({ entity_type: 'tool' })` — TOOLKITS, not tools | the modal's mount effect |
| 4 | `frontend/src/components/Teams/AddToolboxesModal.tsx:70-80` | `handleAssign` awaits `onAssign(toolboxId, priority)` per selection, then closes | the Assign button (`:187`) |
| 5 | `frontend/src/services/domain/TeamToolService.ts:319-348` | `assignToolToTeam` posts to `${teamsPath}/${teamId}/tools` with whatever body it is given | `handleAssignToolbox`, `handleAssignTool` |
| 6 | `frontend/src/services/domain/TeamToolService.ts:404-409` | the "Team Toolbox Management" section is an EMPTY banner — no method exists | nothing; there is nothing to call |
| 7 | `frontend/src/types/team_tools.ts:14`, `:23-24` | `TeamToolSourceType = 'direct' \| 'toolbox'`, with `source_id` commented "toolbox_id if source_type is 'toolbox'" | the page's own filtering (`AddToolboxesModal.tsx:39-41`) |
| 8 | `backend/app/domain/tools/team_tools_schemas.py:38-46` | `TeamToolCreate.source_type` is `pattern="^(direct)$"` — `'toolbox'` is refused at validation | every POST to `/teams/{id}/tools` |
| 9 | `backend/app/domain/tools/team_tools_service.py:65-69` | after validation the service needs a real `Tool` row for `tool_id`; a collection id is not one → `None` → 400 | the same route, spelled `direct` |
| 10 | `backend/app/api/v1/teams/router.py:376-410`, `:438-446` | the only team-tool mutations are tool-shaped (`/tools`, `/tools/{tool_id}`); **no toolbox route exists** | the frontend |
| 11 | `backend/app/domain/tools/team_tools.py:78-86`, `:125` | `source_type` + `source_id` columns and `ix_team_tools_source` — the table is built for a toolbox source | **no writer anywhere** |
| 12 | live probe, `POST /api/v1/teams/3d601406…/tools` with `source_type: "toolbox"` | **HTTP 422** — `String should match pattern '^(direct)$'` | the modal's Assign |
| 13 | live probe, same path with `source_type: "direct"` and a toolkit id as `tool_id` | **HTTP 400** — `Failed to assign tool to team` | the same handler, one layer down |
| 14 | `cogitate.db` `team_tools` | **0 rows** — no team-tool assignment of either kind has ever landed | — |

**How far the values travel** — the chain from the button to the wire, checked at each step:

- **The page:** `handleAssignToolbox` is the ONLY caller of `assignToolToTeam` that sets `source_type:
  'toolbox'`; `handleAssignTool` (`:124-139`) sends `'direct'` with a tool id taken from the tools list
  (`AddToolsModal.tsx:36-37`), which is the shape the route accepts — though `team_tools` holds 0 rows, so
  nobody has exercised even that half yet.
- **The service:** `assignToolToTeam` does not inspect the body; it posts what it is handed, so the toolkit id
  reaches the route as `tool_id` unchanged.
- **The route:** `assign_tool_to_team` validates against `TeamToolCreate` FIRST, so the 422 precedes the
  service; the 400 branch (`router.py:401-405`) is what a `direct`-spelled call gets afterwards.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  BTN["Add toolboxes<br/>TeamDetail.tsx:120"] --> MODAL["AddToolboxesModal<br/>lists toolkits<br/>entity_type 'tool'"]
  MODAL --> H["handleAssignToolbox<br/>:141 — toolkit id as tool_id"]
  H --> POST["POST /teams/{id}/tools<br/>source_type 'toolbox'"]
  POST --> V{"TeamToolCreate<br/>pattern ^(direct)$"}
  V -->|toolbox| E422["422 — refused at the schema"]
  V -->|direct| SVC["assign_tool_to_team<br/>db.get(Tool, id)"]
  SVC -->|not a Tool row| E400["400 — Failed to assign tool to team"]
  E422 --> LOG["console.error<br/>dialog closes, list unchanged"]
  E400 --> LOG
  MISS["no toolbox method<br/>TeamToolService.ts:404 — empty banner"] -.->|the half that is missing| H
  SRC["team_tools.source_type + source_id<br/>indexed, never written"] -.->|the model anticipates it| E422
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class E422,E400,LOG,MISS bad
  class SRC good
  class V choice
```

**Fig. 1 — the flow as it stands, and the half that was never built.** Red: every step on the failure path,
including the empty toolbox section that has no method to call · amber: the schema that refuses the source ·
green: the `source_type`/`source_id` columns the table already carries for it.

The modal is not the defect: it lists the right things, filters correctly and closes cleanly. The defect is
that the only route it can reach takes tools.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — remove the flow"]
    direction LR
    A1["delete the modal, the opener<br/>and handleAssignToolbox"] --> A2["team keeps per-tool assignment only"]
  end
  A ~~~ B
  subgraph B["OPTION B — build it, with provenance (recommended)"]
    direction LR
    B1["POST /teams/{id}/toolboxes<br/>{collection_id, priority}"] --> B2["expand collection_items into one<br/>TeamTool row per tool, source_id = collection"] --> B3["DELETE by collection_id<br/>removes the set as one act"]
  end
  B ~~~ C
  subgraph C["OPTION C — expand in the client"]
    direction LR
    C1["modal fetches the toolkit's tools"] --> C2["N direct POSTs<br/>provenance lost"]
  end
  style A fill:#20242c,stroke:#6b7280,color:#d0d0d0
  style B fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style C fill:#16233a,stroke:#5b9bd5,color:#dbeafe
```

**Fig. 2 — the three shapes, grouped vertically with the recommendation marked.** A takes the promise away · B
keeps the promise and the provenance · C keeps the button and loses the record of where the tools came from.

| | A — remove | B — build (backend) | C — client expand |
|---|---|---|---|
| sites touched | 5 frontend files, 1 modal deleted | 2 routes, 2 service methods, 1 page handler, tests | 1 modal/handler, no backend |
| what it removes | the control that cannot work | the dead end — the flow becomes real | the dead end, in appearance |
| where it breaks down | loses a designed capability the table already carries | an assign is N rows; "remove the toolbox" needs a delete-by-source | a tool in two toolboxes gets two identical `direct` rows; sync has no source to blame |
| agrees with earlier rulings | the destructive rule (take away a promise rather than leave it broken) — but nothing asked for the removal | **the kits precedent**: an agent attaches a KIT and its tools arrive; the team surface should read the same | the direct-tool path that already works |
| cost | S | M (backend + page + tests) | S/M |

**Recommendation: B, staged.** Stage 1 is the backend seam: `POST /teams/{id}/toolboxes` and
`DELETE /teams/{id}/toolboxes/{collection_id}`, expanding `collection_items` into one `TeamTool` row per tool
with `source_type='toolbox'` and `source_id=<collection>`; the schema's pattern becomes `^(direct|toolbox)$`
with `tool_id` no longer required on that route. Stage 2 is the page: `TeamToolService` gains the two methods
where the empty banner is, `handleAssignToolbox` calls them, and the card shows a toolbox assignment as one
entry. Stage 3 the tests: one refusal was invisible because nothing asserted the POST body's shape — the new
route's test pins the expansion (a toolkit of 3 tools → 3 rows, one source id) and the removal.

Option C is the temptation and the wrong half: it makes the button appear to work while deleting the one datum
(`source_id`) the table was given to hold, and the team-tool SYNC's conflict reporting has no way to name a
group of tools that arrived together.

**Ruled: B, staged** *(2026-12-07)*. A lost because it takes away a designed capability the table already
carries; C lost because it keeps the button and silently drops the provenance the table exists to hold.

## What is already settled (do not re-litigate)

- **A team is a Collection with `entity_type: 'agent'`** — the router enforces it (`teams/router.py:392-397`),
  and the team members are `collection_items` rows of `entity_type: 'agent'`.
- **A toolkit is a Collection with `entity_type: 'tool'`, and its contents are `collection_items`** — the same
  shape the toolkits pages and the agent KITS use; measured: 5 toolkits, 13 tool items in this install.
- **Tools are rows in `tools` with UUID ids** — the direct path (`handleAssignTool` → `source_type: 'direct'`)
  works and is not in question.
- **Deliberately out of scope:** the sync's conflict resolution (`sync_team_tools_to_agents`) and the
  remove-by-tool `source_type` query on `DELETE /tools/{tool_id}` — both behave, and both would only be
  re-read if B lands.

## What shipped (`d3eb420`)

`TeamToolboxCreate` + `TeamToolboxAssignResponse` in `team_tools_schemas.py`;
`TeamToolsService.assign_toolbox_to_team` / `remove_toolbox_from_team` in `team_tools_service.py`;
the two routes in `teams/router.py` (400 when nothing could be created, 404 when a removal names no
assignment), each assign auto-syncing members like the single-tool path. On the page:
`TeamToolService.assignToolboxToTeam` / `removeToolboxFromTeam`, `TeamDetail`'s toolkit handler and its
remove action (both toasted), and `TeamToolsTab`'s one-entry-per-toolkit grouping with **Remove toolkit**.
`TeamToolCreate` was NOT widened — the toolkit path has its own route.

**Verification:** three API tests (expansion with provenance; idempotent 400 + whole-set removal + 404;
unknown collective / non-toolkit refusal), the service's two envelope cases, and the Teams folder's first
component test (the grouping and the remove action). Measured live in the dev app: a 6-tool kit assigned
to a memberless collective made 6 rows with `source_id` = the kit, the page showed one `Workspace · 6 tools`
block, and removing it took all six rows and toasted.
