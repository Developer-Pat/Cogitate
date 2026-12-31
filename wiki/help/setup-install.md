---
title: Installing Cogitate
category: setup-install
subtopic: Setup
order: 0
confidence: high
created: 2026-11-18
updated: 2026-12-31
verified: 2026-12-25
tags: [domain/help]
---

# Installing Cogitate

Cogitate is a research framework for combining LLMs of different capabilities into dependable workflows — a
local installation of many agents, a tool registry and reusable workflows, for testing what makes a small
model's work verifiable.

The README's Quick Start is four commands. This page is the same path, with the two decisions the install
deliberately leaves to you and the honest limits of a local installation.

## What the machine needs

Debian, Ubuntu or Mint, with `sudo` and `curl`. That is the whole list — `./cogitate.sh install` brings
git, Node.js 22 and `uv`, and `uv` brings its own Python 3.14 (the project pins 3.14; distro releases
still ship 3.12). The one exception is the **clone** path below: a clone runs the install from the tree
it just made, so `git` has to be there first — it is the only thing the install cannot supply for that
route.

## 1. Install

```bash
# A release copy: no git, no key, no account. Get the tarball and its .sha256
# from https://github.com/Developer-Pat/Cogitate/releases/tag/v0.1.9, check the
# download, then unpack it.
sha256sum -c cogitate-0.1.9.tar.gz.sha256
tar xzf cogitate-0.1.9.tar.gz && cd cogitate-0.1.9

./cogitate.sh install
```

A **clone** works identically — `git clone <repo> && cd Cogitate` — and is the path for working on the
code rather than running it. `install` treats git as a clone dependency: it is checked and installed
only when the directory is a repository, and skipped with `git not needed (release copy)` otherwise.

What it touches, in the order it does it:

| Step | What happens |
|---|---|
| git | `apt`, only when the tree is a clone and git is missing — never for a release copy |
| uv | astral's installer, into `~/.local/bin` |
| Node 22 | NodeSource's apt repo — the distro's nodejs is 18, the frontend's diagram renderer (mermaid 12) declares ≥22.12, and Node is a **runtime** dependency: both frontend modes run through `npx vite` |
| `.env` | copied from `.env.example`, never overwriting an existing one. No keys are set |
| dependencies | `uv sync` (creates `.venv` with a managed Python 3.14) and `npm ci` |

It is idempotent: a second run reports what is already present and does only what is missing — a warm
re-run is a matter of seconds. It ends by **proving** the install rather than assuming it: the venv
interpreter matches `.python-version`, `from app.main import app` imports with every runtime dependency,
and `node`/`npm` are on `PATH`.

## 2. Start

```bash
./cogitate.sh start
```

Backend on `http://localhost:8000`, frontend on `http://localhost:5173`. Both are supervised (one process
group each, PIDs tracked) so `stop`, `restart` and `status` mean what they say.

The database is built on first start: `cogitate.db` at the project root, carrying every table the models
declare. **There is no migration step for a fresh install.** `alembic upgrade head` (from `backend/`) is
the path for an existing database, and it resolves the same database the app opens — `DATABASE_URL` when
set, otherwise the project-root file.

## 3. Verify

```bash
./cogitate.sh verify
```

One line, read from `GET /api/v1/setup/readiness`: `READY — 3 of 3 checks pass, 0 remaining.` An
unmet item is named with the page that fixes it and the command exits non-zero, so a scripted
install can gate on it; `--json` prints the payload.

It asks whether the install can **answer** — a provider with a key or a local server, a chat model
that resolves, the agents seeded behind it. Exa's runtime is reported and not counted: activating
Exa is a decision, not a requirement. The three URLs are the liveness smoke test, and `start` waits
for both services before it returns:

```bash
curl -s -o /dev/null -w "frontend %{http_code}\n" http://localhost:5173/
curl -s -o /dev/null -w "api      %{http_code}\n" http://localhost:8000/api/v1/health
curl -s -o /dev/null -w "docs     %{http_code}\n" http://localhost:8000/docs
```

All three `200`, with no API keys set — the app starts and serves without them. A key (or a local
model server) is what makes `verify` say ready, because it is what makes an agent answer.

## 4. The two decisions the install leaves to you

### A model — the Setup page's Express tab, or `scripts/core/setup_models.py`

The shortest path is in the app: **Setup → Express** (`/setup?tab=express`), one model from a shortlist,
one key, one press ([Setup — Express](/wiki/help/setup-express)). From a terminal, the same choice is a
script:

Structure ships with the install (the capability rows, the provider shells, the tables); a **value** — which
model answers — is offered rather than decided. The step reports every capability, proposes only what this
machine can actually back (a provider whose key is in `.env`, or a local server that answers and reports a
model), and takes each offer one at a time:

```bash
uv run python scripts/core/setup_models.py                  # ask about each offer
uv run python scripts/core/setup_models.py --check          # report only
uv run python scripts/core/setup_models.py --accept-defaults # take every offer (scripted installs)
uv run python scripts/core/setup_models.py --scratch        # leave it bare; say what is off
```

A capability nothing can resolve is **reported**, not filled: an install with no embedding model says that
indexing and document search are off, and leaves the choice to you.

### Exa — `scripts/core/activate_exa.py`

Exa — the external agent Cogitate drives — ships included and **inactive**. Until you turn it on, anything
that reaches for it answers that it is not active. Turning it on is a decision, and it has a sequence behind
it:

```bash
uv run python scripts/core/activate_exa.py                    # report: runtime, home, model, keys, decision
uv run python scripts/core/activate_exa.py --apply             # provision the home and activate
uv run python scripts/core/activate_exa.py --apply --from-default  # ...and take this install's chat model
uv run python scripts/core/activate_exa.py --apply --carry-operator-env  # ...and copy the key you already have
```

The report reads five things — the runtime on `PATH`, the home, the model (**and whether that model can
answer**: a model whose provider has no key reads `usable: no`), the keys, and the decision. The runtime is
the one thing the CLI will not install for you: Exa runs on the Hermes agent runtime, and if `hermes` is not
on `PATH` the report names the `PATH` it searched and the installer command.

Provisioning creates Exa's own home and its skills, and carries the provider keys across — it never chooses
a **model**: that is a decision, taken by `--from-default`/`--model` here or by one press on the Exa page,
which offers this install's chat model. A home that already has a model keeps it.

Keys come from the project's `.env`. A key you configured the usual way — in your own `~/.hermes/.env` —
is not read silently: the report names it, and `--carry-operator-env` copies it with the same narrow filter
(names only ever logged). A turn sent before any of this is refused at once with the reason, instead of
waiting for the turn timer.

## 5. What ships: the news desk

One agent arrives seeded: **Chester**, the connection tester — what an install carries out of the box:
the character ships, the use is yours.

The source is tracked, one package under `backend/templates/agents/chester/` (`package.json` plus
`persona.md`). The seed creates exactly this:

| What | Detail |
|---|---|
| the agent | name, description, the persona as its system prompt, its skills and parameters |
| the workspace | `agents/<key>/` — the derived `agent.json`, `persona.md`, an **empty** `state.json`, and the skills copied out of the shared library |
| the toolkits | named by the package — created by name, or reused when your install already has them |
| the face | copied from the curated pool into the image store |

**The memory starts empty, and that is the design.** Facts, beats and sources form from your own use —
nothing ships that pretends to know your town, your watch list or who you trust.

**No model is written into a package — the package declares what it needs.** A package carries a
**model need** (`requires.model`, package format 1.2): whether it needs tool calling, a minimum context
window, and the most thinking it tolerates (a chat or news agent wants thinking off). The install
**matches** that need against the offers this installation can dial — the setup picks in their order,
skipping a provider with no key that is not a local server — and takes the first offer that meets it;
`--provider` / `--model` on the install command override the match with a model from that provider's
registered list. When nothing meets the need the install is refused with the reason, before anything is
written. Either way the choice is announced in the app: an install notice in the Message Center (a
toast in an open tab), a warning when it refused. On an install where nothing answers chat yet the
agent **waits**: the seed reports `deferred` with the reason and tries again on the next start, and
accepting a chat model in step 4 seeds it immediately, with no restart.

**The reporters are packages, not seeds.** Bob and Lois are their own repos (`cogitate-newshound-bob`,
`cogitate-newshound-lois`): `package.json` with its `requires` block (host format 1.2, desk >=0.5.0, the
News Desk kit, and the model need — tool calling on, a 32k context minimum, thinking off), `persona.md`,
`face.png`, default macro sets and skill copies. The desk's character catalog (`agents/index.json`,
served at `GET /api/agents`) names them. An install that already has their rows keeps them.

**Installing and checking a package.** `scripts/core/install_agent.py install <source>` installs a
package from a directory or a git URL (`uninstall <key>` archives the workspace; `upgrade <key>`
replaces only the package-owned files). A package's version is its **git tag**: `--ref v1.0.0`
installs or upgrades from that tag, and the agent's lockfile records the ref (an upgrade whose content
is already installed rewrites nothing and records the ref). `self-test <key>` runs the **agent
self-test**: four small probe
requests against the model the agent is configured with, using the agent's own tool surface, with the
verdict recorded on the agent (`--fresh` ignores a cached verdict — one verdict is shared by every agent
on a model).

**What is not in the box.** The desk as a *team* — the journal, the shared role skills, the editor — is
not wired by the installer. Nothing schedules the reporters (any agent can be put behind a workflow
instead). Exa, the system manager, ships inactive as described above. One agent is a seed, not a
newsroom.


## Storage: SQLite now, and the seam for a server database

A local install stores everything in SQLite: `cogitate.db` for the application, plus `sqlite-vec` for the
conversation-turn embeddings.

The vector layer is an **interface**, not a database call: `VectorStore` (an abstract base) with a registry,
and `sqlite-vec` is its only implementation today. A deployment that needs a server-side vector database —
Postgres with pgvector is the one this project is aimed at — implements that interface; nothing above it
changes. The schema is dialect-neutral where it matters: the models are SQLAlchemy, and the one full-text
index that needs a dialect-specific form declares its Postgres shape, which SQLite ignores.

## Honest limits

- **Extreme alpha ware.** The aim is an install that works on the first pass, and a first run can still
  meet a gap — the section below lists the ones worth knowing.
- **Exa needs an ACP agent runtime** (Hermes by default). It is not installed by `./cogitate.sh install`,
  and nothing pretends otherwise.
- **Image generation needs ComfyUI**, installed and running separately — the app does not bundle a diffusion
  stack.
- **This is a local application**, not a hosted service: one backend and one Vite server, no TLS, no reverse
  proxy, no multi-user auth.
- **No API keys ship, and none are needed to start.** A key, or a local model server, is what makes an agent
  answer.

## When something goes wrong

Most failures name what to fix — a readiness item with its page, an error with the provider and model, an
install refusal with its reason. These are the ones worth knowing; none of them ends in a reinstall.

| What you see | What it means | What to do |
|---|---|---|
| A chat turn fails naming a **model** — `… model name=… failed to load`, or `Provider server error — Wait and retry` | The turn failed on the model the agent's row carries; the message names the provider and the model. A model server refuses a model it cannot load (most often one too large for the machine's memory) or one it does not serve. | Pick a model the server can load — **Setup → Local LLM** (`/setup?tab=local`) or **Setup → Default Model** (`/setup?tab=model`). A shipped agent that followed the install's model moves with it; an agent you set on its own model at **Agent Profiles** (`/agent-profiles`) keeps your choice — edit it there (**Provider Settings** → **Save Profile**). |
| `./cogitate.sh verify` says READY, but **the Agents page is empty** | The shipped agent arrives once a chat model resolves; a keyless boot has no agent yet, by design. | Accept a model (Express, or the Default Model tab) — the seed runs the moment a model resolves, no restart. |
| An **agent package install is refused** — `no model meets the package's model need` (the news desk image's first boot logs it as `provisioning FAILED` in `/state/desk/provision.log`) | A package declares what it needs from the model that powers it (tool calling, a context-window minimum, a thinking ceiling). The install matches that need against what it can dial — the keyed setup picks in their order, then the model the install answers chat with — and the refusal lists every candidate it excluded, with why. | Give the install a keyed provider on **Setup → Express** (`/setup?tab=express`) — the picks marked strong are the tested ones — or point Local LLM at a model whose recorded facts meet the need; the refusal names the failed fact. On the news desk image, the first-boot provisioning retries on the next boot of the container. |
| **Exa** reads inactive, or `'hermes' is not on PATH` | Exa runs on an external agent runtime (Hermes) that neither the install nor the container image carries. The readiness item is reported and never counted. | Leave it inactive, or install the runtime and run `scripts/core/activate_exa.py` (step 4). |
| A service did not come up, or a page cannot reach the API | The launcher's own logs say why. | `./cogitate.sh status` names what is running and any stale PID file; `./cogitate.sh logs` prints the tail of `backend/logs/console.log`. |

## Uninstall — `./cogitate.sh uninstall`

Installing puts about 1.2 GB of git-ignored state in the tree — `.venv`, `frontend/node_modules`, the
production build and the logs — and the first start adds the installation's own data: `cogitate.db`,
`data/`, each agent's workspace, `agent-archive/` (the career records of uninstalled agents), `.env`.
The command has two tiers, and the default is the one that cannot destroy anything:

```bash
./cogitate.sh uninstall --dry-run   # list both tiers with sizes, change nothing
./cogitate.sh uninstall             # the toolchain only; asks once, in a terminal
./cogitate.sh uninstall --purge     # ALSO the database, data/, agents' workspaces, agent-archive/ and .env — no undo
```

The toolchain tier (`.venv`, `frontend/node_modules`, `frontend/dist`, the logs, `.pids/`) is rebuilt by
`install`. The data tier cannot be rebuilt at all, which is why it is opt-in. A pipe has nobody to ask, so
`uninstall` refuses there and names `--yes` (for scripted cycles); nothing is removed without a
confirmation either way.

It deliberately leaves alone the OS toolchain `install` added — git, Node.js, uv and the Python uv manages;
another project on the machine may use them — and the source tree itself, which is the user's to delete.

## Related

- [Testing Guide](/wiki/docs/testing) — running the suite and the sweeps
- [Script Catalog](/wiki/docs/script-catalog) — every script, including the two above
