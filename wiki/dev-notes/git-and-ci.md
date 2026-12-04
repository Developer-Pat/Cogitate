---
title: Git, branches and CI
type: dev-note
path: .github/workflows/ci.yml
category: dev-notes
confidence: high
verified: 2026-12-01
updated: 2026-12-01
tags: [type/dev-notes, domain/dev-notes, domain/repository]
---

# Git, branches and CI

How work travels from a working tree to the default branch, and what verifies it at each step.

## The remote and the two long-lived branches

`origin` is the GitHub repository. Two branches stay alive:

| branch | role | moves when |
|---|---|---|
| `main` | the default branch — what the repository claims | a pull request from `dev` is merged |
| `dev` | integration — where day-to-day commits land | every push, as often as needed |

Short-lived branches are allowed for parallel work; they rejoin `dev`. `main` advances only through a PR, so it can sit behind `dev` between releases — that is the shape, not drift.

```mermaid
flowchart LR
  W["working tree<br/>(a clone on a laptop)"] -->|"commit"| C["dev commit"]
  C -->|"git push origin dev"| D[("origin/dev<br/>integration")]
  D -->|"open PR dev → main"| PR{"CI on the PR"}
  PR -->|"green + review"| M[("origin/main<br/>default")]
  M -->|"git pull origin main"| W
  D -->|"git pull origin dev"| W
```

**A push to `dev` starts no workflow by itself.** If a PR from `dev` is open, that push re-runs the PR's CI — GitHub's `pull_request` event fires on synchronize — but a bare `git push origin dev` with no open PR runs nothing remote. Remote verification happens at two moments only: **a PR event**, and **a push to `main`**.

`CONTRIBUTING.md` describes the outside-contributor flow (fork, branch from `main`, PR). This page describes the maintainer's flow, which keeps `dev` as the integration branch.

## What verifies what

```mermaid
flowchart TB
  subgraph local["On the laptop"]
    PC["pre-commit hook<br/>mypy · path checks · script catalog · env example"]
    FAST["run_tests.py --group unit|workflows|api|components --parallel"]
    ATLAS["check_atlas_validation.py<br/>(before a wiki commit)"]
    SWEEP["sweep (full, by hand)"]
  end
  subgraph remote["GitHub Actions — CI"]
    B["backend matrix<br/>unit · workflows · api · components"]
    F["frontend<br/>tsc -b · vitest run · npm run build"]
  end
  PC -->|"every commit (~4 s, static only)"| K["commit on dev"]
  FAST -->|"before a push that changes code"| K
  ATLAS -->|"before a wiki commit"| K
  K -->|"push dev"| NONE["no remote run"]
  K -->|"PR event"| B
  K -->|"push main"| B
  B --> F
  SWEEP -.->|"not in CI"| K
```

| gate | where | covers |
|---|---|---|
| pre-commit hook | laptop, every commit | mypy (`cd backend && uv run mypy app`), path-resolver discipline, the generated script catalog, the generated `.env.example` |
| the four fast groups | laptop, by hand | `scripts/testing/run_tests.py --group {unit,workflows,api,components} --parallel` — about three minutes together |
| atlas gate | laptop, by hand | `python3 scripts/core/check_atlas_validation.py` — frontmatter, links, `path:` files, fences, verified fields. **Not in the pre-commit hook; not in CI** |
| CI | GitHub, on PRs and `main` | the four fast groups and the frontend's typecheck/tests/build |
| sweep | laptop, by hand | the full code-quality sweep; not in CI |

The split is deliberate: the commit hook is **static and fast**, the tests belong at push time (the fast groups) or in CI, and the full sweep stays manual. A gate is only as good as its cadence.

## The CI workflow

`.github/workflows/ci.yml`, workflow **CI**:

- **Triggers** — `push` to `main`, any `pull_request`, and `workflow_dispatch`.
- **Concurrency** — group `ci-${{ github.ref }}` with `cancel-in-progress`, so a new push supersedes the previous run on the same ref.
- **No secrets, no provider keys.** The suite builds its own database (`create_all` plus fixture rows), so a freshly checked-out runner has what the tests need.

The backend job runs one matrix leg per group:

| setting | value |
|---|---|
| runner | `ubuntu-24.04` |
| groups | `unit`, `workflows`, `api`, `components` (matrix, `fail-fast: false`) |
| timeout | 30 minutes — a hang must fail rather than report `in_progress` forever |
| Python | installed by `uv python install`, from `.python-version` |
| dependencies | `uv sync --frozen` (the lockfile is the contract) |
| tests | `uv run python scripts/testing/run_tests.py --group <group> --parallel --runs-dir "$RUNNER_TEMP/test-runs"` |
| artifacts | `test-run-<group>` uploaded **always** — `report.md`, `report.xml`, `events.jsonl` are the evidence of a red run |

The frontend job:

| setting | value |
|---|---|
| runner | `ubuntu-24.04` |
| Node | 22 — the minimum `cogitate.sh` installs (`NODE_MAJOR_MIN`; mermaid 12 declares ≥22.12), so a runtime break reaches CI, not a stranger's terminal |
| dependencies | `npm ci` against `frontend/package-lock.json` |
| steps | `npx tsc -b` → `npx vitest run` → `npm run build` |
| timeout | 20 minutes |

**What CI does not run:** the pre-commit hook's checks (they need no runner), the atlas gate, the API atlas differ, the full sweep, and the benches. A green CI is the four fast groups plus the frontend build — it is not the whole gate.

## The push/pull workflow

```mermaid
sequenceDiagram
  autonumber
  actor Dev as Maintainer
  participant G as GitHub (origin)
  participant CI as Actions
  Dev->>G: git pull origin dev
  G-->>Dev: latest dev
  Dev->>Dev: commit (pre-commit hook: static checks)
  Dev->>Dev: run the four fast groups when code changed
  Dev->>G: git push origin dev
  Note over G: no workflow runs unless a PR is open
  Dev->>G: open PR dev → main
  G->>CI: CI (pull_request)
  CI-->>G: per-group status + artifacts
  alt green
    Dev->>G: merge the PR
    G->>CI: CI (push to main)
    Dev->>G: git pull origin main
  else red
    Dev->>Dev: fix on dev, push again
    Note over G,CI: the open PR re-runs CI on the push
  end
```

In prose:

1. **Start from the remote's dev.** Pull before working so a push is a fast-forward.
2. **Commit.** The pre-commit hook runs; a deliberately skipped hook (`git commit --no-verify`) is a WIP commit and the checks are owed later.
3. **Verify what the change touches.** Code: the four fast groups. Wiki: the atlas gate. Scripts: the catalog check runs in the hook; a generated page can still need regeneration.
4. **Push `dev`.** Nothing remote runs unless a PR exists.
5. **Open the PR to `main` when a batch is ready.** The template (`PULL_REQUEST_TEMPLATE.md`) carries the description, the type-of-change box and the local-test checklist; `local/pr-dev-to-main.md` is the maintainer's longer PR write-up.
6. **CI is the PR's evidence.** Read the failing group's uploaded artifacts, fix on `dev`, push again — the open PR reruns.
7. **Merge, then pull `main` back.** `main` now has the merge commit; pulling it into `dev` keeps the branches from diverging.

## Dependency updates

Dependabot runs weekly on two ecosystems, grouped and capped at five open PRs each:

- **`uv` at `/`** — the root `pyproject.toml` declares a uv workspace whose member is `backend`, and a uv workspace has exactly one lockfile (the root one). There is deliberately no `/backend` entry.
- **`npm` at `/frontend`** — against `frontend/package-lock.json`.

Both use the `chore(deps)` commit prefix and group minor/patch updates. Dependabot opens its PRs against the default branch, so they meet the same CI.

## Cautions

- **A dev push is not verified remotely.** The green you keep on `dev` is the one you ran; CI starts at the PR.
- **CI is not the whole gate.** The atlas gate, mypy, and the full sweep do not run there. A wiki-only change can pass CI and still fail the atlas gate.
- **One test run at a time, locally.** `scripts/testing/run_tests.py` owns `data/test-runs/.run.lock`; a terminal run, a page run and a sweep collide through that one lock, by design.
- **`python` does not exist.** Use `python3` for scripts and `uv run` for the project environment.
