---
title: What the image pins, and how a tag becomes an image — the GitHub interface, round two
type: issue
category: issues
order: 9
confidence: high
created: 2026-12-18
updated: 2026-12-25
tags: [type/issue, domain/packaging, domain/repository]
---

# What the image pins, and how a tag becomes an image — the GitHub interface, round two

**Status**: **LANDED — `7daac1a` (Dockerfile), `046ec5c` (workflow), shipped on release 0.1.6 (`9a0677e`)** *(ruled 2026-12-18: A, a–d)*. `node:22-slim` pinned by digest with uv installing
Python 3.14; a two-stage build (`npm ci` + `npm run build` → `uv sync --frozen`); the tag-triggered
workflow builds, smoke-checks `/api/v1/health`, then pushes `ghcr.io/developer-pat/cogitate:<version>`
+ `:latest` with `GITHUB_TOKEN`; the tag must equal the `pyproject.toml` version. Sequencing:
the first image ships on the next normal release tag.
**Found**: 2026-12-18, measuring the version/pin sources in the tree, the release command, the CI
workflow and the repository's present surface. Every line number below is from this session.
**Where**: `pyproject.toml`, `.python-version`, `uv.lock`, `frontend/package-lock.json`,
`cogitate.sh` (release, install), `frontend/vite.config.ts`, `.github/workflows/ci.yml`,
`README.md`, GitHub (visibility, tags, workflow files).

---

## The short version

The release today is **a tag plus a tarball**: `./cogitate.sh release` refuses a dirty tree, reads the
version from `pyproject.toml`, and archives `git archive HEAD` into `dist/cogitate-<version>.tar.gz`
with a `.sha256` — the **same version** the frontend bakes into its bundle and the backend reports.
An image from the same tag should be built with the pins the repository already keeps: **Python 3.14**
from `.python-version` as `uv` installs it, the Python deps from **`uv.lock`** (`uv sync --frozen` —
exactly what CI does), **Node 22** and the frontend deps from **`frontend/package-lock.json`**
(`npm ci`), and the one pin the repository has never had — the **base image** — pinned by digest.
One missing pin is the tag itself: nothing today checks that a release tag equals the `pyproject.toml`
version, and a publish workflow can. The publisher is a GitHub Actions workflow on a **tag push**:
build, smoke-check the app, push `ghcr.io/developer-pat/cogitate:<version>` (and `:latest`), with
the built-in `GITHUB_TOKEN`. GitHub then serves **two doors from one tag**: the tarball (existing)
and the image (new).

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `pyproject.toml:6` (**source**) | `requires-python = ">=3.14"` (`backend/pyproject.toml:6` is the member's own floor, `>=3.12`) | the resolver |
| 2 | `.python-version` (**measured**) | `3.14` — tracked; CI installs from it | CI, uv |
| 3 | `uv.lock`, `frontend/package-lock.json` (**measured**) | both tracked; the two lockfiles the repo ships | CI, `install` |
| 4 | `.github/workflows/ci.yml:42-46`, `87-91` (**source**) | CI installs Python with `uv python install` and deps with `uv sync --frozen` — the lockfile is the contract | every PR |
| 5 | `.github/workflows/ci.yml:110`, `114-116` (**source**) | CI pins `node-version: 22` and runs `npm ci` | every PR |
| 6 | `frontend/package.json:8` (**source**) | `engines.node >=22.12.0`; `cogitate.sh:1373` `NODE_MAJOR_MIN=22` (NodeSource `setup_22.x`, `:1375`) | the installer, CI |
| 7 | `cogitate.sh:1232-1293` (**source**) | `release`: dirty tree refused (`:1244-1250`), version read from `pyproject.toml` (`:1253`), README must name the tarball (`:1264-1267`), `git archive HEAD` (`:1273`) + `.sha256` (`:1277`) | the maintainer |
| 8 | `frontend/vite.config.ts:12-14` (**source**) | the bundle's `VITE_APP_VERSION` comes from the **root** `pyproject.toml` — one version, not three | the UI's version label |
| 9 | `backend/app/core/config.py:289` (**source**) | `app_version: str = "0.1.5"` in `Settings` — the backend's reported version (same string) | `GET /api/v1/system/status` |
| 10 | GitHub API (**measured**) | repo **PUBLIC**; tags `v0.1.1` … `v0.1.5`; `main` = `b3f6c81` = tag `v0.1.5`; `dev` = `4b9a07a`; workflow files: `ci.yml` **only** | — |
| 11 | `cogitate.sh release` output (**measured**) | `dist/cogitate-0.1.5.tar.gz` = **16.16 MB**; tracked tree = **30.2 MB** uncompressed over 2462 files | — |
| 12 | `du -sh` (**measured**) | `.venv` **722 M** · `frontend/node_modules` **740 M** · `frontend/dist` **40 M** | the image's layers |
| 13 | clean-room run, 2026-12-16 (**quoted**) | installed tree **~1.0 GB**; clean install **1 m 43 s**; apt needs only `curl`, `ca-certificates`, `fuser`, `iproute2`; **Node 22 is the only runtime apt package** the installer installs | a fresh box |
| 14 | `README.md:26-41`, `120-142` (**source**) | the tarball door: download, `sha256sum -c`, `tar xzf`, `./cogitate.sh install && ./cogitate.sh start` | a new user |
| 15 | `backend/Dockerfile:1-24` (**source**) | the tree's only Dockerfile: `python:3.12-slim`, `pip install .`, `EXPOSE 5555`, `CMD ["python","main.py"]` — describes a different app; nothing references it | — |
| 16 | `uv python list` (**measured**) | `uv 0.9.7`; `cpython-3.14.0-linux-x86_64-gnu` installed under `~/.local/share/uv/python/` — how the installer already supplies Python 3.14 (the README says so) | `uv sync` |

## The release pipeline today, and the second door

**Figure key** — red: the defect · green: a closed seam or the recommendation · amber: the decision
point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  T["tag v0.1.6<br/>pyproject version = the tag"] --> R["./cogitate.sh release<br/>git archive HEAD"]
  R --> TAR["tarball + sha256<br/>GitHub Releases"]
  T --> W["workflow on tag push — proposed<br/>build → smoke /api/v1/health → push"]
  W --> IMG["ghcr.io/developer-pat/cogitate:0.1.6<br/>+ :latest"]
  TAR --> D["two doors from one tag"]
  IMG --> D
  W -.->|"asserts tag == pyproject version"| T
  CI["ci.yml — PR · push main<br/>tests · lint · build"] -.->|"not a release gate today"| T
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class W,IMG good
  class TAR,T,D good
  class CI choice
```
**Fig. 1 — one tag, two artifacts.** Green: the producer that already exists (tarball) and the
proposed image workflow beside it · amber: CI today runs on PRs and `main`, not on the tag — the
image workflow is a release gate of its own.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — pinned multi-stage build + GHCR on tag (recommended)"]
    direction LR
    A1["node:22-slim by digest<br/>uv brings Python 3.14"] --> A2["npm ci · build · uv sync --frozen"] --> A3["tag push workflow → GHCR"]
  end
  A ~~~ B
  subgraph B["OPTION B — local build only"]
    direction LR
    B1["docker build ."] --> B2["no registry door<br/>a new user needs the repo"]
  end
  A ~~~ C
  subgraph C["OPTION C — publish :edge on every push to main"]
    direction LR
    C1["always fresh"] --> C2["not a release; second tag policy"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
```
**Fig. 2 — the options; A recommended.**

| | A — pinned build + GHCR on tag | B — local build only | C — `:edge` on every push |
|---|---|---|---|
| what it removes | the manual build; one command for a user (`docker run … ghcr.io/…`) | nothing to maintain in CI | the wait for a tag |
| where it breaks down | a Docker build on a runner (minutes) and a second artifact to keep in step with the tag | a new user needs the repo **and** Docker, and must know the build | `:edge` is never a release; every push becomes pullable with no label |
| agrees with earlier rulings | yes — in-repo, tag-driven release (`./cogitate.sh release` names the version from `pyproject.toml`); GHCR is the GitHub surface the repo already lives on | partly | no — the repo's release story is tags |
| cost | one workflow + one Dockerfile to maintain | nothing failing from the **tarball's** release path today | a second tag to explain |

**1. Pinned multi-stage Dockerfile + GitHub Actions publish on a tag to GHCR (recommended)**
- **a. Base image `node:22-slim`, pinned by digest**, with **uv installing Python 3.14** (from
  `.python-version`) — the installer's own shape: Node 22 + uv brings its own Python, so the image
  needs no `apt` step and no Python base. **When the Python-first shape wins:** `python:3.14-slim`
  + Node 22 copied from a `node:22-slim` stage (one runtime owns the base; costs copying node/npm
  and keeping `PATH` straight). **`ubuntu:24.04` + NodeSource + uv** is the tarball install's own
  path — biggest and slowest, no runtime gain.
- **b. Two stages.** `build`: `npm ci` + `npm run build` (the bundle). `runtime`: `uv sync --frozen`,
  the `.venv`, `node_modules`, the built `dist`, the tracked tree.
- **c. The workflow triggers on `push: tags: ['v*']`** — the existing tag shape — builds the image,
  runs a smoke check (`/api/v1/health` answers), and pushes `ghcr.io/developer-pat/cogitate:<version>`
  and `:latest` with `GITHUB_TOKEN`. It asserts the tag equals the `pyproject.toml` version and
  **refuses** on mismatch — the one pin the repo does not check today.
- **d. One copy of the answer.** No second version literal: the tag, the tarball, the image tag and
  the UI's version all derive from `pyproject.toml` (rows 7–9).

**2. Local build only** — the Dockerfile and README, no registry: nothing in CI. Costs a new user
the repo and the build; no ghcr.io door.

**3. Publish `:edge` on every push to `main`** — always fresh, never a release; a second tag policy
to explain. Not recommended.

**Recommendation: 1 (a–d).** The pins are already in the tree; the only new pin is the base image
digest. `:latest` moves only on a tag. **The stale `backend/Dockerfile` goes in the same change** —
a Dockerfile that builds a python-3.12 app on port 5555 is worse than none.

**RULED — A (a–d) (2026-12-18).** The user's words: the recommended options "all look good". The
pins are the tree's own — `.python-version`/uv, `uv.lock`, `frontend/package-lock.json`, Node 22 —
plus the base image digest; the tag-triggered workflow publishes to GHCR and checks the tag against
`pyproject.toml`. **B** (local build only) lost because the registry door is the point; **C**
(`:edge` on every push) lost because a release is a tag.

## The gate before a public image

**Sequencing ruled (2026-12-18): the first image ships on the next normal release tag** — the same
version as the tarball, no container-only preview tag. The gate before `:latest` moves:

1. **Build and exercise locally** — no publishing: keyless first boot reads `NOT READY — 3 of 3`
   with its doors; the Setup walk ends at `READY`; a setting written survives a container replace;
   stop/restart behave; logs carry the `serve:` / `backend:` / `frontend:` prefixes.
2. **Clean-room container run** — a box with **Docker and nothing else** (no Node, no Python, no
   uv): the image loaded from `docker save` or a local registry, pulling nothing from the host.
3. **CI on the tag** — the tag-triggered workflow builds the image and smoke-checks it
   (`:5173` answers `/api/v1/health`); the published `:<version>` is then pulled back
   **anonymously** and run before `:latest` follows — the same read-back the tarball release does.

What the image's release notes carry: the README's "Run it in a container" block, the "try it, not
a replacement" framing, and the limits (Exa/TTS/STT absent; models on the host).

## What is already settled (do not re-litigate)

- **In this repository** — the user's ruling (2026-12-18): the Dockerfile and the publish workflow
  live in Cogitate.
- **Exa out; core only**; **local models never bake in**; **production pinned** — page 1's settled
  set.
- **The tag is the version's home** — `./cogitate.sh release` reads `pyproject.toml`, refuses a
  dirty tree and a README naming another artifact; the bundle reads the same version
  (`vite.config.ts:12-14`).
- **CI is not the release gate** — it runs on PRs and pushes to `main`; the image workflow is the
  first job that runs on a tag.
- **Deliberately out of scope:** signing/attestation, multi-arch builds, a Docker Hub mirror — none
  is needed for a "try it" image.

## Where the work would live if this is taken up

`Dockerfile` (multi-stage), `.dockerignore`, `.github/workflows/container.yml` (tag-triggered
build + smoke + push), `README.md` (a "Run it in a container" section beside the tarball door),
`backend/Dockerfile` removed. Pins live where they already do — `.python-version`, `uv.lock`,
`frontend/package-lock.json`, `frontend/package.json`'s `engines` — plus the base image digest in the
Dockerfile's `FROM` lines.
