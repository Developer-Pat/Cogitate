<p align="center">
  <img src="logos/cogito-multicolor-transparent.svg" alt="Cogitate Logo" width="200" height="200"/>
</p>

<h1 align="center">Cogitate™</h1>

<p align="center">
  <em>Training the AI mind by narrowing it.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.14-blue" alt="Python 3.14"/>
  <img src="https://img.shields.io/badge/node-22+-green" alt="Node 22+"/>
  <img src="https://img.shields.io/badge/license-GPLv2-blue" alt="License GPLv2"/>
  <img src="https://img.shields.io/badge/status-extreme%20alpha-red" alt="Status: extreme alpha"/>
</p>

> ⚠️ **EXTREME ALPHA WARE — experimental, use at your own risk.** Cogitate is published mid-build: it contains
> known bugs, it can lose work, and it spends real money on model calls. Read
> [DISCLAIMER.md](DISCLAIMER.md) before you install it.
>
> Issues and pull requests are welcome; there is no release schedule and no support promise.
>
> * **Want to contribute?** Open an issue — see [CONTRIBUTING.md](CONTRIBUTING.md).

## Install

The release is **v0.1.6** — a tarball, no clone, no key, no GitHub account:

```bash
curl -LO https://github.com/Developer-Pat/Cogitate/releases/latest/download/cogitate-0.1.6.tar.gz
curl -LO https://github.com/Developer-Pat/Cogitate/releases/latest/download/cogitate-0.1.6.tar.gz.sha256
sha256sum -c cogitate-0.1.6.tar.gz.sha256
tar xzf cogitate-0.1.6.tar.gz && cd cogitate-0.1.6
./cogitate.sh install && ./cogitate.sh start
```

Then open <http://localhost:5173>. Nothing answers until `start`; both steps print what they did.

**If a step fails**, the log is `backend/logs/console.log` in that directory — `./cogitate.sh logs` prints
its tail, and the bug template asks for exactly what that shows.

### Run it in a container

The same app as one Linux image — no Python, no Node, no `uv` on the machine, just Docker:

```bash
docker run -d --name cogitate -p 5173:5173 -v cogitate:/state \
  --add-host=host.docker.internal:host-gateway \
  ghcr.io/developer-pat/cogitate:latest
```

Then open <http://localhost:5173>. Release tags publish `ghcr.io/developer-pat/cogitate:<version>` and
`:latest`. One port serves the built bundle and proxies `/api` and `/static` to the backend
(`./cogitate.sh serve`, the same seam the systemd unit runs). State — the databases, `data/`, each
agent's workspace, `.env` — lives in the named volume `cogitate:/state`; a backup is a copy of it.

- **Model.** Setup takes a cloud key, or a model server running on your host: inside the container it
  is `http://host.docker.internal:8080/v1` (llama.cpp) or `http://host.docker.internal:11434` (Ollama).
  The host's firewall must let the Docker bridge reach that port.
- **Hostname.** A name outside localhost / IP / `.local` needs `-e COGITATE_ALLOWED_HOSTS=<name>`.
- **DNS.** If the container cannot resolve names, add `--dns 1.1.1.1`.
- **Not in the image:** Hermes (Exa's ACP runtime), the `edge-tts` CLI and the whisper bridge — the
  tarball install carries none of them either. Exa ships inactive and its page names the missing
  runtime; a Hermes elsewhere is wired through Exa's command field as a stdio relay
  (`ssh user@host hermes acp`, or `docker exec -i <hermes-container> hermes acp`) and the remote home
  owns its state. The core image itself carries neither an ssh client nor a docker CLI.
- **Try it, not a replacement** for the desktop install. On Windows and macOS that is Docker Desktop
  (Linux containers); the image is `linux/amd64`.

Details and verification commands: [`wiki/dev-notes/lifecycle/container.md`](wiki/dev-notes/lifecycle/container.md).

---

Cogitate™ is a new open source agentic development platform.

It is a place to test what an agent system can be. One question it was built to ask is the *factoring
hypothesis*: a smaller or local model looks incompetent at "trivial" tasks because those tasks are really
multi-step, carry hidden state and have no verification — and a workflow can supply the missing machinery,
skills carrying the *how* and workflows the *when / if / verify*. It asks others too: whether an agent is
best encapsulated as a persona together with its own skills and tools, and whether agents built for separate
domains serve a person better than one agent asked to do everything. It is not only a research tool — the aim
is light duty as an agent hosting system, a local installation where these questions are settled by running
them.

The design behind that framing: [`wiki/dev-notes/design/research-framework.md`](wiki/dev-notes/design/research-framework.md)
and the [`honesty loop`](wiki/dev-notes/design/honesty-loop.md).

---

## Features

- **Multi-Agent Orchestration** — Coordinate multiple AI agents with distinct personas, tools, and provider backends in a single conversation.
- **LLM Provider Management** — Add, configure, and switch between multiple LLM providers (OpenAI, Anthropic, Groq, OpenRouter, local models, and more) with per-agent routing.
- **Workflow Composition** — Build and execute reusable workflows (macros) that chain agent calls, tool invocations, and conditional logic.
- **Tool Registry** — Extensible plugin-style tool system with built-in tools (web search, code execution, file I/O, config inspection) and support for custom tools.
- **Session History & Analytics** — Full session persistence with searchable chat history, token usage tracking, and provider performance comparison.
- **Configuration UI** — In-app management of providers, agents, tools, macros, and system settings.
- **REST API** — Full OpenAPI-documented backend API for programmatic access.

---

## Architecture Overview

Cogitate follows a modern three-tier architecture:

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React + Vite)           │
│  Agent Interaction · Dashboard · Admin Panels       │
│  └─ Zustand stores · React Query · SSE streaming    │
├─────────────────────────────────────────────────────┤
│                 Backend API (FastAPI)                 │
│  Agent Engine · Tool Executor · Workflow Engine     │
│  └─ LangGraph agents · LiteLLM routing · SSE        │
├─────────────────────────────────────────────────────┤
│                   Data Layer (SQLite)                │
│  Sessions · Messages · Agents · Providers · Tools   │
│  └─ SQLAlchemy async · SQLite-vec (embeddings)      │
└─────────────────────────────────────────────────────┘
```

For detailed architecture documentation, see the tracked wiki:

- [`wiki/Site Index.md`](wiki/Site%20Index.md) — the navigable index (entities, dev-notes, concepts)
- [`wiki/entities/backend-architecture.md`](wiki/entities/backend-architecture.md) — router layers, services, database
- [`wiki/dev-notes/`](wiki/dev-notes) — the design notes and pitfalls, by area

**Storage.** A local install is SQLite throughout: `cogitate.db` for the application, `sqlite-vec` for the
conversation-turn embeddings. The vector layer is an interface (`VectorStore` plus a registry) with one
implementation, so a deployment that needs a server-side vector database — Postgres with pgvector is the one
this project is aimed at — implements that interface rather than changing anything above it. The install doc
carries the detail: [`wiki/help/setup-install.md`](wiki/help/setup-install.md) — also the app's own **Install**
help topic on the Setup page.

The API itself is documented at `/docs` on a running backend (OpenAPI).

---

## Requirements

Linux — Debian, Ubuntu or Mint — with `sudo` and `curl`. That is the whole list.

Everything else comes from the project's own script: `git`, Node.js 22 (NodeSource) and `uv`, which brings
its own Python 3.14 — the project pins 3.14 while distro releases still ship 3.12, so the interpreter
travels with the build tool rather than with your package manager.

---

## Quick Start

```bash
# 1. Get the code — download cogitate-0.1.6.tar.gz and its .sha256 from
#    https://github.com/Developer-Pat/Cogitate/releases/tag/v0.1.6
#    The artifact needs no git, no key and no GitHub account;
#    the .sha256 beside it is the check on the download.
sha256sum -c cogitate-0.1.6.tar.gz.sha256
tar xzf cogitate-0.1.6.tar.gz
cd cogitate-0.1.6

# 2. Install the toolchain and the project's dependencies
./cogitate.sh install

# 3. Start the application
./cogitate.sh start

# 4. Open it
#    Frontend:    http://localhost:5173
#    Setup:       http://localhost:5173/setup?tab=express  (one model, one key)
#    Backend API: http://localhost:8000/api/v1
#    API Docs:    http://localhost:8000/docs
```

Working on the code instead? A clone works the same way — `git clone` then steps 2–4, with one
difference: the clone needs `git` on the machine BEFORE it, and that is the one thing the install cannot
supply for that route. `install` only consults git when the tree is a repository, and only to keep it
updatable.

`install` is idempotent — a second run reports what is already present and does only what is missing. It
writes `.env` from `.env.example` (never overwriting an existing one), builds `.venv` and
`frontend/node_modules`, and then proves its own work: the venv interpreter matches `.python-version`,
`app.main` imports with every runtime dependency, and `node`/`npm` are on `PATH`.

`./cogitate.sh verify` is the acceptance check: one line and one number from the readiness verdict —
`READY — 3 of 3 checks pass, 0 remaining` — or every unmet item named with the page that fixes it. It
exits non-zero when something is unmet, so a scripted install can gate on it.

[`wiki/help/setup-install.md`](wiki/help/setup-install.md) is the same path with the two decisions the install leaves to
you — which model, and whether to activate Exa — plus the storage note and the honest limits.

No API keys are needed to start. **Exa ships inactive** — it is part of the system, but it runs on an
ACP agent runtime (Hermes by default) with a model of its own, so turning it on is your decision,
taken on the Exa page. Until
then, anything that reaches for Exa answers that it is not active rather than failing. To see what it
would need on this machine: `uv run python scripts/core/activate_exa.py` (report only; `--apply`
provisions its home and takes the decision).

**Installing with an agent?** The repo carries the instructions an agent needs — clone it and point your
agent at [`skills/cogitate/install-cogitate/SKILL.md`](skills/cogitate/install-cogitate/SKILL.md). It
runs the same `./cogitate.sh install` and the same one readiness check, and reports Exa's state instead of
switching it on.

The database schema is built on first start — the app creates every table its models declare, so there is
no migration step to run before the first launch. For an existing database, `alembic upgrade head` (from
`backend/`) applies the versioned revisions instead, and it resolves the same database the app opens:
`DATABASE_URL` when it is set, otherwise `<project root>/cogitate.db`.

The [`cogitate.sh`](cogitate.sh) management script owns both ends of that: `install` sets the machine up,
`start`/`stop`/`restart` run the backend (FastAPI via uvicorn) and the frontend (Vite) as one unit, `mode`
switches the frontend between the live dev server and the built bundle, and `status`/`logs` report what is
actually running. It uses `setsid` so the services survive the terminal that launched them and tracks PIDs
for a clean shutdown. Run `./cogitate.sh help` for usage.

---

## What ships: the news desk

A fresh install carries two reporters — **Bob** and **Lois**, the news desk's first two agents. They are
seeded once from [`backend/templates/agents/`](backend/templates/agents), one tracked package each: a
persona, four skills copied from the shared library, three toolkits (Workspace, Online Search, Cogitate
Library) and a face. On an install with a model configured, they answer a news question the day they
arrive.

Their memory starts **empty**, and that is the design: facts, beats and sources form from your own use.
Nothing ships that pretends to know your town, your watch list or who you trust — say where you are, give
a beat, and watch it accumulate.

Each reporter takes its service from *this* installation's chat answer. The seed writes no model name into
a package, so on an install where nothing answers chat yet the agents **wait** — and say so — until the
setup step takes a model.

The desk as a **team** is not in this release: the journal, the shared role skills and the editor are the
next layer. The agents are seeds, not services — nothing schedules them for you, though any agent can be
put behind a workflow. [`wiki/help/setup-install.md`](wiki/help/setup-install.md) has the detail.

---

## Testing

The project has comprehensive test coverage for both backend and frontend. Key testing resources:

| Resource | Description |
|----------|-------------|
| [`TESTING.md`](TESTING.md) | Full testing guide — running tests, directory layout, fixtures, writing new tests |
| [`scripts/testing/generate_test_report.py`](scripts/testing/generate_test_report.py) | Automated test report generator — runs both suites, produces timestamped markdown reports with pass/fail/timing breakdowns |
| [`scripts/testing/generate_issues_report.py`](scripts/testing/generate_issues_report.py) | Automated issues report generator — runs all static analysis tools (ruff, mypy, eslint, tsc) and reports current error/warning counts |
| `backend/reports/test-report-{date}.md` | Generated test reports — gitignored, so a clone carries none; run the generator to produce one |
| `backend/reports/issues-report-{date}.md` | Generated issues reports — gitignored, same |

**Quick commands:**
```bash
# Test report — default light scan (~2 min)
python3 scripts/testing/generate_test_report.py

# Test report — full sweep (~5-6 min)
python3 scripts/testing/generate_test_report.py --full-sweep

# Issues report — static analysis (ruff, mypy, eslint, tsc)
python3 scripts/testing/generate_issues_report.py
```

For per-suite commands and detailed guidance, see [`TESTING.md`](TESTING.md).

---

## API Documentation

The backend exposes a full REST API with interactive documentation:

| Resource | URL | Description |
|----------|-----|-------------|
| **Swagger UI** | [`http://localhost:8000/docs`](http://localhost:8000/docs) | Interactive API explorer (OpenAPI/Swagger) |
| **ReDoc** | [`http://localhost:8000/redoc`](http://localhost:8000/redoc) | Alternative API documentation view |
| **OpenAPI JSON** | [`http://localhost:8000/openapi.json`](http://localhost:8000/openapi.json) | Raw OpenAPI specification |
| **Health Check** | `GET /api/v1/health` | Service health status |

### Key Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/agents` | List all configured agents |
| `POST` | `/api/v1/agents` | Create a new agent |
| `GET` | `/api/v1/sessions` | List chat sessions |
| `POST` | `/api/v1/sessions` | Create a new chat session |
| `GET` | `/api/v1/tools` | List all registered tools |
| `POST` | `/api/v1/tools` | Register a new tool |
| `GET` | `/api/v1/logs/recent` | Retrieve recent application logs |
| `GET` | `/api/v1/logs/stats` | Log statistics by level and source |

All API routes are prefixed with `/api/v1/`. See the [Swagger UI](http://localhost:8000/docs) for the complete endpoint reference with request/response schemas.

---

## Configuration

All configuration is managed through environment variables in [`.env`](.env.example). The keys that matter
most:

| Variable | Default | Description |
|----------|---------|-------------|
| `VITE_API_URL` | `/` | Backend origin for the browser; `/` is the same-origin vite proxy |
| `APP_NAME` | `Cogitate` | Application name |
| `DEBUG` | `true` | Enable debug logging |
| `DATABASE_URL` | `<project root>/cogitate.db` | Database connection |

Copy [`.env.example`](.env.example) to `.env` at the repository root and set only the keys you need. That file
is **generated** from the settings the app reads (`python3 scripts/dev/generate_env_example.py`), so it lists
every key — each with its default — and a check keeps it that way. Every key is optional: the app runs with no
`.env` at all.

---

## Known Limitations

- **Semantic Search** — Vector-based semantic search requires SQLite-vec support. Full-text search is available via SQLite FTS5, but embedding-based similarity search is not yet optimized for large document collections.
- **pgvector** — PostgreSQL with pgvector is not currently supported. The project uses SQLite as its primary database. Migration to PostgreSQL/pgvector is a future roadmap item. If your use case requires production-grade vector search, consider forking and adding pgvector support.
- **Frontend TypeScript** — Strict mode `tsc -b` may produce pre-existing TS6133 errors (unused imports). The Vite build (`vite build`) completes successfully independently, so these do not block development.
- **LLM Provider Dependency** — Core functionality requires at least one configured LLM provider. A fresh install offers the packaged picks (DeepSeek Flash first); without a provider, chat and the agents do not answer.

---

## Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) to get started.

All participants in this project are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

---
## License

This project is licensed under the **GNU General Public License v2 (GPLv2)** — the same license used by the Linux kernel.

Copyright (C) 2026 The Cogitate Authors. See [`NOTICE`](NOTICE) and the [`LICENSE`](LICENSE) file for the full license text.

**Trademark Notice:** "Cogitate", the Cogitate logo and "Exa" are trademarks of the project. Unauthorized use of the name or logo is prohibited. Forks must rename and remove the logo to avoid confusion.

---

## Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/), [LangChain](https://www.langchain.com/), and [LiteLLM](https://litellm.ai/)
- Iconography by [Lucide](https://lucide.dev/)
- Charts by [Recharts](https://recharts.org/)
