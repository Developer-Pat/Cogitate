---
title: One port — the bundle is served by vite preview through serve, or by nginx in front
type: issue
category: issues
order: 7
confidence: high
created: 2026-12-18
updated: 2026-12-25
tags: [type/issue, domain/packaging, domain/frontend]
---

# One port — the bundle is served by vite preview through serve, or by nginx in front

**Status**: **LANDED — `7daac1a`** *(ruled 2026-12-18: A)*. `./cogitate.sh serve` is the ENTRYPOINT: `vite preview`
serves the bundle on the one port, proxying `/api` and `/static` to uvicorn. nginx stays a
fallback only if image size becomes the binding constraint.
**Found**: 2026-12-18, measuring the serving seam (`cogitate.sh serve`), the Vite proxy config, the
frontend dependency tree and the disk sizes. Every line number below was re-measured this session.
**Where**: `cogitate.sh` (serve), `frontend/vite.config.ts`, `frontend/package.json`,
`wiki/dev-notes/lifecycle/service.md`.

---

## The short version

In production the app is **one origin on `:5173`**: `vite preview` serves `frontend/dist` and
proxies `/api` (with WebSocket) and `/static` to uvicorn on `:8000`. That is already the seam
`./cogitate.sh serve` runs — the same process the systemd unit runs — with its boss loop (refuses a
second instance, drains on SIGTERM, relaunches in place on SIGUSR1, tears down the sibling when a
child dies unasked). Keeping it in the image runs **one serving path in both places**; it also
carries Node 22 and the entire **740 MB** `frontend/node_modules`, because `vite` and both config
plugins are devDependencies and `vite.config.ts` imports them when the config loads — so a
production-only `npm ci --omit=dev` cannot start the preview server. The alternative, **nginx**
serving `dist` and proxying `/api` + `/static`, drops Node and its modules (the bundle is **40 MB**)
but takes over the frontend half with a config nothing tests, and leaves uvicorn's supervision to
`serve` or some other boss.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `cogitate.sh:533-542` (**source**) | serve's frontend child: `npx vite preview --host 0.0.0.0 --strictPort` | the service unit / a container ENTRYPOINT |
| 2 | `cogitate.sh:517-531` (**source**) | serve's backend child: `../.venv/bin/python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000` (no `--reload`) | the same |
| 3 | `cogitate.sh:649-743` (**source**) | `cmd_serve`: `.pids`/port refusals, production pinned (`:675`), health windows, drain, SIGUSR1 relaunch, unasked child exit → failure | the same |
| 4 | `cogitate.sh:46-47` (**source**) | ports: backend `8000`, frontend `5173` | launcher and serve |
| 5 | `frontend/vite.config.ts:41-55` (**source**) | the proxy, declared once for both servers: `/api` (ws) and `/static` → `http://localhost:${COGITATE_BACKEND_PORT:-8000}` | dev **and** preview |
| 6 | `frontend/vite.config.ts:93-98` (**source**) | preview: `host 0.0.0.0`, `port FRONTEND_PORT`, `allowedHosts`, `proxy` | the browser |
| 7 | `frontend/vite.config.ts:86-92` (**source**) | why the port is one and fixed: auth and the stores are **origin-scoped**; a mode change on another port would sign the user out and sever the cross-tab channel | every tab |
| 8 | `frontend/vite.config.ts:31` (**source**) | `allowedHosts` default `.local`; `COGITATE_ALLOWED_HOSTS` extends it — a hostname outside localhost/IP/`.local` is refused without it | a reverse-proxied or named host |
| 9 | `frontend/package.json:75` (**source**) | `vite` is a **devDependency**; `@tailwindcss/vite` (`:54`) and `@vitejs/plugin-react` (`:60`) too | — |
| 10 | `frontend/vite.config.ts:2-4` (**source**) | `vite.config.ts` imports `@vitejs/plugin-react` and `@tailwindcss/vite` at config load — the config cannot be evaluated without the devDependencies | `vite preview` |
| 11 | `du -sh` (**measured**) | `frontend/node_modules` **740 M** · `frontend/dist` **40 M** · `.venv` **722 M** | the image size |
| 12 | `frontend/package.json:8` (**source**) | `engines.node >=22.12.0`; `cogitate.sh:1373` `NODE_MAJOR_MIN=22` | the base image choice |
| 13 | `wiki/dev-notes/lifecycle/service.md` (**source**) | the as-built contract of `serve` — the foreground seam, the unit, the drain and the restart | the systemd unit today; the container tomorrow |

## The two paths

**Figure key** — red: the defect · green: a closed seam or the recommendation · amber: the decision
point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  subgraph A["A — serve (what the unit runs today)"]
    direction LR
    A0["ENTRYPOINT<br/>./cogitate.sh serve"] --> A1["npx vite preview<br/>:5173 · serves dist · proxies /api + /static"]
    A1 --> A2["uvicorn :8000"]
  end
  subgraph B["B — nginx in front"]
    direction LR
    B0["ENTRYPOINT<br/>a new supervisor"] --> B1["nginx :5173<br/>serves dist · proxies /api + /static"]
    B1 --> B2["uvicorn :8000"]
  end
  A ~~~ B
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class A1,A2 good
  class B1,B2 choice
```
**Fig. 1 — the two serving paths.** Green: the seam that already exists and is tested by the
service arc · amber: a second config with no test behind it. In **A** the boss (drain, restart in
place, sibling teardown) is `serve`; in **B** nginx would need a supervisor of its own for uvicorn.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — serve as ENTRYPOINT (recommended)"]
    direction LR
    A1["one serving path here and under systemd"] --> A2["carries node 22 + node_modules 740 M"]
  end
  A ~~~ B
  subgraph B["OPTION B — nginx serves dist"]
    direction LR
    B1["drops node and node_modules"] --> B2["new config: SPA fallback · ws upgrade · proxy"] --> B3["needs its own boss for uvicorn"]
  end
  A ~~~ C
  subgraph C["OPTION C — uvicorn serves dist too"]
    direction LR
    C1["StaticFiles mount in the app"] --> C2["a new app route; the mode contract changes"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
```
**Fig. 2 — the options, A recommended.**

| | A — serve + vite preview | B — nginx | C — uvicorn serves dist |
|---|---|---|---|
| what it removes | nothing to build or test | Node 22 + 740 M node_modules from the runtime image | Node from the runtime image, and `vite preview` itself |
| where it breaks down | image is ~1.4 GB with both runtimes | the proxy (`/api` ws, `/static`), the SPA fallback and `allowedHosts` must be re-stated; the boss (drain, SIGUSR1, child-death) is `serve`'s and would have to be rebuilt | it changes the **app**: today the app has no static mount; the dev/prod mode contract (`vite.config.ts:86-92`) assumes a Vite server owns `:5173` |
| agrees with earlier rulings | yes — `serve` is the seam the service arc built (`a793bc4..4b9a07a`) | partly — a second server in the image | no — moves packaging work into application routes |
| cost | Node + node_modules in the image | one nginx config + one supervisor, neither tested | real code, plus the mode story rewritten |

**Recommendation: A — `./cogitate.sh serve` is the ENTRYPOINT.** The cost is image size, not
correctness: the seam is already exercised (it is what the service arc's G5 run drove — foreground
serve, SIGUSR1, SIGTERM drain, child-death teardown), and it is the same thing the systemd unit
runs, so a container and a host installation have one serving story. **B wins only if image size
becomes the deciding constraint** — and even then it needs the supervisor `serve` gives for free.

**RULED — A (2026-12-18).** The user's words: the recommended options "all look good". `serve` is
the ENTRYPOINT; **B** (nginx) is not built — image size is not the deciding constraint and nginx
would need its own boss; **C** (uvicorn serving `dist`) stays declined — it moves packaging work
into the app's routes.

## What is already settled (do not re-litigate)

- **One port, fixed** — auth and browser state are origin-scoped (`vite.config.ts:86-92`); a
  second port is a second origin. `serve` pins `--strictPort` so a busy port fails instead of
  drifting.
- **`serve` is the foreground seam** — the service arc built it for exactly this caller
  (`wiki/dev-notes/lifecycle/service.md`).
- **Production pinned** — `serve` serves the built bundle and ignores the launcher's mode file.
- **Deliberately out of scope:** the host-check policy itself (`COGITATE_ALLOWED_HOSTS`); changing
  the port; TLS termination (a reverse proxy in front of the container is the user's call).

## Where the work would live if this is taken up

No application code under option A: the Dockerfile carries Node 22, the full `node_modules` and the
built `dist`; `README.md` documents `-p 5173:5173` and `COGITATE_ALLOWED_HOSTS` for a hostname
outside localhost/IP/`.local`. Under option B the work would be an nginx config in the image plus a
process boss — the piece `serve` already is.
