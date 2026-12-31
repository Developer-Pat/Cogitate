---
title: Macro System Architecture
type: atlas-devnote
category: macros
order: 1
confidence: medium
updated: 2026-12-30
tags: [type/dev-notes, domain/macros]
---

# Macro System Architecture

## Overview

The macro system is built around `AgentMacroService`
(backend/app/domain/macros/services.py) — macro SETS organized under
meta-topics, with export/backup support.

## Core model

- **Macro sets** — collections of related macros; CRUD + search via
  AgentMacroService (create/get/search/list/update/delete_macro_set).
- **Meta topics** — organizing layer above sets; each set can be
  grouped under a topic (create/list/update/delete_meta_topic,
  list_topics, get_macro_set_by_topic, load_meta_topic).
- **Slots** — sets can reference slot numbers (parsed by
  `_parse_slot_number`) for templated positioning.

## API surface

- **CRUD**: backend/app/api/v1/macros/router.py — macro sets,
  meta-topics, search, saves, load/save.
- **Export/import**: export_router.py — macro-sets, meta-topics,
  all, import, templates.
- **Backup/restore**: backup_router.py — create/list/restore/delete.

## Supporting services

- export_service.py, backup_service.py, cmn_resolver.py,
  db_retry_utils.py (retry wrappers for DB calls).

## Macro set → agent binding (CMN addresses)

`cmn_resolver.py` resolves CMN addresses programmatically (no LLM
mapping; an LLM mapping would be an error source):

```
System (full):     SM.<MT>.<T>.<M>.<F>
System (shorthand): SM.<MT>.<M>.<F>
Agent:             AM.<MT>.<T>.<F>
```

- `SM`/`AM` = namespace (System Macro / Agent Macro)
- `MT<n>` = Meta Topic ID (DB pk), `T<n>` = topic index (0-based
  within topic_mappings), `M<n>` = macro set index (0-based),
  `F<n>` = function slot (0-based: F0→f1_macro ... F4→f5_macro)

## Frontend Macros page

`frontend/src/pages/Macros.tsx` + `useSystemMacrosStore`
(`stores/macroSetsStore.ts`) using raw `fetch` against the REST
surface (`/api/v1/macros/*`) — the store is the only macro state
holder.

## The A-key bank (the second macro surface)

The chat input's A1-A5 keys are a SECOND macro bank, distinct from
the F/M topic keys:

- **Semantics**: F-keys are topic-scoped CONTENT (what to ask —
  changes with the selected M topic). A-keys are
  context-independent UTILITY (conversational / diagnostic /
  response prompts). Same data machinery, different content axis.
- **Rendering**: A1-A5 are FLYOUTS (multi-item) — no M-key
  selector; a flyout IS the content. Each A-key = one of the A
  source's first-5 mapped macro sets; the flyout items = that
  set's non-empty f1-f5 macros. Full + compact layouts render
  from the same builder (MacroKeyboard.tsx).
- **THE SURFACE SPLIT**: the agent chat and
  the Exa page render the SAME ChatInterface but keep FOUR
  independent selections — Agent/Exa × F/A. utils/macroSurface.ts
  scopes the storage keys: the agent surface keeps the legacy
  BARE keys (`cogitate_selected_meta_topic`,
  `cogitate_akeys_meta_topic` — no migration); exa gets
  ':exa'-suffixed keys. The store holds the ACTIVE surface
  (`surface` + `setSurface`, called by ChatInterface from the
  agentId — the pages are separate routes, never co-mounted) and
  routes every load/save/resolve through it.
- **THE SOURCE RESOLUTION (the conflation guard)**: the A bank is
  fed by a meta-topic designated in its OWN persisted setting
  (utils/aKeysSource.ts, surface-scoped) — NEVER the F/M keys.
  The cascade: explicit A-default → the seeded "A-Key Macros"
  meta-topic → NULL (deactivated with a visible reason).
  Deliberately NOT the F-side first-available fallback — A
  content is semantic, wrong content is worse than none.
- **DIRECT SELECTION — the keyboard selectors**: each
  bank has a tiny icon selector on the keyboard row (TopicFlyoutButton
  with bank='f'|'a' + iconOnly): the F selector after the M group,
  the A selector beside the A keys. SELECT IS PERSIST — the A
  pick calls setAKeysDefault (no separate Load/Set steps); the
  tooltips carry the state readout ("F topic: X" / "A source:
  Y"). There is no standalone row-2 topic pill; the Macros page
  shows only the audit readout.
- **NO REFRESH BUTTON**: there is no refresh button —
  useMacroSync (App-level, the event bus) reloads both banks
  on every macro:* / meta-topic:* change event. Edits made
  anywhere propagate to open chat pages automatically.
- **The seed**: backend/app/domain/macros/seeds.py — idempotent
  startup seed (wired in main.py beside seed_agent_packages)
  creating the "A-Key Macros" meta-topic (A1-A5 mappings) + 5
  starter sets. Creates only what is missing; never overwrites
  user edits.
- **Store**: macroSetsStore (surface + aKeysMetaTopicId +
  setAKeysDefault); the cascade re-resolves on every
  loadMetaTopics/reloadMacros/setSurface.

## Personal macro sets (Track D — the agent's own prompt bank)

An agent's macro sets are **first-class assets of the agent**: files in its own
workspace, read and edited by the agent, travelling with the agent folder.

- **Storage** — `agents/<key>/macros/<slug>.json`, one set per file with the
  `macro_sets` field names (`topic`, `name`, `description`, `f1_macro` … `f5_macro`)
  plus an optional `m` (1..5) — the M key the set is placed on. Any number of sets
  may live in the folder; the keyboard has five keys (`MAX_SLOTS = 5`). The F-key
  choice lives beside it in `agents/<key>/macro-selection.json`
  (`{"meta_topic_id": -1, "set": "<topic>", …}` — `meta_topic_id` `-1` = the
  Personal bank; a positive id = a DB meta-topic). A shared-topic selection also
  carries `mapping_index` — the M-key pick inside that topic (missing = 0).
- **Tool** — `personal-macros` (builtin, `file-write` GRAS, `needs_workspace`):
  `list` / `read` / `write` / `select` / `place` / `delete`, every action returning the
  disk read-back; `list`/`read`/`select` carry `m` and a `live` block (what the saved
  selection puts on the keys). `place(topic, m)` puts a set on an M key and swaps when
  the key is held; `m` omitted takes it off the keys. Names resolve by topic → file slug
  → display name (a name matching two sets is refused). No A-key actions, no DB rows
  touched. Domain module: `backend/app/domain/macros/personal.py`.
- **Composing into the keyboard** — with `agent_id` on `GET /api/v1/macros/meta-topics`
  and `GET /api/v1/macros?all=true`, the API appends one synthesized **Personal**
  meta topic (id `-1`) whose `topic_mappings` are the M1–M5 slots: a set placed on slot
  k first, then unplaced sets filling the free slots in topic order; an internal hole is
  an empty mapping (the keyboard disables it), trailing empties are dropped. Each
  mapping's `topic` is namespaced `personal:<key>:<topic>` (cannot collide with a DB
  topic — the keyboard looks sets up by topic name) and `label` is the display name.
  `personal_selection` rides the meta-topics response.
- **The selection** — the store prefers the agent's server selection over
  localStorage (its own `select`, or the user's last flyout pick — `selectMetaTopic`
  writes through to `POST /api/v1/macros/agent-selection`; an M-key pick inside a
  shared DB topic is written through the same call as `mapping_index`). The keyboard's M-key
  index is store-held (`selectedMappingIndex`) so a selected set lands on its index;
  the announcement `macro:<agent_id>:selection` reloads open surfaces via
  `useMacroSync`.
- **Riding the kit** — the tool joins the News Desk kit via the desk's manifest
  (`desk.json` `kit.builtin_tools`, installed by `scripts/core/provision_app.py`);
  its skills (`personal-macros`, `managing-news-sources`, `managing-news-beats`) are **desk-owned**: `desk.json`
  `skills` names the desk's `skills/*.skill.md` files, served at `GET /api/skills`
  (+ `/api/skills/<name>`), and `provision_app.py` fetches them into each journalist's
  `agents/<key>/skills/`, records the desk-owned set in `skills/.desk-skills.json` and
  appends the names to `Agent.skills`. No shared-library copy exists.
- **The names reach the prompt** — the chat and agent-chat resolvers pick the
  skill-aware context builder in place of the plain `default` whenever the agent
  declares skills (a fresh install has no cognitive profile); the builder loads each
  name from `agents/<key>/skills/` (agent-local first, the shared `skills/` library as
  fallback) and appends the `[Skills]` block to the system prompt. A profile naming
  `minimal` or `augmented` keeps that strategy and loads no skills.
