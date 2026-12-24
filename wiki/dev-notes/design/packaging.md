---
title: Packaging and Ownership — system, application, agent
type: atlas-devnote
category: design
order: 6
confidence: low
created: 2026-12-23
updated: 2026-12-24
tags: [type/dev-notes, domain/design, domain/agents, status/active]
---

# Packaging and Ownership — system, application, agent

> **Status: the staff roster, the desk manifest, the agent package format and the installer are live.**
> The desk app carries the `staff` table, `POST /api/staff` (claim, idempotent
> on `(source, handle)`), `POST /api/staff/{id}/depart`, `GET /api/staff`, the
> nullable `filings.staff_id` and the seeded cards for `bob`, `lois` and
> `desk-check`. Its wiring (`desk.json`, served at `GET /api/manifest`) carries the
> six tool descriptors, the News Desk kit and the desk macro topic, and the host
> ships one generic provision command (`scripts/core/provision_app.py`) that reads a
> manifest and installs it. The package format's `requires` block is validated by
> `read_package` (`domain/agents/shipped.py`, `domain/agents/package_format.py`), the two
> character repos `cogitate-newshound-bob` / `-lois` exist with the repo layout, Cogitate
> ships Chester only (`backend/templates/agents/chester/`), and the desk carries its
> character catalog (`agents/index.json`, served at `GET /api/agents`). **The installer is
> `domain/agents/package_install.py`** — install / uninstall / upgrade, `package.lock.json`,
> the staff credential `staff.json`, the archive at `agent-archive/staff-<id>/` and the
> `uninstalled:<key>` marker — driven by `scripts/core/install_agent.py` (one JSON object on
> stdout, the contract Exa drives). Bob and Lois are adopted on the live install (their
> existing rows; workspace keys `bob` and `reporter-probe`).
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

### Agent package — `package.json` (format_version 1.1)

The format already exists in `backend/templates/agents/<key>/package.json`; a
downloaded package uses the same file, plus a `requires` block:

- identity: `key` (the workspace key and byline), `name`, `description`, `tags`
- **the two ids (format 1.1):** `id` — the **registration number** minted once in the
  character's repo (a UUID; required in 1.1, optional in 1.0); `parent_id` — the
  **paternal id**, the registration number of the character this one was cloned from
  (optional; absent means no parent — never a zeros sentinel; may not equal `id`). Both
  are LINEAGE, never authority: the host uses `id` to recognise the character (reinstall,
  archive lookup, fork flagging); the desk's identity stays its minted `staff_id`, claimed
  on `(source, handle)` — a fork keeping the id still gets its own card.
- character: `persona` (path), `face` (image), `parameters`, `llm_spec`,
  `execution_mode`
- surface: `skills` (names from the shared library), `kits` — **by name, never
  an id**
- `requires`: `host` (the package format contract — the same number as `format_version`,
  matched against the formats the host supports: 1.0 and 1.1), `desk` (the minimum application
  version, `">=0.5.0"` or a bare `"0.5.0"`), and any kit names the install must find
  (`kits`). A missing or mismatched host, a non-minimum desk requirement and a non-list
  `kits` are refused with a reason when the package is read.

**Never in a package:** an agent id, a service/provider/model, memory, state,
filed news, tool definitions the system ships.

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

### Application — `desk.json` (the wiring manifest)

An application's manifest declares what the host must do to wire it up: the
service's start command and port, its tool descriptors (name, method, endpoint,
schema), the kit that grants them, and any macro topics it supplies.

The host then ships **one generic provision command** that reads a manifest and
installs the wiring — it knows no application by name. The desk's wiring lives in
its repo: `desk.json` at the root, served at `GET /api/manifest`, carries the six
tool descriptors, the kit (`kit.name`, `kit.description`, `kit.builtin_tools`) and
the desk's macro topic. `scripts/core/provision_app.py --app <base URL>` reads it
and installs the tool rows, the kit with its members and grants, the macro topics
and the kit attachment, idempotently.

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
| `source` | the package repo it was claimed from |

**The identity is minted, not carried — like an employee ID, not a social
security number.** The package declares only its `handle`. On install the host
claims a staff record from the application (`POST /api/staff` with handle, name,
bio, source) and is returned the `staff_id`; the host stores it in the agent's
workspace as its credential to the desk. The claim is idempotent on
`(source, handle)`: reinstalling the same package at the same source re-claims
the same record, so history does not split. A different source claiming the same
handle gets its own record — no hijack. **A package never carries a durable id**:
a fork would carry it too and could file as the original.

**Departure is a status change, never a delete.** Uninstall notifies the
application (best-effort) that the `staff_id` has departed; the record stays, the
filings still resolve, and the byline remains readable with its bio. A reinstall
re-claims the record and the card goes back to `active`.

**What the roster never holds:** the reporter's lens — its source list and beats
stay personal, in the workspace, never centralized. The roster is public card
data only.

## Install and uninstall — the host transaction

`install(source) → outcome`, where `source` is a git URL with a tag or commit,
a tarball path or URL, or a local directory:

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
7. Report the outcome — `created`, `present`, or `rejected` with the reason.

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
- **The lockfile** (`workspace/package.lock.json`): `package {key, name}`, `source`, `ref`,
  `commit`, `sha256` (over the sorted relative path + bytes of the package folder, `.git/`
  excluded), `workspace_key`, `owned_files`, `installed_at`, and `upgraded_at` after an
  upgrade. The staff credential is separate (`workspace/staff.json`: `staff_id`, `handle`,
  `name`, `source`, `application`, `base_url`, `claimed_at`) — it is what uninstall uses to
  find the desk and the archive.
- **Uninstall** archives `agents/<workspace_key>/` to `Paths.agent_archive_dir /
  staff-<staff_id>/` (a free-name suffix if one exists — never clobbered), posts the
  departure notice (best-effort), deletes the row through the repository's hard delete
  (the purge inventory), writes `uninstalled:<key>` in `system_flags`. A reinstall that
  re-claims the same `staff_id` copies the archive back BEFORE the package defaults are
  reapplied, so runtime state wins over a fresh scaffold; the marker is cleared.
  Cognitive memory keyed by the numeric agent id is NOT restored by a reinstall — P5 owns
  the per-agent memory keying.
- **⚠️ A manifest-provisioned kit may carry grants without member rows.** `ensure_kit`
  (in `shipped.py`, shared by the seed and the installer) checks
  `tool_collection_permissions` and `collection_items` SEPARATELY; reading only the member
  list re-inserted an existing grant and crashed a live adoption on UNIQUE
  `(tool_id, collection_id)`.
- **⚠️ The seeded desk roster is not the package's card.** The desk's seeded `bob` / `lois`
  cards have `source: "desk"`; a package claims with its own source (the repo path/URL), so
  the first install creates its own staff card next to the seeded one (the design's
  "different source, no hijack").
- **New-row installs** pass the package key as the workspace key through
  `DiskAgentRepository.create_agent` (a `workspace_key` in the create payload is honoured
  when free; every other caller still mints one from the name).
- **The canonical source.** `open_source` records the canonical source: a git checkout's
  origin URL (`canonical_source`: https, lowercase host and path, no `.git`) — else the
  absolute path for a plain directory. The lockfile `source` and the staff claim both use
  it, so a local clone and its GitHub URL name the SAME source (the desk folds case too).
- **The desk's own canonicalisation is narrower (a live seam).** The desk lowercase/trims a
  source but does not resolve a local git clone to its origin URL the way the host does. A
  staff card whose `source` is a local path (claimed by an older host) is a different source to
  the host's URL: the claim is keyed `(source, handle)`, so a reinstall mints a NEW card and
  the archive reattaches only by registration id (absent on a pre-1.1 lockfile). Remedy: rewrite
  the card's `source` to the canonical URL, then `upgrade` (lockfile gains `id` + URL source)
  before uninstall/reinstall. Check any card claimed before the host canonicalised its source.
- **The lockfile `package` block** carries `key`, `name`, `id`, `parent_id`.
- **The archive card** (`archive.json` inside each archived workspace): `id`, `parent_id`,
  `handle`, `staff_id`, `source`, `archived_at`. A reinstall looks for its archive in this
  order: the claimed staff record's own (`agent-archive/staff-<id>/`), then any archive
  whose `archive.json` carries the package's `id` — a same-source match attaches; a
  match from a different source is a FORK as far as the host can tell: logged and not
  attached unless `--adopt-archive` is passed (flagged, never silent). The archive card is
  removed from the workspace once reattached.
- **Format 1.1 identity rules** (`parse_identity`): `id` is required in 1.1 (a 1.0 package
  has none); ids are 6–64 chars of letters/digits/hyphens; a zeros-only placeholder is
  refused; `parent_id` may not equal `id`. Mint with `mint_package_id()` (a UUID).

**The personal space (D-P2, ruled 2026-12-23).** Uninstall archives the workspace
keyed by `staff_id` — never trash — and a reinstall that re-claims the same staff
record reattaches the archive.

**Memory identity (P5, built 2026-12-24).** Memory is keyed by the agent's **handle**
(`workspace_key`), never the numeric agent id (a reinstall mints a new id — 19 → 59 in the
P6 cycle). The per-agent DB `agents/<handle>/cognitive_memory.db` lives inside the folder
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

**The career bundle (P5, built 2026-12-24).** `domain/agents/career_bundle.py` —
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
- **Exa (later):** drives the same install command through a JSON contract
  (`install(source) → outcome`). The contract is what we commit to; the
  transport underneath can change without Exa knowing.

## The landing sequence

1. Move the desk's wiring descriptors into the `cogitate-news` repo as its
   manifest; leave the host with the generic provision command.
2. The staff roster in the desk: `staff` table, `POST /api/staff` (claim,
   idempotent on source + handle) and depart; seed rows for the bylines already
   filed (`bob`, `lois`, `desk-check`); filings gain a nullable `staff_id`.
3. Generalize the shipped-agent package format: `requires`, the repo layout,
   default macro sets.
4. Build `install` / `uninstall` / upgrade with `package.lock.json`, the staff
   claim, and the uninstall marker.
5. Run install and uninstall cycles against a live install — create, fill in
   some state, file a story, uninstall (the byline still resolves), confirm it
   stays removed, reinstall (the same staff record returns), confirm the package
   defaults return and runtime state is intact.
