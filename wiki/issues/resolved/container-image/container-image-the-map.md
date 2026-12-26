---
title: A container image for a new user to try — the map of the pieces, and the boundary it draws
type: issue
category: issues
order: 6
confidence: high
created: 2026-12-18
updated: 2026-12-25
tags: [type/issue, domain/packaging, domain/lifecycle]
---

# A container image for a new user to try — the map of the pieces, and the boundary it draws

**Status**: **LANDED — `7daac1a`, `046ec5c`, `283f470`** *(ruled 2026-12-18: A)*. The image is core-only: Hermes, the `edge-tts` CLI and the
whisper bridge all stay **outside**, reached through the seams the app already has; the tarball
install is the reference. In the repository; Hermes outside ([[issues/resolved/container-image/exa-without-hermes-inside|page 5]]);
**`edge-tts` left out** — "same as the tarball does for now … a post-install configuration".
**Found**: 2026-12-18, measuring the tree, the `serve` seam, the state-path locator, and the three
external runtime seams. Every line number below was re-measured this session.
**Where**: `cogitate.sh` (serve, release), `backend/app/core/config.py`,
`backend/app/domain/external_agent/`, `backend/app/domain/tts/`, `backend/app/domain/stt/`,
`frontend/vite.config.ts`, `.github/workflows/ci.yml`, `README.md`, `backend/Dockerfile`.

---

## What this page is

The **map** for the container-image arc — five pages, one decision each:

- **this page** — the boundary: what the image carries and what it points at.
- [[issues/resolved/container-image/one-port-what-serves-the-bundle]] — `serve` (vite preview) vs nginx behind one port.
- [[issues/resolved/container-image/where-the-container-keeps-its-state]] — one `/state` volume, and the re-rooting trap.
- [[issues/resolved/container-image/what-the-image-pins-and-how-it-publishes]] — base image, lockfiles, tag → GHCR.
- [[issues/resolved/container-image/exa-without-hermes-inside]] — the stdio bridge, and the two things that do not follow it.

## The short version

Cogitate is **two processes over SQLite files in its own tree** — uvicorn on `:8000` and `vite
preview` on `:5173` proxying `/api` and `/static` to it, on a port that is fixed because browser
state is origin-scoped. Three things the app can reach for are **not code**: the **Hermes** runtime
(Exa's `hermes acp` subprocess), the **`edge-tts` CLI** (the online keyless TTS provider), and the
**whisper bridge** (system `python3` + faster-whisper); a fourth is the user's own **LLM endpoint**.
The image's job is the app and its two toolchains. The ruling this page asks is the **boundary**:
the image carries the app, and **points at** the runtimes through seams that already exist — Exa
ships inactive and its door names the missing runtime, TTS ships off, and nothing needs to be
baked. GitHub is the other half of the picture: a **public** repo with CI (four test groups, lint and
types, the frontend build) and tags `v0.1.1..v0.1.5` whose **tarball + `.sha256`** come from
`./cogitate.sh release`; there is **no image build and no publish workflow**, and the one Dockerfile
in the tree describes a different app (`python:3.12`, `EXPOSE 5555`, `CMD ["python","main.py"]`
where `main.py` prints "Hello from cogitate!"). The proposed image takes the **same tag** as the
tarball and joins the release page beside it.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `cogitate.sh:46-47` (**source**) | default ports: backend `8000`, frontend `5173` | the launcher and `serve` |
| 2 | `cogitate.sh:517-542` (**source**) | `serve`'s two children: uvicorn (no `--reload`) and `npx vite preview --host 0.0.0.0 --strictPort` | the service unit, or a container |
| 3 | `cogitate.sh:649-743` (**source**) | `cmd_serve`: refuses on a live `.pids`/ports, production pinned (`:675`), boss loop, drain, SIGUSR1 relaunch, unasked child exit → failure | systemd / a container runtime |
| 4 | `frontend/vite.config.ts:41-55`, `86-92` (**source**) | `/api` (ws) and `/static` proxied to `http://localhost:8000`; the port is one and fixed because auth and stores are origin-scoped | the browser |
| 5 | `backend/app/domain/external_agent/services.py:142`, `565-568` (**source**) | `hermes acp` spawned as a **stdio** subprocess; `HERMES_HOME` set only when the command's basename is `hermes`/`hermes.exe` | Exa (opt-in, inactive by default) |
| 6 | `external_agent/activation.py:36`, `342-354` (**source**) | the install command, and the probe that answers "'hermes' is not on PATH" with that command as the fix | the Exa activation door |
| 7 | `backend/app/domain/tts/providers/edge_provider.py:21-25` (**source**) | `edge-tts` resolved at `~/.local/bin/edge-tts`, else `shutil.which` | the TTS capability `edge` |
| 8 | `.venv` (**measured**) | `import edge_tts` → **absent** — the CLI is a user-level install, not in `uv.lock` | — |
| 9 | `backend/app/domain/stt/providers/whisper_provider.py:5-12`, `31-38`, `45` (**source**) | shells out to the **system `python3`** running `backend/data/stt/transcribe.py` (faster-whisper in the user site); the script lives under the gitignored `backend/data/` | STT (opt-in) |
| 10 | `backend/app/domain/tts/config.py:43-56` (**source**) | TTS ships **off** (`"enabled": False`) — speech is an outbound third-party call, so no fresh install makes one | a fresh install |
| 11 | `.github/workflows/ci.yml:12-18`, `24-136` (**source**) | the **only** workflow: CI on `pull_request`, push to `main`, dispatch — 4 backend groups, ruff + mypy, frontend typecheck/lint/test/build | every PR |
| 12 | `backend/Dockerfile:1-24` (**source**, **measured**) | `python:3.12-slim`, `pip install .`, `EXPOSE 5555` (flower), `CMD ["python","main.py"]`; `main.py:1-2` prints "Hello from cogitate!" | **nothing** — no tracked file references it |
| 13 | `git ls-files` (**measured**) | **2462** tracked files; **1** Dockerfile (row 12); no compose, no `.dockerignore` | — |
| 14 | `cogitate.sh:1232-1293` (**source**) | `release`: version from `pyproject.toml:1253`, `git archive HEAD` → `dist/cogitate-<version>.tar.gz` (`:1273`) + `.sha256` (`:1277`); refuses a dirty tree (`:1244-1250`) and a README naming another file (`:1264-1267`) | the maintainer; no tracked upload script exists |
| 15 | `README.md:26-41`, `120-142` (**source**) | the new user's door today: tarball → `./cogitate.sh install && ./cogitate.sh start` → `http://localhost:5173` | a new user |
| 16 | GitHub API (**measured**) | repo **PUBLIC**; `main` = `b3f6c81` (tag `v0.1.5`), `dev` = `4b9a07a`; tags `v0.1.1..v0.1.5`; workflow files: `ci.yml` only | — |
| 17 | `backend/app/skills/loader.py:139` (**source**) | `meta.get("cogitate") or meta.get("hermes")` — the one other place the word appears; a metadata alias, not a runtime call | the skill loader |

**How far the defaults travel — checked, because a seam a caller overrides is not a seam.** The one
`hermes` consumer is the external-agent client (`services.py`); every non-Exa path in `backend/app`
was grepped for the word — the hits are the client, its activation probe, a skills-metadata alias
and a `.hermes` exclusion in the integrity scan (`domain/audit/integrity.py:325`). The same grep for
`edge-tts` finds only the TTS provider, its registry (`tts/registry.py:11`) and comments in
`cogitate.sh:269,521`. `cogitate.sh install` installs **neither** — a desktop install is as missing
these CLIs as a core image would be (`cogitate.sh:1459-1483` installs Node only).

## The map

**Figure key** — red: the defect · green: a closed seam or the recommendation · amber: the decision
point · navy: the pieces as they stand.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  REPO["GitHub repo (public)<br/>main ← dev"] -->|"PR · push main"| CI["ci.yml<br/>4 test groups · lint · frontend"]
  REPO -->|"tag v0.1.x"| TAG["release tag"]
  TAG --> TAR["tarball + sha256<br/>GitHub Releases"]
  TAG --> BUILD["image build — proposed<br/>node 22 + uv Python 3.14<br/>npm ci · uv sync --frozen"]
  BUILD --> IMG["ghcr.io/developer-pat/cogitate:0.1.x<br/>proposed"]
  TAR --> DOORS["a new user's two doors"]
  IMG --> DOORS
  BUILD --> SERVE["ENTRYPOINT ./cogitate.sh serve<br/>uvicorn :8000 · vite preview :5173<br/>one published port 5173"]
  SERVE --> STATE[("named volume /state<br/>cogitate.db · checkpoints.db<br/>data/ · agents/ · logs · .env")]
  SERVE -.->|"Exa command seam"| HERMES["Hermes runtime<br/>Exa included, inactive"]
  SERVE -.->|"PATH · optional CLI"| TTS["edge-tts CLI<br/>keyless TTS, off by default"]
  SERVE -.->|"provider URLs"| LLM["LLM endpoints<br/>host or remote"]
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  classDef new fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  class BUILD,IMG,SERVE,STATE good
  class HERMES,TTS,LLM choice
```
**Fig. 1 — the map: the GitHub interface, the container, the state, and what stays outside.**
Green: the proposed image and the seam it runs · amber: the three reaches the boundary decides ·
`backend/Dockerfile` (not drawn) is red — a Dockerfile for a different app.

## The boundary — what the image carries and what it points at

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  APP["the app in the image<br/>code · dist · .venv · node_modules"] --> S1["Hermes<br/>command field: hermes acp"]
  APP --> S2["edge-tts<br/>PATH binary: ~/.local/bin"]
  APP --> S3["whisper<br/>system python3 + script"]
  APP --> S4["LLM endpoint<br/>provider row URL"]
  S1 --> H["a runtime elsewhere<br/>or a missing door"]
  S2 --> T["a missing voice<br/>or one baked CLI"]
  S3 --> W["a missing ear<br/>no desktop install has it either"]
  S4 --> L["host or remote<br/>--add-host host.docker.internal"]
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class APP good
  class S1,S2,S3,S4 choice
```
**Fig. 2 — the four reaches and the seam each already has.** Amber: every one is a seam the app
honours today — the boundary only chooses which side of the image the runtime sits on.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — core image, runtimes pointed at (recommended)"]
    direction LR
    A1["no Hermes, no edge-tts, no whisper<br/>TTS off · Exa inactive"] --> A2["each surface says what is missing<br/>as a desktop install does"]
  end
  A ~~~ B
  subgraph B["OPTION B — core image + the edge-tts CLI"]
    direction LR
    B1["pip install edge-tts in the image"] --> B2["one dependency outside uv.lock"]
  end
  A ~~~ C
  subgraph C["OPTION C — core image + Hermes"]
    direction LR
    C1["a second runtime in the image"] --> C2["version skew · hermes update inside"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
```
**Fig. 3 — the boundary options, A recommended; C is the option already declined.**

| | A — core, pointed at | B — core + edge-tts | C — core + Hermes |
|---|---|---|---|
| what it removes | nothing from the image | the TTS missing-voice on a fresh image | the Exa missing-runtime on a fresh image |
| where it breaks down | speech/STT/Exa read "missing" until provisioned — same as the tarball install | the CLI is not in `uv.lock` (row 8); the lockfile is the contract | a second runtime, version skew, `hermes update` inside a container |
| agrees with earlier rulings | yes — Exa out; TTS off by default; keyless OOTB | partly — adds a package the lockfile does not own | no — the option the explore rejected |
| cost | the docs name the seams (page 5 for Exa) | one extra line in the image, one unpinned tool | the whole Hermes lifecycle |

**1. Core image; the three runtimes stay outside, reached through their existing seams (recommended)**
- **a.** **Hermes out** — settled; Exa ships included and inactive, and its activation door already
  says "'hermes' is not on PATH" with the install command as the fix (`activation.py:342-354`).
  Pointing it at a runtime elsewhere is [[issues/resolved/container-image/exa-without-hermes-inside|its own page]].
- **b.** **`edge-tts` CLI left out** — TTS ships off (`tts/config.py:52`), so a fresh image never
  calls out; turning it on without the CLI gives the same "voice unavailable" a desktop install
  without `edge-tts` gives (the installer never adds it either).
- **c.** **whisper left out** — the bridge is system `python3` 3.12 + faster-whisper + a script under
  the gitignored `backend/data/stt/`; no desktop install carries it by default.
- **d.** **LLM endpoints** are the user's: provider rows point at the host
  (`--add-host=host.docker.internal:host-gateway`), GPU documented, not required.

**2. Core image + the `edge-tts` CLI baked.**
- **a.** `pip install edge-tts` in the image — buys keyless TTS working out of the box *after* the
  user turns it on; costs a dependency outside `uv.lock` and an outbound call path the tarball
  install does not have pre-installed.

**3. Core image + Hermes baked** — declined; a second runtime, version skew, `hermes update`
inside a container.

**Recommendation: 1 (a–d).** It is the same posture as the tarball install — speech and Exa report
missing until a person provisions them — and it keeps every runtime on the seam it already has
instead of baking three runtimes into a "try it" image. Option 2 stays on the table for a later
"batteries" image if a keyless-voice image is ever asked for; it is not asked for now.

**RULED — A (a–d), 2026-12-18.** In the user's words: *"same as the tarball does for now we can leave
that for a post-install configuration."* The image carries the app only; `edge-tts` is left out (the
TTS capability reports the missing voice exactly as a tarball install without the CLI does), Hermes
stays out (page 5), whisper stays out, and LLM endpoints point at the host. **B** (the CLI baked) lost
to parity with the tarball install and to the lockfile; **C** stays declined.

## What is already settled (do not re-litigate)

- **Core yes, Exa no — and Hermes stays outside the image** (the pick of 2026-12-17; restated
  2026-12-18: "we are going to leave hermes outside for now"). Exa needs an ACP runtime the user
  brings; the wiring is documentation, not image content — [[issues/resolved/container-image/exa-without-hermes-inside|page 5]].
- **In this repository** — the user's ruling (2026-12-18): Dockerfile, `.dockerignore`, the
  entrypoint and the publish workflow live in Cogitate; not a fork, not a separate packaging repo.
- **Local models never bake in** — point providers at the host; GPU documented, not required.
- **The mode switch is meaningless inside a container** — production pinned (`serve`).
- **"Try it", not a replacement** for the desktop install.
- **Deliberately out of scope:** the Exa bridge's shape (page 5); whether the image is published
  (page 4); the stale `backend/Dockerfile`'s fate — it is deleted or replaced by the real build.

## Where the work would live if this is taken up

`Dockerfile`, `.dockerignore`, the state-seeding entrypoint, `.github/workflows/<image>.yml`,
`README.md` (a "Run it in a container" section beside the tarball door), and the stale
`backend/Dockerfile` removed in the same change. The as-is dev note — the container lifecycle
beside `wiki/dev-notes/lifecycle/service.md` — is written at implementation from these ruled pages.
