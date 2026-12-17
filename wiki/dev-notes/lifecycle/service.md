---
title: Running as a Service
type: atlas-devnote
category: lifecycle
order: 3
confidence: high
verified: 2026-12-17
updated: 2026-12-17
tags: [type/dev-notes, domain/lifecycle]
---

# Running as a Service — the foreground seam, the unit, and the retry budget

Cogitate installs to a tree and is launched by `./cogitate.sh`
([[dev-notes/lifecycle/starting|Starting the App]]). A host that wants the app to be a **service** —
up at boot, supervised, logging to journald — needs something the launcher deliberately is not: a
foreground process that forks nothing, keeps no PID files and runs no supervisor of its own. That
process is `serve`; the unit is `cogitate.service`.

## The seam: `./cogitate.sh serve`

Starts both halves in the foreground and stays as their boss.

| | launcher (`start`) | service (`serve`) |
|---|---|---|
| process shape | `setsid`, PID files in `.pids/` | this process's session and group; no PID files |
| backend | uvicorn `--reload`, redirected to a log file | uvicorn without `--reload`, logs on stdout/stderr |
| frontend | `vite-supervisor.sh` restart loop | `npx vite preview --host 0.0.0.0 --strictPort`, no supervisor |
| build | development, or production via `mode` | **production pinned** — the built bundle only |
| lifetime | survives the terminal; `stop` kills the group | the caller owns it: systemd, or a container |

**The rules.**

- **Logs are the stream.** stdout/stderr only, every line prefixed with its half — `backend: ` /
  `frontend: ` — and the seam's own lines prefixed `serve: ` on stderr, so a journal line names its
  source. No redirect captures and no log rotation — systemd's journal (or the container runtime)
  owns that.
- **Production pinned.** `serve` serves `frontend/dist` and ignores `.pids/frontend.mode`; there is
  no mode switching under a service (`./cogitate.sh mode` refuses while the unit is active). The
  bundle must exist: `install-service` builds it, and after an update the production rule holds — an
  edit is invisible until the bundle is rebuilt. A missing `dist/index.html` is a refusal that names
  the build command (`cd frontend && npm run build`). The preview server runs with `--strictPort`,
  so a busy port fails instead of silently moving to another origin.
- **The only clean exit is the signal path.** On SIGTERM/SIGINT, forward TERM to both children, wait
  up to 20 s for the backend's own graceful drain (15 s; whatever is left after the wait is KILLed),
  exit 0.
- **A commanded restart never leaves the process.** On `SIGUSR1` — how the dashboard's Restart
  reaches `serve` (below) — drain both children, relaunch them in place, wait for both health
  endpoints. The unit never leaves `active` and no start attempt is spent. A relaunch that cannot
  come up is a failure on the same path as a dead child.
- **A child that dies unasked is a failure.** Any exit not commanded by `serve` — non-zero, or even
  0 — tears down the sibling, prints which child died with its exit code (`backend exited
  unexpectedly (code 137) — tearing down the other half`), and exits with that code (1 when the
  child exited 0). Half-alive never outlives the boss.
- **The drain is session-scoped.** A child's tree is walked only down branches that are still in
  `serve`'s session. The dashboard's request spawns `./cogitate.sh restart` with
  `start_new_session=True` as a child of the backend; a tree-wide kill took that launcher down
  mid-restart, its own TERM trap answered with `cmd_stop` → SIGTERM back at `serve`, and the unit
  deactivated. A descendant that has left the session (`setsid`, `start_new_session`) is not
  `serve`'s to kill; the vite chain (`npx` → `sh` → `node`) is in the session and dies with it.
- **Startup window.** `serve` waits for both health endpoints: backend up to 180 s (a cold database
  builds the schema first), frontend up to 60 s. A child that exits during the window fails at once
  instead of burning the window; a child that never becomes healthy in the window is a failure on
  the same path.
- **One instance per tree.** `serve` refuses to start while a launcher instance holds `.pids` or
  while either port is already listening; and the launcher does not fight a live unit — `status`
  reports which one manages the app, and `stop`/`start` under an active unit point at `systemctl`
  instead of killing children systemd would restart.
- **No crash restarts.** `serve` never revives a child that died unasked — that is a failure, and
  systemd's job. The dev supervisor's clean-exit loop is launcher-only: one crash policy, one
  record (the journal).

## The unit: `cogitate.service`

One system unit, one thing to enable.

```ini
[Unit]
Description=Cogitate
After=network-online.target
Wants=network-online.target
StartLimitIntervalSec=300
StartLimitBurst=5

[Service]
Type=simple
User=<installing user>
WorkingDirectory=<tree>
ExecStart=<tree>/cogitate.sh serve
Environment=HOME=<installing user's home>
Environment=PATH=<installing user's home>/.local/bin:/usr/local/bin:/usr/bin:/bin
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
KillMode=control-group

[Install]
WantedBy=multi-user.target
```

- **User = the installing user** — not root and not a dedicated account. The tree, `.env`, the
  SQLite databases and the agent workspaces live in that user's home and must stay writable; a
  dedicated system user would mean chowning the whole tree. `install-service` refuses to run as
  root for the same reason.
- **`PATH` is set, never inherited** — the same trap the launcher already pays for: `hermes` and
  `edge-tts` live in `~/.local/bin`, which a non-login start does not carry.
- **`KillMode=control-group`** so both children die with the unit; **`TimeoutStopSec=30`** sits above
  the backend's 15 s graceful drain.
- **Config is not the unit's.** `.env` stays application config read by the app; the unit carries
  only launcher environment — `PATH`, `HOME`, and non-default ports
  (`COGITATE_BACKEND_PORT` / `COGITATE_FRONTEND_PORT`, written only when they differ from
  8000 / 5173).
- **Install path.** `./cogitate.sh install-service` writes the unit (absolute tree path and
  installing user taken from the running tree), builds the production bundle if absent, reloads
  systemd, enables it, and waits for both health endpoints. It refuses while a launcher instance
  holds the tree. `./cogitate.sh uninstall-service` disables and stops the unit, removes the unit
  file, reloads and resets the failed state; `uninstall` lists the unit among what it removes and
  calls it before the PID-file stop. sudo is needed for `/etc/systemd/system`.
- **Boot.** `enable` targets `multi-user.target`; `After=/Wants=network-online.target` waits for the
  network the provider calls need. The first boot of a cold install builds the schema inside the
  startup window.

## The dashboard button — Stop and Restart under the unit

The Dashboard's **Stop** and **Restart** buttons kill nothing themselves. `POST
/api/v1/system/shutdown` (or `/restart`) parks the reason — `user-requested-stop` /
`user-requested-restart` — for the shutdown record, then spawns `./cogitate.sh stop|restart`
detached: the app requests, the launcher acts (`backend/app/api/v1/system/router.py`). Under a unit
there are no `.pids` to act on, so **`stop` and `restart` are service-aware**: when
`cogitate.service` is active, the launcher acts on the service instead of the PID files.

| button | the launcher sees the unit active → | who drains | record reason | unit state after |
|---|---|---|---|---|
| **Stop** | SIGTERM to the unit's MainPID (`serve`) | `serve` forwards TERM; the backend drains | `user-requested-stop` | exits 0 → inactive, no restart |
| **Restart** | SIGUSR1 to `serve` | `serve` forwards TERM, relaunches both in place | `user-requested-restart` | stays `active` — never left |

- **No privilege needed — and no sudoers or polkit grant is installed.** `serve` and the backend run
  as the same user; the launcher signals `serve`, whose PID systemd reports (`systemctl show -p
  MainPID --value cogitate`). Deliberately: a sudoers rule can sit waiting for a password in a
  context nobody is watching (the backend's detached launcher call has no terminal), which turns a
  working button into a silent blocker. A policy grant for `systemctl stop|restart cogitate` is a
  security feature that can be added later; the button works without it.
- **The app-owned shutdown is untouched.** The signal is the TERM the launcher's group kill sends
  today: the backend's lifespan drains inside its own 5 s bound within uvicorn's 15 s graceful
  timeout and writes the record with the parked reason, so the next boot reports a clean exit that
  names the human action ([[dev-notes/lifecycle/shutdown|Shutdown]]).
- **Stop leaves the app down on purpose.** Starting again is an admin act over the unit —
  `sudo systemctl start cogitate`; `./cogitate.sh start` refuses beside a unit (active or inactive)
  and says so rather than writing `.pids` beside a unit that would start a second instance at boot.
- **The UI copy names who owns the process.** `GET /api/v1/system/status` reports `managed_by`:
  `"systemd"` when the process was started under systemd (its `INVOCATION_ID` marker is set), else
  `"launcher"`. `LifecycleCard` reads it: under the unit the Stop confirm reads "Start them again
  with: sudo systemctl start cogitate." and the toast says the **service** is stopping the
  application; any other value, or a failed read, keeps the launcher wording
  (`./cogitate.sh start`, "the launcher"). The endpoint paths are unchanged.

## When it stops trying — the retry budget

A service that restarts forever hides the failure: the journal floods, a broken install pays its
cold-start cost on every attempt, and `systemctl status` reads "active" between crashes. systemd's
start limit is the stop.

| knob | value | what it means |
|---|---|---|
| `Restart=` | `on-failure` | a clean exit never comes back; a failed exit does |
| `RestartSec=` | 5 | a beat between attempts — no tight crash loop |
| `StartLimitIntervalSec=` | 300 | the window the burst is counted over |
| `StartLimitBurst=` | 5 | 5 start attempts in 5 minutes, then systemd **stops trying** |

- **`StartLimitIntervalSec` belongs in `[Unit]`, not `[Service]`** — in `[Service]` systemd ignores
  it and its short default applies silently.
- **At the limit the unit goes `failed` and stays down on purpose.** `systemctl status cogitate`
  reports the start request was repeated too quickly, and the journal holds the `serve` line naming
  the dead child and its exit code. The app is visibly down instead of flapping.
- **Recovery is deliberate:** fix the cause, `systemctl reset-failed cogitate`,
  `systemctl start cogitate`. A reboot resets the counters; `uninstall-service` resets them too.
- **A commanded `systemctl stop` never restarts** — systemd knows the stop was asked for, which is
  why the policy is `on-failure` and not `always`.
- **Restarts from the dashboard spend no budget** — `serve` relaunches its children in place and
  never exits, so systemd counts nothing. A `systemctl start`/`restart` typed by an admin *does*
  count (manual starts are rate-limited too), so `systemctl reset-failed cogitate` flushes the
  counter if the burst is ever reached by hand.

## Verify — how to check the page is still true

```bash
systemctl cat cogitate                                   # the unit as installed
systemctl show -p Restart,RestartUSec,StartLimitBurst,StartLimitIntervalUSec cogitate
journalctl -u cogitate -n 50 --no-pager                  # prefixed backend:/frontend: lines
systemctl is-active cogitate && curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:5173/api/v1/health
./cogitate.sh status                                     # reports the service, not PID files
curl -s http://127.0.0.1:8000/api/v1/system/status | grep -o '"managed_by":"[a-z]*"'
```

`systemctl show` names the two duration settings `RestartUSec` and `StartLimitIntervalUSec`
(`5s` / `5min`) — `RestartSec` and `StartLimitIntervalSec` print nothing under those names.

The retry budget, exercised: with the unit active, kill the backend child without stopping the unit
(`kill <backend-pid>`). `serve` tears down the frontend and exits non-zero, systemd restarts the
unit (`restart counter is at 1…`), and at the burst limit the journal reads `Start request repeated
too quickly` / `Failed to start cogitate.service` — the unit is `failed` and stays there until
`reset-failed`.

The dashboard button, exercised: press **Restart** — the page loses the request (a dropped
connection is the expected outcome), `systemctl is-active cogitate` stays `active`, and
`/api/v1/system/shutdown/last` afterwards reports a clean exit with reason
`user-requested-restart`. Press **Stop** — the unit goes `inactive` and stays down, and the record
reads `user-requested-stop`.

## What is not this page

- **The container image** (later phase): `serve` is the ENTRYPOINT seam a container also calls;
  volumes cover `cogitate.db`, `.env`, `data/`, `agents/`, `backend/logs/`.
- **The dev launcher, the ports and the two builds:** [[dev-notes/lifecycle/starting|Starting the App]].
- **The drain and the shutdown record:** [[dev-notes/lifecycle/shutdown|Shutdown]].
