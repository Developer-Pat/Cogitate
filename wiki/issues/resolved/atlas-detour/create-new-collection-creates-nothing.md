---
title: "Create new collection" creates nothing — the Add to Collection modal's one offer ends in onClose
type: issue
category: issues
order: 7
confidence: high
created: 2026-12-04
updated: 2026-12-04
tags: [type/issue, domain/collections]
---

# "Create new collection" creates nothing — the Add to Collection modal's one offer ends in onClose

**Status**: **LANDED — `f0c445e`** *(the create + add, its four tests, and the atlas page sweep)*. A:
create with the entity's type, add the entity, refetch the list. B and C were not taken; the duplicate-name
lead below stands.
**Found**: 2026-12-04, picking up the atlas component finding that `AddToCollectionModal`'s "Create new
collection" only closes. Every line number and every count below was measured today against the working tree
and the live `cogitate.db`.
**Where**: `frontend/src/components/features/collections/AddToCollectionModal.tsx`,
`frontend/src/services/domain/CollectionsService.ts`, `backend/app/domain/collections/`.

---

## The short version

The "Add to Collection" modal offers **Create new collection** — offered exactly where a reader has found
nothing to add to — and its Create button does one thing: `onClose()` (`AddToCollectionModal.tsx:100-104`),
under a comment claiming creation is "handled elsewhere". It is not: no caller of the modal creates, and the
modal is the only surface with the name typed into it. The transport is already there and cheap — `POST
/api/v1/collections` with a **name and the entity's type** is a complete payload (the schema defaults the
colour to `#3B82F6` and the icon to `folder`, `schemas.py:26-27`), and the list this modal renders filters on
the **collection's** own `entity_type` (`service.py:117`), which is why the new row appears immediately if it
is created with the entity's type. Two clicks of nothing instead of one click that works.

## The evidence

*Measured 2026-12-04, before the fix landed. Row 1 is the record of the defect; the handler it names now
creates, adds and refetches.*

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `AddToCollectionModal.tsx:100-104` | `handleCreateCollection` → `onClose()`; the comment says "creation handled elsewhere" | the modal's only Create button |
| 2 | `AddToCollectionModal.tsx:186-222` | the inline form: name input, Create (disabled while blank), Cancel | a reader with no collection to tick |
| 3 | `AddToCollectionModal.tsx:224-235` | the empty state: "No collections found for this entity type" + **Create your first collection** | the same reader, one state earlier |
| 4 | `CollectionsService.ts:122` | `createCollection(CollectionCreate)` → `POST /api/v1/collections` | the Collections page, Teams, Tool collections (3 callers) |
| 5 | `types/collections.ts:45-52` | `CollectionCreate` needs `name` + `entity_type`; `color`/`icon` optional | any caller |
| 6 | `domain/collections/schemas.py:26-27` | `color` defaults to `#3B82F6`, `icon` to `folder` | every create request |
| 7 | `domain/collections/service.py:41-69` | `create_collection` commits name, entity_type, colour, icon — no duplicate-name guard | every create request |
| 8 | `domain/collections/service.py:117` | the list filters `Collection.entity_type == entity_type` — the collection's own type | the modal's list |
| 9 | `domain/collections/service.py:215-231` | `add_item_to_collection` returns `None` when the item is already there — a silent no-op, never a duplicate | every add |
| 10 | `ToolsTableActions.tsx:129`, `AgentTableActions.tsx:107`, `CollectionsTab.tsx:301`, `ProfileList.tsx:443` | four call sites, two entity types (`tool`, `agent`) | the Tools and Agent Profiles tables |

**How far the values actually travel** — followed at each site, because a "constant with a caller that
overrides it" is harmless:

- **The entity's type:** every caller passes it (`entityType="tool"` or `"agent"`), and the modal already
  holds it in a prop — so a create has everything it needs without a new argument.
- **The new collection's visibility:** guaranteed by the filter in row 8. A collection created with the
  entity's type matches the very query the modal ran, so a refetch shows it; nothing else about the new row
  has to be predicted locally.
- **The add:** idempotent by row 9. Creating and then adding the entity cannot double-add, so the ordering
  of the two calls is free.
- **Empty collections are tolerated, not anomalous:** measured in the live DB — **8** collections, **16**
  items, and **3** of the 8 are empty today (`Cogitate Library`, `Online Search`, `Shallow Agent Kit`).

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  B1["Create button"] --> B2["handleCreateCollection"] --> B3["onClose()"] --> B4["the form is gone<br/>nothing exists"]
  C1["createCollection()<br/>the transport that already exists"] --> C2["POST /api/v1/collections<br/>name + the entity's type"] --> C3["a collection of this type"] --> C4["matches the modal's own<br/>entity_type query"]
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  class B1,B2,B3,B4 bad
  class C1,C2,C3,C4 good
```

**Fig. 1 — the button's road and the road that exists.** Red: what Create does today, which ends with the
typed name discarded · green: the call the app already makes from three other pages, and the reason a
collection made with the entity's type reappears in this very list.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph OA["A — create, then add (recommended)"]
    direction LR
    A1["create with the entity's type"] --> A2["add the entity"] --> A3["refetch the list"] --> A4["the row shows under Already in"]
  end
  subgraph OB["B — create, then tick"]
    direction LR
    B1["create"] --> B2["tick the new row"] --> B3["Save adds"] --> B4["Cancel leaves it empty"]
  end
  subgraph OC["C — no form here"]
    direction LR
    C1["drop the button"] --> C2["point at Collections"] --> C3["the task moves pages"]
  end
  OA ~~~ OB ~~~ OC
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef cand fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  classDef plain fill:#20242c,stroke:#6b7280,color:#d0d0d0
  class A1,A2,A3,A4 good
  class B1,B2,B3,B4 cand
  class C1,C2,C3 plain
  style OA fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style OB fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style OC fill:#20242c,stroke:#6b7280,color:#d0d0d0
```

**Fig. 2 — the options, grouped vertically.**

| | A — create then add | B — create then tick | C — no form here |
|---|---|---|---|
| calls | create + add, then one list refetch | create, then the existing Save | none here |
| what the reader sees | the collection exists and holds the entity | the collection exists; they must still press Save | a link away from the task |
| where it breaks down | a create that succeeds and an add that fails needs its own sentence ("created, not added") | Cancel after Create leaves an empty collection — tolerated (3 of 8 today) but unexplained | the modal is the place the gap is discovered; a link leaves that reader stranded |
| agrees with the modal's purpose | yes — the modal is "Add to Collection" | partly — Save stays the only commit | no |
| cost | ~25 lines, one toast pair, one refetch | ~15 lines | a removed form + a route the modal does not own |

**Recommendation: A.** The modal's entire purpose is to put this entity into a collection; a collection
created here should hold it, and pressing Create twice (Create, then Save) to achieve the one thing the modal
is for is the defect in a milder form. The add is idempotent (row 9), so the two calls are safe in either
order, and the refetch makes the list the one source of truth rather than a locally patched row.

## What is already settled (do not re-litigate)

- **The payload's shape.** `name` + `entity_type` is complete; the schema supplies `#3B82F6` and `folder`
  (`schemas.py:26-27`). Nothing here needs a colour or icon picker.
- **Why "with the entity's type" is load-bearing.** The list filters the collection's own `entity_type`
  (`service.py:117`), so a collection created with any other type would be invisible to the very modal that
  made it.
- **The add is idempotent.** A second add of the same entity returns `None`, not an error and not a
  duplicate (`service.py:215-231`).
- **Empty collections exist and are tolerated.** 3 of the 8 in the live DB hold nothing.

## Filed, not taken — one defect this measurement raised

- **No duplicate-name guard on create.** `create_collection` (`service.py:41-69`) has no uniqueness check and
  the table's indexes are all non-unique (`ix_collections_name`, `ix_collections_name_user`), so the inline
  form will happily create a second collection called `News Team`. Whether the API should refuse that is its
  own decision, not this button's — but the create path's error copy should pass the server's sentence
  through rather than invent one.

## What shipped

`AddToCollectionModal.tsx` — `handleCreateCollection` creates with the entity's type, adds the entity, and
refetches the list; the create is disabled and reads **Creating…** while it runs. Two failure sentences,
because there are two steps: the create's own server message passes through, and a create that succeeds
while the add fails says *"created, not added"* rather than claiming success. `f0c445e` carries the
component, its first test (`frontend/src/components/features/collections/__tests__/AddToCollectionModal.test.tsx`
— four cases, including the two-step failure and "Create stays disabled on a blank name"), and the atlas
page sweep. Verified end to end in the running app: a tool's modal created a collection, the row appeared
under *Already in these collections* with the entity, and the toast named both.
