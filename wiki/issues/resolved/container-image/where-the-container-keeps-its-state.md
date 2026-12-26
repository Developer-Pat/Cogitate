---
title: Where the container keeps its state — one volume, a symlink farm, and the re-rooting trap in DATABASE_URL
type: issue
category: issues
order: 8
confidence: high
created: 2026-12-18
updated: 2026-12-25
tags: [type/issue, domain/packaging, domain/sqlite]
---

# Where the container keeps its state — one volume, a symlink farm, and the re-rooting trap in DATABASE_URL

**Status**: **LANDED — `7daac1a`** *(ruled 2026-12-18: A)*. One named volume at `/state`, seeded and wired by the
entrypoint: directory symlinks, file symlinks for the two root databases, `.env` created once from
`.env.example`. `DATABASE_URL` is not a state seam (`Paths.from_settings` re-roots 29 fields).
**Found**: 2026-12-18, reading `Paths` in `backend/app/core/config.py`, running `Paths.from_settings`
with a relocated database URL, and a scratch SQLite test of a symlinked database file. Every line
number and measurement below is from this session.
**Where**: `backend/app/core/config.py` (the `Paths` locator and `Settings`),
`backend/app/workflows/checkpointing/config.py`, `backend/app/domain/providers/services.py`,
`backend/app/domain/verification/store.py`,
`backend/app/services/cognitive_pipeline/trace_store.py`.

---

## The short version

The app keeps **all of its state inside its own tree**: two SQLite databases at the root
(`cogitate.db`, `checkpoints.db`, each with `-wal`/`-shm`), state directories (`data/`, `agents/`,
`backend/logs/`, `backend/data/`, `logs/`, `trash/`) and `.env`. In an image that tree is the image
layer, so the state needs a volume: **one named volume at `/state`**, with the entrypoint seeding it
on first boot and wire-linking the tree to it — directory symlinks for the directories, file
symlinks for the two root databases (SQLite follows a symlinked database and creates `-wal`/`-shm`
beside the target — measured), and `.env` created once from `.env.example`. The tempting shortcut —
point `DATABASE_URL` at `/state/cogitate.db` — is **not** a state seam: `Paths.from_settings` makes
the database's parent the installation root and re-roots **29** fields, including ten **tracked,
read-only shipped trees** (`wiki/`, `backend/alembic/`, `backend/templates/`, `skills/`, `assets/`
…), so an empty volume answers with a broken app.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `backend/app/core/config.py:36` (**source**) | `BASE_DIR = Path(__file__).resolve().parents[3]` — the app's root is its own source tree | every path below |
| 2 | `backend/app/core/config.py:81-158` (**source**) | the `Paths` locator: 30 declarations relative to `BASE_DIR` (state **and** shipped read-only dirs) | the whole backend |
| 3 | `backend/app/core/config.py:281` (**source**) | `env_file=str(BASE_DIR / ".env")` — configuration is read by path, so a symlinked `.env` works | `Settings` |
| 4 | `backend/app/core/config.py:370-371` (**source**) | defaults: `database_url` → `<root>/cogitate.db`, `documents_database_url` → `<root>/data/cogitate_docs_en.db` | the database layer |
| 5 | `backend/app/workflows/checkpointing/config.py:145-153` (**source**) | the workflow journal: `WORKFLOW_CHECKPOINT_DB`, else `<root>/checkpoints.db` (a plain `os.getenv`, no re-rooting) | LangGraph checkpointer |
| 6 | `backend/app/core/config.py:190-244` (**source**) | `Paths.from_settings`: **"THE ROOT FOLLOWS THE DATABASE"** — every field declared under `BASE_DIR` is re-rooted to the database's parent (`:235-244`) | — |
| 7 | `Paths.from_settings` (**measured**) | `Settings(database_url="sqlite+aiosqlite:////state/cogitate.db")` → **29** fields move to `/state/…`, **10** of them tracked read-only trees: `wiki_dir`, `alembic_dir`, `agent_seed_dir`, `macro_templates_dir`, `tests_dir`, `selftest_dir`, `skills_dir`, `macro_packs_dir`, `agent_images_dir`, `curated_sounds_dir` | — |
| 8 | scratch SQLite test (**measured**) | symlink `/t/app/a.db → /t/state/a.db`, `PRAGMA journal_mode=WAL`, one insert → `/t/state/` holds `a.db` `a.db-wal` `a.db-shm`; `/t/app/` holds only the symlink | SQLite's unix backend |
| 9 | host tree (**measured**) | root holds `cogitate.db`, `cogitate.db-wal`, `cogitate.db-shm`, `checkpoints.db`, `checkpoints.db-wal`, `checkpoints.db-shm`, `.env`; `data/` is **288 M** | — |
| 10 | `backend/app/domain/providers/services.py:23`, `69-79`, `106-113` (**source**) | `data/.encryption_key` — generated on first use in the **installation's** data dir (through `Paths.from_settings`); the log line says *keep the file with the database* | provider secrets |
| 11 | `backend/app/services/cognitive_pipeline/trace_store.py:60` (**source**) | `data/pipeline_traces.db` | pipeline traces |
| 12 | `backend/app/domain/verification/store.py:30`, `58-69` (**source**) | `data/verification_store.db` | the verification store |
| 13 | `backend/app/domain/agents/purge.py:203`; `domain/agents/repository.py:378`; `services/cognitive_pipeline/pipeline.py:309` (**source**) | `data/cognitive_memory.db` (the shared memory) and `agents/<key>/cognitive_memory.db` (per-agent) | memory |
| 14 | `backend/app/domain/stt/providers/whisper_provider.py:31-38` (**source**) | `backend/data/stt/transcribe.py` — the whisper bridge script lives under the **gitignored** `backend/data/`, i.e. per-machine, not in the image | STT (opt-in) |
| 15 | `backend/app/api/v1/chat/attachments_router.py:57` (**source**) | uploads land at `data/uploads/<session_id>` relative to the backend's cwd — i.e. `backend/data/uploads/` | chat attachments |
| 16 | `backend/app/core/config.py:99`, `139`, `141-142`, `131-137`, `146`, `152` (**source**) | `backend/data/piper`, `backend/data/backups`, `backend/logs/` + `access.log`, `trash/`, `.hermes/`, `.exa-workspace/` | piper voices · backups · logs · recoverable deletes · Exa (out of scope) |
| 17 | `backend/app/domain/providers/readiness.py:132`, `181`, `209`, `247` (**source**) | three counted readiness items — provider, chat model, agents — and `runtime` (Exa) **uncounted** | the Dashboard / Setup card |

**A first boot on an empty volume is the clean-room state** (quoted from the 2026-12-16 clean-room
install): keyless, the readiness report is `remaining: 3` — all three counted items unmet — with the
door links; the backend builds its schema inside `serve`'s 180 s cold-start window.

## Where the state is, and the one wiring that moves it

**Figure key** — red: the defect · green: a closed seam or the recommendation · amber: the decision
point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  subgraph TREE["the tree in the image"]
    direction LR
    D1["directories<br/>data/ · agents/<br/>backend/logs/ · backend/data/<br/>logs/ · trash/"]
    F1["root files<br/>cogitate.db(+wal/shm)<br/>checkpoints.db(+wal/shm) · .env"]
  end
  D1 -->|"symlink"| VOL[("named volume /state")]
  F1 -->|"symlink — SQLite follows it"| VOL
  VOL --> K["data/.encryption_key<br/>generated once, keep with the db"]
  ENV["DATABASE_URL=/state/cogitate.db"] -->|"re-roots 29 fields<br/>incl. 10 tracked trees"| BAD["wiki/ · alembic/ · templates/<br/>resolve to /state — empty"]
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class VOL,K good
  class BAD bad
  class ENV choice
```
**Fig. 1 — one volume, two kinds of wire, and the seam that is not one.** Green: the volume and the
key that must live with the database · red: what `DATABASE_URL` does to the shipped trees when
pointed at a directory that does not hold them · amber: the tempting override.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — one volume at /state (recommended)"]
    direction LR
    A1["entrypoint seeds /state on first boot"] --> A2["dirs symlinked · root db files symlinked<br/>.env created once from .env.example"]
  end
  A ~~~ B
  subgraph B["OPTION B — per-path mounts on the run line"]
    direction LR
    B1["volumes for data · agents · backend/logs"] --> B2["root db files need host bind mounts<br/>file must exist · owner matters"]
  end
  A ~~~ C
  subgraph C["OPTION C — DATABASE_URL points at the volume"]
    direction LR
    C1["one env var"] --> C2["re-roots 29 fields incl. 10 tracked trees<br/>an empty volume breaks the app"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
```
**Fig. 2 — the three shapes; A recommended, C is the trap (red).**

| | A — one volume + entrypoint | B — per-path mounts | C — DATABASE_URL re-roots |
|---|---|---|---|
| mounts in the run line | `-v cogitate:/state` | 5+ (dirs and files) | `-e DATABASE_URL=…` and a tree to hold the shipped dirs |
| where it breaks down | the entrypoint's wire list must be kept beside the `Paths` declarations (a new state path has to be added to the list) | a named volume covers a **directory**; the two root DBs would be bind mounts from a host directory whose files must pre-exist with the right owner; `-wal`/`-shm` then live beside the bound files | the app would look for `wiki/`, `backend/alembic/`, `backend/templates/agents/` inside `/state` — a fresh volume answers with missing migrations, no seed agents, no wiki |
| agrees with earlier rulings | yes — "one volume" (the explore); `WORKFLOW_CHECKPOINT_DB` stays a plain env knob | partly | no — `DATABASE_URL` exists for tests and the industrial fork (Postgres), not as a state-relocation switch |
| cost | one entrypoint script, one `VOLUME /state` | a long run line a new user can get wrong | a broken install that looks like a broken image |

**Recommendation: A — one named volume at `/state`, seeded and wired by the entrypoint.** The app
already resolves configuration by path (`.env`) and SQLite already follows a symlinked database
into the volume, so the entrypoint owns the whole wiring and the run line stays
`-v cogitate:/state`. **B wins only if** the user's `data/` and the database must live on different
devices; nobody is asking for that in a "try it" image.

**RULED — A (2026-12-18).** The user's words: the recommended options "all look good". One
`/state` volume, entrypoint-seeded; **B** (per-path mounts) and **C** (`DATABASE_URL` re-rooting)
are not built — C stays recorded as the trap it is (29 fields, 10 tracked trees).

**Where the entrypoint's wire list lives:** it mirrors the `Paths` declarations (`config.py:81-158`).
The ten tracked trees (`wiki/`, `backend/alembic/`, `backend/templates/`, `backend/tests/`,
`backend/selftest/`, `skills/`, `macros/`, `assets/agent-images/`, `assets/notification-sounds/`)
and the code (`backend/app/`, `backend/pyproject.toml`, `frontend/…`) stay in the image; only the
state list is wired. A test that boots the image twice and checks a written agent/setting survives
a container replace is the gate.

## What is already settled (do not re-litigate)

- **The state is files in the tree** — SQLite (WAL) at the root and under `data/` and `agents/`, no
  external database in the core (Postgres is the industrial fork's `DATABASE_URL`).
- **The encryption key lives beside the database** — `data/.encryption_key` is generated on first
  use and must travel with the volume; a lost key orphans every stored provider secret
  (`providers/services.py:106-113`).
- **`WORKFLOW_CHECKPOINT_DB` is a plain override** — its only reader is
  `checkpointing/config.py:152`; it is not part of the re-rooting rule.
- **Deliberately out of scope:** the Exa home (`.hermes/`, `.exa-workspace/`) — Exa is outside the
  core image (page 1) and the bridge is page 5; backups of the volume (a copied volume is the
  backup).

## Where the work would live if this is taken up

`docker/entrypoint.sh` (first-boot seed, symlinks, `.env`), `Dockerfile` (`VOLUME /state`),
`README.md` (the `-v cogitate:/state` run line, and one line on what a backup is). The gate is a
scripted two-run check: start, write a setting, remove the container, start again on the same
volume, read it back.
