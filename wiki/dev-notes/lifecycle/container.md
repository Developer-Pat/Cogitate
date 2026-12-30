---
title: Running in a Container
type: atlas-devnote
category: lifecycle
order: 4
confidence: high
verified: 2026-12-18
updated: 2026-12-30
tags: [type/dev-notes, domain/lifecycle]
---

# Running in a Container — the image, the one port, and the /state volume

Cogitate can run as one Linux image: the tracked tree, uv's Python 3.14, the `.venv` and the built
frontend bundle, started by `./cogitate.sh serve`
([[dev-notes/lifecycle/service|Running as a Service]]) as PID 1. State lives in one named volume at
`/state`; the image carries no state. The files are `Dockerfile`, `.dockerignore`,
`docker/entrypoint.sh` and `.github/workflows/container.yml`.

## The image

- **Base and toolchains, pinned.** `node:22-slim` by digest (both stages), uv 0.9.7 by digest
  (copied from `ghcr.io/astral-sh/uv`), Python from `.python-version` via `uv python install`,
  Python deps from `uv.lock` (`uv sync --frozen --no-dev`), Node deps from
  `frontend/package-lock.json` (`npm ci`). The build carries `curl` (serve's health wait) and
  `ca-certificates`; bash and sed are in the slim base.
- **Two stages.** `frontend`: `npm ci` + `npm run build` (the root `pyproject.toml` is copied in
  first — `vite.config.ts` reads `VITE_APP_VERSION` from it). `runtime`: the tracked tree,
  `frontend/` from the build stage (source + `node_modules` + `dist` — `vite preview` needs vite
  and its config plugins, which are devDependencies), the venv, then the entrypoint.
- **`.dockerignore` is path-anchored**, as Docker matches it: `*.db` excludes only the root file;
  nested patterns need `**/`. The build context is the tracked tree (~30 MB). A basename pattern
  like `**/logs` must not be used loosely — it matches `backend/app/domain/logs/`.
- **`EXPOSE 5173`, `VOLUME /state`, `HEALTHCHECK`** on `http://localhost:8000/api/v1/health`
  (start period 180 s — a cold database builds its schema inside that window), `ENTRYPOINT`
  `docker/entrypoint.sh`, `CMD ["./cogitate.sh", "serve"]`.

## One port: `serve`

`./cogitate.sh serve` is the ENTRYPOINT's command: `vite preview` on `:5173` serves `frontend/dist`
and proxies `/api` (with WebSocket) and `/static` to uvicorn on `:8000` inside the same container.
The port is fixed because browser state is origin-scoped; production is pinned by `serve` itself.
Publish `-p 5173:5173` only. A SIGTERM drains both children and exits 0. Logs are the stream —
every line prefixed `serve:`, `backend:` or `frontend:`. A hostname outside localhost/IP/`.local`
needs `-e COGITATE_ALLOWED_HOSTS=<name>`.

## The state volume: `/state`

`docker/entrypoint.sh` seeds `/state` on first boot and wires `/app` to it on every boot:

- **directory symlinks** — `data`, `agents`, `backend/logs`, `backend/data`, `logs`, `trash`;
- **file symlinks** — `cogitate.db`, `checkpoints.db` and their `-wal`/`-shm` (SQLite follows a
  symlinked database and writes its sidecars beside the target);
- **`.env`** — created once in `/state` from `/app/.env.example`, then symlinked. The
  provider key store writes through the link to its target, so a key entered on the Setup page lands
  in the volume and survives a container replace (an atomic rename onto `/app/.env` would replace
  the symlink itself and lose the key).

**`DATABASE_URL` is not a state seam.** `Paths.from_settings` makes the database's parent the
installation root and re-roots 29 fields, ten of them tracked read-only trees (`wiki/`,
`backend/alembic/`, `backend/templates/`, …) — pointing it at `/state` makes an empty volume answer
as a broken app. The wire list mirrors the state declarations in `backend/app/core/config.py`
(`Paths`): a new state path there has to be added to the entrypoint. `data/.encryption_key` is
generated in the volume on first use — a lost volume orphans stored provider secrets. A backup is
a copy of the volume.

A first boot on an empty volume is the clean-room state: keyless, `GET /api/v1/setup/readiness`
reads `remaining: 3` with the three doors, and Exa is `optional`.

## What stays outside the image

Hermes (Exa's ACP runtime), the `edge-tts` CLI, the whisper bridge, and the user's LLM endpoint.
The image is the same posture as the tarball install, which carries none of them either:

- **Exa** ships inactive; its activation door says `'hermes' is not on PATH`. The seam is the Exa
  `command` field, run inside the container as a stdio relay (`ssh user@host hermes acp`, or
  `docker exec -i <hermes-container> hermes acp`). The core image carries neither an ssh client nor
  a docker CLI, so a relay needs one of those brought in (a mounted docker socket is a privilege
  grant); the remote home owns Exa's state, not the container's.
- **A local model on the host** is addressed as `http://host.docker.internal:8080/v1` (llama.cpp) or
  `http://host.docker.internal:11434` (Ollama) — run the container with
  `--add-host=host.docker.internal:host-gateway`, and the host firewall must allow the Docker
  bridge to reach the port.
- **Keyless local servers are local-class.** `provider_location(provider_type, base_url)` decides:
  the readiness provider item (`_is_dialable`) and the litellm keyless placeholder
  (`placeholder_key_for`, given the row's `provider_type`) both follow the class, so a `llama`/`ollama`
  row addressed off the loopback (a container's `host.docker.internal`, or a LAN name) is keyless,
  while a cloud-typed row off the loopback still owes its key.

## Publish: one tag, two doors

`.github/workflows/container.yml` runs on `push: tags: ['v*']`: asserts the tag equals the
`pyproject.toml` version, builds the image, smoke-checks `/api/v1/health` through `:5173`, pushes
`ghcr.io/developer-pat/cogitate:<version>` with `GITHUB_TOKEN`, pulls it back **anonymously** and
runs it, and only then moves `:latest`. The tarball comes from `./cogitate.sh release` on the same
tag. The package is anonymously readable — the pull-back passed on the first tagged run with no
visibility change. If a fresh package ever answers 404 anonymously, set it public once
(Packages → cogitate → Package settings → Change visibility); the anonymous read-back names that
until it is done.

## Derived images — the news desk

The release image is a base for a companion app's own image. The **news desk image**
(`cogitate-news`, its own repo) builds on it: `FROM ghcr.io/developer-pat/cogitate:<version>`, the
desk app at `/opt/cogitate-news` with its own virtualenv, the four reporter packages at
`/opt/pkgs/<key>` (private repos, fetched at pinned tags with a BuildKit secret — never in a
layer). `docker/desk-entrypoint.sh` supervises `serve` and the desk (`:8787`, board published
beside `:5173`), drains both on TERM and exits non-zero when a child dies unasked; the first-boot
provisioning runs the same commands a host install runs (`provision_app.py`, `install_agent.py`) —
the wiring base at once, then the reporter packages once the app's own readiness reports a chat
model. Its state is the same `/state` volume plus `/state/desk/cogitate-news.db`. Nothing in this
repo knows about it: the desk is wired through its manifest and these scripts.

## Check it is still true

```bash
# build and boot a fresh volume
docker build -t cogitate:local .
docker run -d --name cogitate -p 5173:5173 --add-host=host.docker.internal:host-gateway \
  -v cogitate:/state cogitate:local
curl -s http://localhost:5173/api/v1/health
curl -s http://localhost:5173/api/v1/setup/readiness     # fresh volume: remaining 3

# the wires — dirs + db files + .env point at /state
docker exec cogitate ls -la /app | grep -- '->'

# the pins in the tree match the digest the FROM lines name
docker image inspect node:22-slim --format '{{index .RepoDigests 0}}'
```

## Limits and host notes

- **linux/amd64 only** — no multi-arch build. On Windows and macOS that is Docker Desktop (Linux
  containers, WSL2), which supplies `host.docker.internal` itself; named volumes avoid path binds.
- **DNS** — a host whose Docker daemon hands containers an unreachable resolver (this project's
  host: the systemd-resolved upstream `192.168.0.1` times out from the bridge) fails name
  resolution inside the container; pass `--dns 1.1.1.1` (or set `"dns"` in `daemon.json`). Docker
  Desktop resolves normally. The first chat turn also downloads tiktoken's `cl100k_base.tiktoken`,
  so the container needs outbound HTTPS once.
- **Host firewall** — reaching a host model server from the container needs a rule on the docker
  bridge (e.g. `ufw allow in on docker0 to any port 8080 proto tcp`).
- **Try it, not a replacement** for the desktop install; the desktop's `.hermes`, launcher
  (`start`/`stop`/`mode`) and systemd unit are not in the image — `serve` is.
