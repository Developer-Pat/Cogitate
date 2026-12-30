---
title: Packaging and Ownership — system, application, agent
type: atlas-devnote
category: design
order: 6
confidence: high
created: 2026-12-23
updated: 2026-12-30
verified: 2026-12-30
tags: [type/dev-notes, domain/design, domain/agents, status/active]
---

# Packaging and Ownership — system, application, agent

> **Status: the staff roster, the desk manifest, the agent package format, the installer and
> the model self-test are live.**
> The desk app carries the `staff` table, `POST /api/staff` (claim, idempotent
> on the handle — one card per handle), `POST /api/staff/{id}/depart`, `GET /api/staff`,
> the nullable `filings.staff_id` and the seeded cards for `bob`, `lois`, `larry` and
> `desk-check`. Its wiring (`desk.json`, served at `GET /api/manifest`) carries the
> six tool descriptors, the News Desk kit, the desk macro topic and the `team` block,
> and the host
> ships one generic provision command (`scripts/core/provision_app.py`) that reads a
> manifest and installs it. The package format (**1.2**) — `requires`, including
> `requires.model` — is validated by `read_package` (`domain/agents/shipped.py`,
> `domain/agents/package_format.py`); the two character repos `cogitate-newshound-bob` /
> `-lois` carry it, Cogitate ships Chester only (`backend/templates/agents/chester/`), and
> the desk carries its character catalog (`agents/index.json`, served at `GET /api/agents`).
> **The installer is `domain/agents/package_install.py`** — install / uninstall / upgrade, the
> model choice (`_choose_service`), `package.lock.json`, the staff credential `staff.json`,
> the archive at `agent-archive/staff-<id>/` and the `uninstalled:<key>` marker — driven by
> `scripts/core/install_agent.py` (one JSON object on stdout, the contract Exa drives). The
> install's model choice is announced in the app (the message center, `kind: agent-install`)
> and the matched model is proved by the **POST**, the agent self-test
> (`domain/providers/model_self_test.py`, CLI `self-test <key>`). Bob and Lois are adopted on
> the live install (their existing rows; workspace keys `bob` and `reporter-probe`).
> The existing pieces it builds on are real: the shipped agent templates
> (`backend/templates/agents/<key>/`), the release artifact
> (`./cogitate.sh release`), and the desk app (`cogitate-news`).

Cogitate is the **system**; the News Desk is an **application** on it; Bob and
Lois are **characters** (agent packages) that work at that desk. Each one ships
from its own repo and installs or uninstalls on its own. The point of the split
is that an application or a character can be downloaded, installed and removed
without touching the system's code, and that the system carries no knowledge of
any particular application or character.

## The three layers

| Layer | Is | Ships from | Installed by | Owns |
|---|---|---|---|---|
| **System** — Cogitate | a Python app + frontend, the runtime | `cogitate` release tarball + `.sha256` | `./cogitate.sh install` (uv) | agent rows, kits and tools, provider/model, auth, sandbox |
| **Application** — `cogitate-news` | a standalone HTTP service + its wiring | its own repo; same release pattern | the service runs on its own; its wiring is installed into Cogitate by a manifest | filings, source policy list, desk macro topics, editor authority |
| **Agent package** — `cogitate-newshound-bob` | data: character + defaults | git tag (content); tarball + `.sha256` (asset) | the host's install command, reading its manifest | persona, face, default skills, default macro sets, beat sheets |

**The rule that makes it work: a package is defaults + character; the workspace
is runtime.** What a reporter has learned — `state.json`, memory, assignments,
reports — is runtime and never published. It also is never rewritten by an
upgrade: the package owns only what it shipped.

## Where each kind of data lives

| Data | Owner | Home |
|---|---|---|
| The agent row, provider/model service, kits, tool definitions | the system | Cogitate's DB |
| The source access policy list, the filings, coverage state | the application | the desk app's DB |
| The staff roster — identity of everyone who files: `staff_id`, handle, name, bio, status | the application | the desk app's DB |
| Desk macro topics (prompt sets the desk offers) | the application | the desk's manifest |
| Persona, face, default skills, default macro sets, beat sheets | the agent package | the package repo |
| `state.json`, memory, assignments, reports, current macro selection | runtime | `agents/<key>/` on the host |
| Provenance of what was installed | the host | `agents/<key>/package.lock.json` |

## The manifests

### Agent package — `package.json` (format_version 1.2)

The format already exists in `backend/templates/agents/<key>/package.json`; a
downloaded package uses the same file, plus a `requires` block:

- identity: `key` (the workspace key and byline), `name`, `description`, `tags`
- **the two ids (format 1.1 and later):** `id` — the **registration number** minted once in the
  character's repo (a UUID; required in 1.1, optional in 1.0); `parent_id` — the
  **paternal id**, the registration number of the character this one was cloned from
  (optional; absent means no parent — never a zeros sentinel; may not equal `id`). Both
  are LINEAGE, never authority: the host uses `id` to recognise the character (reinstall,
  archive lookup, fork flagging); the desk's identity stays its minted `staff_id`, and
  the claim is keyed on the handle (one card per handle) — `source` is recorded
  provenance only.
- character: `persona` (path), `face` (image), `parameters`, `llm_spec`,
  `execution_mode`
- surface: `skills` (names from the shared library), `kits` — **by name, never
  an id**
- `requires`: `host` (the package format contract — the same number as `format_version`,
  matched against the formats the host supports: 1.0, 1.1 and 1.2), `desk` (the minimum
  application version, `">=0.5.0"` or a bare `"0.5.0"`), any kit names the install must find
  (`kits`), and — format 1.2, where it is required — **`model`**, the model need (see *The
  model a package needs* below). A missing or mismatched host, a non-minimum desk requirement,
  a non-list `kits` and an unknown `model` field are refused with a reason when the package is
  read; so is `requires.model` in a 1.0/1.1 package (it belongs to 1.2) and its absence in a
  1.2 package.

**Never in a package:** an agent id, a service, provider or model **name** (the package
declares a need instead — `requires.model`), memory, state, filed news, tool definitions the
system ships.

**The `description` is about the character alone.** It must stay true whatever the roster
does — never positional or relative ("the desk's second pair of eyes", "the newest
reporter", a count, a mention of another character or of the team). Adding a reporter or
removing Bob must not falsify Lois's description, and nothing outside the package can fix
it when it does. The same sentence is the desk's roster bio and the catalog entry, so the
package is its single home.

A character's repo, one per character, named `cogitate-newshound-<key>`:

```
package.json      the manifest
persona.md        the character's charter
face.png          the face
macros/*.json     default personal macro sets
skills/           optional skill overrides (a package may pin its own copy)
README.md
```

The built-in templates in `backend/templates/agents/` are built-in packages in
the same format — same contract, different source.

### The face — `face.png`

One portrait serves every agent surface, small and large. These are the sizes and
the safe area a character's face is drawn for; the host does not check the image's
dimensions, so this is the author's rule, not a validator.

- **The file.** A square PNG at **1024 × 1024** in the package root, named by the
  manifest (`"face": "face.png"`). It fills the square edge to edge — no border, no
  transparency needed.
- **The composition.** Head and shoulders, the eyes in the upper third, the head
  centred in the square. Keep the face inside the **inscribed circle** (a circle
  touching the four edges): the chat header's 32 px agent chip clips the image to a
  circle, so a head that reaches the corners loses its ears at the smallest size.
  Nothing essential (eyewear, badge, wordmark) in the outer ~12 % of the frame.
- **Text on the face (optional).** A wordmark is allowed — a band on the left edge
  (`LOCAL NEWS` on Larry Local) or one word on a hat (`Press` on Robert Rathbone) —
  but it must be large block lettering with high contrast: it has to read at 48 px,
  a letter about a tenth of the frame's height. A caption that only reads at 256 px
  is noise at 32 px.
- **Quiet bottom.** The empty-state hero lays the agent's description over the
  bottom of the portrait on hover — keep the bottom fifth free of lettering.
- **Weight.** ~1–2 MB at 1024² is normal; smaller is better — the image is copied
  at install (the desk's staff card keeps its own copy).

Where the face is shown:

| Surface | Size | Crop |
|---|---|---|
| Agent selector chip (chat header) | 32 px | circle |
| Agent chat header portrait (when a session has messages) | 64 px | rounded square |
| Empty-state hero (no messages) | 160–256 px, `clamp(10rem, 30vh, 16rem)` | rounded square |
| Agent Profiles list row | 48 px | rounded square |
| Agent editor preview | 96 px | rounded square |

### Application — `desk.json` (the wiring manifest)

An application's manifest declares what the host must do to wire it up: the
service's start command and port, its tool descriptors (name, method, endpoint,
schema), the kit that grants them, any macro topics it supplies, and the team
its agents belong to (`team`: name, description, icon, color).

The host then ships **one generic provision command** that reads a manifest and
installs the wiring — it knows no application by name. The desk's wiring lives in
its repo: `desk.json` at the root, served at `GET /api/manifest`, carries the six
tool descriptors, the kit (`kit.name`, `kit.description`, `kit.builtin_tools`),
the desk's macro topic and the `team` block. `scripts/core/provision_app.py --app
<base URL>` reads it and installs the tool rows, the kit with its members and
grants, the macro topics, the team (find-or-create the agent-typed collection by
name, add the resolved `--agents`) and the kit attachment, idempotently.

**What it installs, it records.** `data/provisioned/<application-key>.json` names the tools,
the kit, the macro topics (with their sets), the skills, the team and the agents. The record
unions across re-provisions, so a name the application later stops declaring stays in it.
**`--remove`** reads the record — not the manifest — and deletes exactly those rows: the http
tool rows with their member rows and grants, the kit collection with its agent attachments,
the macro topics and their sets, the desk skills each workspace's `.desk-skills.json` record
owns, and the named agents' team membership. A builtin tool, a collection or a skill the
record never named survives; the team collection itself is kept (it may hold members the user
added). With no record (a wiring installed before records existed) `--remove` falls back to
what the manifest declares now. Removal is idempotent, and `--agents` narrows the skills and
team half to those agents.

## Identity at the boundary — the staff roster

An application's records must outlive the agents that work for it: a filing, a
source-policy note, a byline keeps naming its reporter after the character is
uninstalled. The records therefore never reference a host id (Cogitate's agent
id is per-install and reusable) and never hold a bare typed string — the byline
resolves to a **roster record** the application owns.

**The staff record** (in the application's DB):

| Field | Meaning |
|---|---|
| `staff_id` | minted by the application; stable, never reused |
| `handle` | the workspace key (`bob`) — also the display byline |
| `name`, `bio`, `face` | the public card: short bio, optional face (copied from the package at install) |
| `kind` | `agent` or `desk` — the desk's own bylines (an operator note, `desk-check`) are records too |
| `status` | `active` or `departed` |
| `joined_at`, `departed_at` | dates of the card |
| `source` | where the card was last claimed from — the repo URL or path, or `desk` for a seeded card (provenance, never part of the claim key) |

**The identity is minted, not carried — like an employee ID, not a social
security number.** The package declares only its `handle`. On install the host
claims a staff record from the application (`POST /api/staff` with handle, name,
bio, face, kind, source) and is returned the `staff_id`; the host stores it in the
agent's workspace as its credential to the desk. **The claim is keyed on the handle
— one card per handle**: a claim finds the handle's card (an active card first, then
the oldest) and refreshes its public fields (name, bio, face, kind, source), so
reinstalling from any source — a repo URL, a clone path — re-claims
the same record and history does not split. The desk seeds the handle cards (`bob`,
`lois`, `larry`, `desk-check`, source `desk`), so the first install refreshes the
seeded card rather than minting a second one. **A package never carries a durable
id**: a fork would carry it too and could file as the original.

**Departure is a status change, never a delete.** Uninstall notifies the
application (best-effort) that the `staff_id` has departed; the record stays, the
filings still resolve, and the byline remains readable with its bio. A reinstall
re-claims the record and the card goes back to `active`.

**The byline must name a card.** A filing and a source-policy note carry a `byline` that
resolves to a roster card — a `handle` (case-insensitive; an active card first, then the
oldest) or an active card's full `name`. The application stores the card's `handle` as
the byline and links its `staff_id`; a `byline` that names no card is refused (422, the
error lists the active handles), and an explicit `staff_id` must be the card the byline
names. So no record the desk keeps holds a bare typed string: a record's byline is
always something a reader can follow to a card. Legacy rows filed before the roster keep
`staff_id` null and show the bare byline.

**What the roster never holds:** the reporter's lens — its source list and beats
stay personal, in the workspace, never centralized. The roster is public card
data only.

## Install and uninstall — the host transaction

`install(source) → outcome`, where `source` is a git URL with a tag or commit, or a
local directory (`open_source` reads a directory in place and clones a URL; a tarball is
extracted first — no tarball source is read):

1. Fetch to a temp directory; verify the checksum when the source carries one.
2. Read and validate the manifest — format version, `requires`, kit names.
   A missing host requirement is a refusal with a reason, never a partial install.
3. Resolve kits and skills **by name** against what the host has.
4. Create the agent row through the repository seam and scaffold the workspace.
5. Write the defaults the manifest owns; record provenance in
   `workspace/package.lock.json`: source URL, tag/commit, sha256, the list of
   package-owned files.
6. Claim the staff record from the application named in the manifest and store
   the returned credential in the workspace (the agent's press pass).
7. Report the outcome — `created`, `present`, or `rejected` with the reason; a
   `created` install also reports the model it chose (`service`) and the
   `alternatives` it considered (see *The model a package needs* below).

**Uninstall** reverses the host's part and only the host's part: notify the
application that the staff record has departed, **archive the workspace keyed by
`staff_id`** (never trash it — the notes, sources, beats and macro sets are the
reporter's career record), delete the row, and write an `uninstalled:<key>`
marker — the same marker mechanism the shipped-agent seed uses — so a later boot
does not resurrect the character. A reinstall that re-claims the same staff record
reattaches the archive. The application's records are untouched: filings are
append-only, the roster row remains (`departed`), and a byline keeps naming
whoever wrote it.

**Upgrade** replaces only the files `package.lock.json` lists as package-owned.
Runtime state is never in that list.

### The built contract — facts and pitfalls (do not re-derive)

- **The code:** `domain/agents/package_install.py` (`install_package`,
  `uninstall_package`, `upgrade_package`, each returning an outcome dataclass with
  `.to_dict()`); the command is `scripts/core/install_agent.py`
  (`install <source> [--ref] [--app]`, `uninstall <key>`, `upgrade <key> [--source] [--ref]`);
  tests are `backend/tests/unit/test_package_install.py` (a fake desk on an httpx
  `MockTransport` — `make_desk_client` is the seam).
- **The application's address is derived, never stored in a package:** `requires.kits`
  names the kit; the kit's declarative (HTTP) tool rows carry the origin
  (`http://127.0.0.1:8787`). `--app <base URL>` overrides. Several origins or none (while
  `requires.desk` is set) is a refusal naming the reason; the manifest at
  `/api/manifest` is then read for `application.version` against `requires.desk`.
- **Ordering matters for a clean refusal:** `requires.kits` → application address and
  version → chat service (new rows only) → staff claim → row → workspace → lockfile.
  A refused claim leaves nothing; a refused chat service leaves no card at the desk.
- **Adoption is as-is.** An existing row found by workspace key or (case-folded) name —
  or by the `package` key recorded in a lockfile — is adopted: its own configuration
  (prompt, skills, sampling, budget) is NEVER rewritten; only a missing field is filled
  from the package. The workspace key is kept (`Lois` → `reporter-probe`). The package-owned
  workspace files are written and the lockfile records them.
- **Package-owned files** in the workspace: `persona.md`, `macros/*.json` (all), and the
  pinned `skills/**` the package ships. Runtime state (`state.json`, beats, grown skills,
  reports) is never in `owned_files`. Upgrade deletes previously owned files the new
  package no longer ships (containment-checked under the workspace).
- **A package's default beat sheets are starters, not owned files.** `news-beats/*.md` in the
  package are copied into `agents/<key>/news-beats/` at install (and upgrade) when the file is
  ABSENT — never overwritten (a sheet the reporter edited, or wrote, is the runtime beat), never
  in `owned_files`, never deleted by an upgrade that drops the starter. The lockfile's
  `starters` map records them (path -> sha256 as copied) so the career import knows an
  untouched starter is still the package's, not a career. The package's sheets are the working
  out-of-the-gate example; the beat is the reporter's.
- **The lockfile** (`workspace/package.lock.json`): `package {key, name}`, `source`, `ref`,
  `commit`, `sha256` (over the sorted relative path + bytes of the package folder, `.git/`
  excluded), `workspace_key`, `owned_files`, `installed_at`, and `upgraded_at` after an
  upgrade. `starters` maps each default beat sheet the install copied (relative path ->
  sha256 as copied) — the career import's freshness test ignores a `news-beats/` file that
  still matches its recorded starter hash; an edited or added sheet is the reporter's. The staff credential is separate (`workspace/staff.json`: `staff_id`, `handle`,
  `name`, `source`, `application`, `base_url`, `claimed_at`) — it is what uninstall uses to
  find the desk and the archive.
- **An upgrade whose content is already installed rewrites no file, but it does record
  where the files came from.** When the package digest equals the lockfile's `sha256`, the
  outcome is `present` (`already at <ref|commit>`) and no package-owned file is touched;
  the lockfile's `source` / `ref` / `commit` are written when the resolved value differs
  (a tag cut after the install, or a `--source` naming the same bytes). So
  `upgrade <key> --ref v1.0.0` on the installed commit reports `present — recorded ref`
  and leaves `ref: v1.0.0`; a repeat run writes nothing. `upgraded_at` is set only by a
  real file upgrade.
- **Uninstall** archives `agents/<workspace_key>/` to `Paths.agent_archive_dir /
  staff-<staff_id>/` (a free-name suffix if one exists — never clobbered), posts the
  departure notice (best-effort), deletes the row through the repository's hard delete
  (the purge inventory), writes `uninstalled:<key>` in `system_flags`. A reinstall that
  re-claims the same `staff_id` copies the archive back BEFORE the package defaults are
  reapplied, so runtime state wins over a fresh scaffold; the marker is cleared. Cognitive
  memory rides the workspace (keyed by the handle — see *Memory identity* below), so the
  archive carries it too.
- **⚠️ A manifest-provisioned kit may carry grants without member rows.** `ensure_kit`
  (in `shipped.py`, shared by the seed and the installer) checks
  `tool_collection_permissions` and `collection_items` SEPARATELY; reading only the member
  list re-inserted an existing grant and crashed a live adoption on UNIQUE
  `(tool_id, collection_id)`.
- **The seeded desk roster cards are the handle's cards.** The desk seeds `bob`, `lois`,
  `larry` and `desk-check` with `source: "desk"`; the first package install claims (refreshes)
  the seeded card with the package's name, bio and face. Seeding adds a card only when the
  roster has no card for that handle — never a duplicate, never reactivating a departed one.
- **New-row installs** pass the package key as the workspace key through
  `DiskAgentRepository.create_agent` (a `workspace_key` in the create payload is honoured
  when free; every other caller still mints one from the name).
- **The canonical source.** `open_source` records the canonical source: a git checkout's
  origin URL (`canonical_source`: https, lowercase host and path, no `.git`) — else the
  absolute path for a plain directory. The lockfile `source` and the staff claim both use
  it, so a local clone and its GitHub URL name the SAME source (the desk folds case too).
- **The desk resolves a local git worktree to its origin URL.** `cogitate-news/app/db.py`
  `canonical_source` reads `.git/config` (a worktree's `.git` file pointer is followed, parents
  walked) and folds the origin the way the host folds a URL — scp/ssh/git become https, host and
  path lowercase, no `.git`; a plain directory or a repo with no `origin` remote keeps the plain
  fold. A path an older host sends and its repository URL therefore name ONE card.
- **A database from the source-keyed era** may carry duplicate cards for one handle (one per
  source string); they stay as `departed` records, and the old table-level
  `UNIQUE (source, handle)` is dropped by a one-time table rebuild on boot
  (`cogitate-news/app/db.py` `_migrate_staff_handle_key`).
- **The lockfile `package` block** carries `key`, `name`, `id`, `parent_id`.
- **The archive card** (`archive.json` inside each archived workspace): `id`, `parent_id`,
  `handle`, `staff_id`, `source`, `archived_at`. A reinstall looks for its archive in this
  order: the claimed staff record's own (`agent-archive/staff-<id>/`), then any archive
  whose `archive.json` carries the package's `id` — a same-source match attaches; a
  match from a different source is a FORK as far as the host can tell: logged and not
  attached unless `--adopt-archive` is passed (flagged, never silent). The archive card is
  removed from the workspace once reattached.
- **The identity rules** (`parse_identity`): `id` is required in 1.1 and 1.2 (a 1.0 package
  has none); ids are 6–64 chars of letters/digits/hyphens; a zeros-only placeholder is
  refused; `parent_id` may not equal `id`. Mint with `mint_package_id()` (a UUID).

**The personal space.** Uninstall archives the workspace
keyed by `staff_id` — never trash — and a reinstall that re-claims the same staff
record reattaches the archive.

**Memory identity.** Memory is keyed by the agent's **handle**
(`workspace_key`), never the numeric agent id (a reinstall mints a new id). The per-agent DB
`agents/<handle>/cognitive_memory.db` lives inside the folder
the archive carries, so its rows drop the agent identity entirely: `session:<sid>`, `facts`,
`summary:<sid>`. The shared `data/cognitive_memory.db` uses
`agent:<handle>:<sid|facts|summary:sid>`. `AgentDescriptor.folder` delivers the handle (every
chat path sets it — `chat/router.py` ×3, `agent_chat/router.py`, the cognitive-memory router
clears); a descriptor without a folder keeps the legacy `agent_<id>:` namespace.
- **Migrations (one-way, idempotent):** a per-agent DB renames its `agent_<digits>:` rows when
  opened (`KVStoreMemoryManager._init_db` → `_migrate_legacy_keys`: `facts` → `facts`,
  `summary:*` → itself, else `session:<rest>`); the shared store renames `agent_<id>:` →
  `agent:<handle>:` at boot (`migrate_shared_memory_keys` with the live `id → workspace_key`
  map, called from the app lifespan). A target that already exists wins. `purge` deletes both
  the handle namespace and the legacy id prefix from the shared store.
- `clear_agent` in a per-agent DB clears the whole table (the file is the agent's); in the
  shared store it clears only that handle's namespace.

An export/import career bundle (workspace + memory) makes the record portable and
backup-able.

**The career bundle.** `domain/agents/career_bundle.py` —
`export_career(db, key, out_path)` / `import_career(db, bundle, *, key=None, force=False)`;
CLI `install_agent.py export <key> --out <file>.tar.gz` and `import <file> [--key] [--force]`.
The tar holds `bundle.json` (kind `career-bundle`, format 1.0: `package {key, id, parent_id}`,
`handle`, `staff_id`, `source`, `exported_at`, `files [{path, sha256, size}]`) plus the
workspace's career files at their relative paths.
- **IN:** `state.json`, beats, reports, assignments, issues, `macro-selection.json`, own macro
  sets / grown skills, any other file in the workspace, and `cognitive_memory.db` (a sqlite
  backup snapshot).
- **OUT:** the package-owned files (lockfile `owned_files`), `package.lock.json`, `staff.json`,
  `archive.json`, the derived `agent.json`, sqlite sidecars.
- **Import rules:** the target is the installed agent whose lockfile carries the manifest
  package `id` (or an explicit `--key`; a key whose package id differs is refused); refuses
  when the workspace already holds a career unless `--force` (state facts/sources, memory
  rows, career dirs, `macro-selection.json`, own macros/grown skills); verifies every
  checksum/size and refuses a member that escapes the workspace; restores the files and
  replaces `cognitive_memory.db` (dropping stale `-wal`/`-shm`). Export requires a lockfile
  (package-installed agents only).

## The model a package needs — the match, the override, the POST

There is no universal score for a model's cognitive capability, so a package does not name a
provider or a model. It declares the **need**; the host **matches** the need against the
offers this installation can dial, and a **POST** (the agent self-test) proves the matched
model does what the need says.

### The need — `requires.model` (format 1.2)

| field | meaning | the host fact it is checked against |
|---|---|---|
| `tools` (required, bool) | must emit well-formed tool calls | `provider_model_cache.function_calling`, or `tools` in the row's `supported_parameters` |
| `context` (optional, tokens) | the tool schemas plus state have to fit | the resolved context window (`model_window.resolve_model_window`) |
| `thinking` (optional, level) | a **ceiling** — the most thinking the agent tolerates; `none` = thinking off | the resolved thinking signal (`resolve_model_thinking`: the provider's claim, then the curated row) |
| `stream`, `modality` (optional) | what the turn path needs | `provider_model_cache.modality` |

`context` is a positive token count; `thinking` is one of the app's thinking levels (`none` <
`low` < `medium` < `high` < `mandatory`); `modality` is `text`. An unknown key is refused by
name (the shape is the guard). A `.gguf` / path model name compares by its stem.

### The match — the first offer that meets the need

`match_agent_model(db, requirement)` (`domain/providers/agent_model_match.py`) walks the
active `setup_picks` in `sort_order` and returns the FIRST offer that is **dialable** and not
**failed by a fact**:

- **dialable:** the provider row exists, is active, `_is_dialable` (a key for a keyed
  provider, or a local-class row), and the offer names a model — a `local` offer names a
  server and no model, so it is skipped;
- **a fact that FAILS excludes** the offer: tool calling false, a context window below the
  need, thinking over the ceiling, a modality that does not carry the need;
- **a MISSING fact never excludes** — the facts are the provider's own claims or stored
  defaults, and the POST is the arbiter.

It returns `service = (provider, model)`, the qualifying `alternatives` in offer order, every
offer with its verdict and reason, and — when nothing matches — the reason naming each
offer's exclusion.

### The install chooses — `_choose_service`

`package_install._install` resolves a NEW row's chat service in this order:

1. **`--provider X --model Y`** (both required together): `service_override` validates the
   model against the provider's **registered** lists — `provider_model_cache` ∪ active
   `curated_models` — and refuses a provider with no models yet ("sync its model list
   first");
2. **the package's `requires.model` match**;
3. **the legacy answer** for a package with no requirement: the `chat` capability's service.

A refusal rejects BEFORE any claim — no staff card, no row, no workspace. The outcome carries
`service {provider, model, source}` (`override` · `matched` · `capability`) and
`alternatives`; a no-match refusal reads "no model meets the package's model need — …" with
the per-offer reasons.

**The decision is announced in the app.** The CLI builds `install_notice(outcome)` and POSTs
it to `POST /api/v1/notifications/announce` — `kind: agent-install`, success for a created
install, warning for a refusal, the message naming the model and what decided it
("matched the package's model need" / "override" / the reason). The endpoint publishes on the
real bus: every open tab toasts it and the Message Center records the row. A backend that is
not answering prints a stderr note and the install still succeeds.
`POST /api/v1/notifications/test` stays the test affordance.

### The POST — the agent self-test

`domain/providers/model_self_test.py`. The `tools` suite runs over the **agent's own kit** —
the tool surface it was granted — because "can call a tool" is not the same as "can hold the
tools this agent was granted". Four probes against one (provider row, model):

| probe | asks |
|---|---|
| `call_emitted` | a tool-worthy request is answered with a well-formed call for an offered tool |
| `no_spurious_call` | a plain question is answered in text, no tool touched |
| `call_to_answer` | call → tool result → an answer that carries the result back |
| `right_tool` | with ≥ 2 tools offered, the ONE named tool is called |

The tool-schema prompt cost is measured (`account_prompt`) and reported beside the verdict. A
kit with one tool marks `right_tool` not applicable (never a fail); a kit with no tools is an
error, not a pass.

- **The cache** `model_self_tests` — one row per (provider row, model, suite version), shared
  by every agent on that model. The suite version (`SUITE_TOOLS`, currently `tools/2`) is part
  of the key: change a probe and bump it, so a changed suite never serves an old verdict. A
  hit is re-used unless `--fresh`.
- **The verdict on the agent** — `agents.self_test` (JSON): passed, suite, provider, model,
  the failing probe's text, error, prompt tokens, tested_at, and every probe's detail; exposed
  read-only on the agent response. The failure keeps its evidence, not only a boolean.
- **The CLI:** `scripts/core/install_agent.py self-test <key> [--fresh]` — one JSON object on
  stdout (`status`: `passed` | `failed` | `error`), exit 0 only when passed.
- **The call seam** — `litellm_probe_call(provider, model)`: the route from `litellm_route`,
  the key from the secrets store with the settings fallback, the keyless-local placeholder
  only for a local-class row. A call that raises is an `error` verdict, recorded.

Pitfalls measured on a live suite:

- **A probe's wording is part of the measurement.** "Do not answer in text" left a model
  answering nothing after the tool result; the readback probe now asks a plain question after
  the tool message, and its failure text names a repeat tool call or an empty answer.
- **A thinking model spends the probe budget thinking first** — a low cap returns an empty
  answer with `finish_reason: length`. `PROBE_MAX_TOKENS` leaves room for a short sentence
  after it.
- **The probes are paid calls on a cloud row** — one suite is four calls and the cache is why
  N agents on one model pay once. A live suite over a 33-tool kit measures ~6.1k prompt
  tokens.

## Which install system fits which layer

The unit of packaging decides the installer:

- **System (Cogitate):** Python code with dependencies — `uv` for the install,
  the release tarball + `.sha256` for the artifact. This is what it does today;
  nothing changes.
- **Application:** its own repo and `uv` project, run as a standalone service;
  same release-tarball pattern when it needs a downloadable artifact.
- **Agent package:** data, not code. The git **tag** is the version; the
  tarball + `.sha256` is the installable asset; the host's install command is
  the installer. **Not pip, not uv, not npm** — they resolve dependencies for
  code, and an agent package has none: the host owns the runtime, the service is
  the install's answer, and kits are resolved by name from the host's own
  surface.
- **Exa** drives the same install command through a JSON contract
  (`install(source) → outcome`). The contract is what we commit to; the
  transport underneath can change without Exa knowing.
