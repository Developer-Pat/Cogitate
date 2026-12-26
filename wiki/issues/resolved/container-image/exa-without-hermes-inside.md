---
title: Exa without Hermes inside the image — a stdio bridge, and the two things that do not follow it
type: issue
category: issues
order: 10
confidence: high
created: 2026-12-18
updated: 2026-12-25
tags: [type/issue, domain/external-agent, domain/packaging]
---

# Exa without Hermes inside the image — a stdio bridge, and the two things that do not follow it

**Status**: **LANDED — stage 1: `7daac1a`, `283f470`, `0b96e34`** *(ruled 2026-12-18: A, staged — "we are going to leave hermes outside for now … first
we need to get it set up then wire it together … simplify the wiring and document it properly so a
user with Hermes installed can figure it out")*. Hermes stays out of the image; the image carries
none of it, and the wiring is **documentation** for a user who brings an ACP runtime. Stage 2 (the
probe's honesty) is deferred until a relay is actually adopted. The rejected provisioning shapes are
recorded below.
**Found**: 2026-12-18, reading the Exa ACP client, its activation probe and the home provisioning;
and reading the upstream Hermes Docker surface (`nousresearch/hermes-agent`) for what a Hermes
container looks like. Line numbers below are re-measured this session.
**Where**: `backend/app/domain/external_agent/services.py`, `activation.py`, `schemas.py`,
`backend/app/api/v1/external_agent_router.py`, `scripts/core/activate_exa.py`.

---

## The short version

Exa is a **local stdio subprocess**: the client spawns the configured command — default `hermes acp`,
shlex-split — and speaks ACP over its stdin/stdout. A core image has no Hermes ([[issues/resolved/container-image/container-image-the-map|the map]]),
so Exa stays inactive and its activation door already says *'hermes' is not on PATH* with the install
command as the fix. Pointing it at a Hermes install **elsewhere** is the `command` field: any stdio
relay works — `ssh user@host hermes acp`, or `docker exec -i <hermes-container> hermes acp` against
the official Hermes image (`nousresearch/hermes-agent`, whose state is one `/opt/data` volume). Two
things **do not follow the bridge**: the **state isolation** — `HERMES_HOME` is injected only when
the command's basename is `hermes`/`hermes.exe`, so with `ssh`/`docker` the remote home is in charge
and the local `activate_exa.py --apply` writes a home nothing reads — and the **probe** — the
runnability check asks whether the command's first token is on `PATH`, so a bridge reports
"`docker` is on PATH": true, and shallow.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `backend/app/domain/external_agent/services.py:5`, `142` (**source**) | "Thin ACP client: spawns `hermes acp` as a local subprocess"; default `["hermes", "acp"]` | Exa (opt-in, default inactive) |
| 2 | `services.py:1040-1042` (**source**) | `command_parts(command)`: `shlex.split(command)` or `["hermes", "acp"]` — the command is a config string, split at spawn | every spawn and every probe |
| 3 | `backend/app/domain/external_agent/schemas.py:85`, `178` (**source**) | `command` defaults to `"hermes acp"` — "Hermes-first; pluralize later by pointing elsewhere" | the Exa page, the API |
| 4 | `services.py:565-568` (**source**) | `HERMES_HOME = <project>/.hermes` is set **only when `os.path.basename(self.command[0])` is `hermes` or `hermes.exe`** | the spawn's env |
| 5 | `services.py:942-965` (**source**) | `probe_runnable`: `shutil.which(parts[0])` only — names the searched PATH when absent | the activation answer, the readiness "runtime" item |
| 6 | `activation.py:342-354` (**source**) | `_check_runtime`: `first = command_parts(cfg.command)[0]`; on blocked → "Install the runtime: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash`" (`:36`) | the Exa activation door |
| 7 | `activation.py:357-374` (**source**) | `_check_home`: home dir, `config.yaml`, `skills/cogitate/` — the local provisioning target | `activate_exa.py --apply` |
| 8 | `backend/app/api/v1/external_agent_router.py:163-176` (**source**) | activation is the user's call; the answer **carries the probe** — `runnable: false` is reported, not refused | `POST /activate` |
| 9 | `domain/audit/integrity.py:325` (**source**) | `.hermes` is excluded from the integrity scan as the agent home | the audit |
| 10 | `cogitate.sh:521-522` (**source**) | `serve` sets `PATH="$HOME/.local/bin:$PATH"` — the PATH seam a `hermes` in `~/.local/bin` rides | the launch line |
| 11 | upstream `NousResearch/hermes-agent` (**source**, not run here) | official Docker image `nousresearch/hermes-agent` on Docker Hub; a `Dockerfile` and `docker-compose.yml` in the repo; docs `user-guide/docker.md`; state is one volume at **`/opt/data`** (maps to `~/.hermes`); CLI reached with `docker exec` | a Hermes container |
| 12 | measured on this host (**measured**) | `~/.local/bin/hermes` exists; `~/.local/bin/edge-tts` exists — the same user-level home the installer never provisions | this machine |

**The one-line question the bridge puts to a reader:** ACP is JSON-RPC over stdio, so the bridge is
transparent to the protocol — the *app* does not need to know where Hermes is. What it cannot do is
share the **home** by accident: the home is a path on the machine that runs `hermes`, not on the
machine that spawns the bridge.

## The bridge, and what does not cross it

**Figure key** — red: the defect · green: a closed seam or the recommendation · amber: the decision
point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  subgraph C["the app container"]
    direction LR
    EXA["Exa ACP client<br/>command = a relay"] --> CFG["config: command · cwd"]
  end
  CFG -->|"stdio JSON-RPC"| BR["ssh user@host hermes acp<br/>or docker exec -i … hermes acp"]
  BR --> H["a Hermes install elsewhere<br/>its own home: /opt/data or ~/.hermes"]
  subgraph L["left behind — do not follow the bridge"]
    direction LR
    L1["HERMES_HOME injection<br/>basename is not hermes"]
    L2["the probe<br/>checks the first token only"]
    L3["activate_exa.py --apply<br/>provisions the LOCAL home"]
  end
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class BR,H good
  class L1,L2,L3 bad
  class CFG choice
```
**Fig. 1 — the bridge carries the protocol and nothing else.** Green: the transport and the remote
home · red: the three things that key on a local `hermes` and will not see a relay · amber: the
command field that starts it.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — core image, relay to a Hermes elsewhere (recommended)"]
    direction LR
    A1["ssh host hermes acp<br/>or docker exec -i"] --> A2["remote home owns state · docs only"]
  end
  A ~~~ B
  subgraph B["OPTION B — a sibling Hermes container, one compose"]
    direction LR
    B1["compose: cogitate + hermes"] --> B2["the app mount shares /state/hermes<br/>as the container's /opt/data"] --> B3["probe must accept a relay"]
  end
  A ~~~ C
  subgraph C["OPTION C — bake Hermes into the image"]
    direction LR
    C1["no relay needed"] --> C2["a second runtime · version skew"]
  end
  style A fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style B fill:#16233a,stroke:#5b9bd5,color:#dbeafe
  style C fill:#20242c,stroke:#6b7280,color:#d0d0d0
```
**Fig. 2 — the options; A recommended, B the pre-wired shape, C already declined.**

| | A — relay from the command field | B — sibling Hermes container + compose | C — bake Hermes |
|---|---|---|---|
| what it removes | nothing from the image; the remote owns the runtime | the manual relay setup, for a two-container compose pair | the relay |
| where it breaks down | the home and the probe do not follow (Fig. 1) | the probe still checks the first token (`docker`); the shared-home mount must be stated; a second container to run | a second runtime, version skew, `hermes update` inside a container |
| agrees with earlier rulings | yes — Exa out of the core image; the command field is *the* seam ("pluralize later by pointing elsewhere") | yes, as a documented shape — not the default | no |
| cost | docs only — no app code | docs + a compose example; **the probe honesty fix** if the bridge is to read right | the whole Hermes lifecycle |

**1. Core image; the relay is set on the Exa page's command field (recommended).**
- **a.** `ssh user@host hermes acp` — needs a key and a hermes on that host; ACP rides ssh's stdio.
- **b.** `docker exec -i hermes-container hermes acp` — needs the docker CLI **and socket** inside the
  app container (a privilege grant), or the relay invoked from outside.
- **c.** `docker exec -i`/ssh into a Hermes container whose `/opt/data` volume is **the same volume
  the app provisioned** (the app's `.hermes` mounted there) — then the home is shared and
  `activate_exa.py --apply` provisions it as today.

**2. A sibling Hermes container beside the app (a documented compose pair).** The app's `/state`
volume, a Hermes service built from `nousresearch/hermes-agent` with its `/opt/data`, and the app's
Exa `command` set to the relay. Buys a pre-wired two-container shape; costs a second container and
the probe fix below.

**3. Hermes baked in** — declined (page 1).

**Recommendation: A, staged.** Stage 1 is documentation: the README / dev note says Exa needs a
runtime and names the relay commands and the home caveat; nothing in the image changes. Stage 2, only
if a bridge is adopted, is the **probe honesty** item: `probe_runnable` and `_check_runtime` should
not report a relay's first token (`docker`, `ssh`) as *the runtime* — or should say *what* they
checked (a relay command answers a different question than a local binary).

**RULED — A, staged (2026-12-18).** The user's words: *"we are going to leave hermes outside for
now. as you say, ACP gives us a pluggable architecture. People with hermes already installed have
options for installing Cogitate, tarball or git cloning. first we need to get it set up then wire it
together. Maybe we can simplify the wiring and document it properly so a user with Hermes installed
can figure it out."* And on the longer view: *"if the user has hermes (or their agent) available,
then hermes can handle the wiring jenga. If the user does not want Hermes et. al. there is little to
hook up."* **B is deferred** (the canonical two-container shape, not now); **C stays declined**.

**The dependency is on ACP, not on Hermes.** The client is a generic ACP JSON-RPC client —
`initialize → session/new → session/prompt → session/close` (`services.py:5-19`: *"the thin-ACP-client
pattern: we do NOT reimplement an agent; we drive an external one"*) — and ACP is an open protocol
(Zed's Agent Client Protocol) whose registry lists many agents (Gemini CLI, Claude Agent, Codex,
goose …). Hermes is the **reference adapter**; the Hermes-specific parts are the default command, the
`HERMES_HOME` isolation gate (`services.py:565-568`), the install hint (`activation.py:36`) and
`activate_exa.py`'s provisioning of the Hermes home layout. Everything else is the protocol.

**One topology nuance for the docs.** A **host install** (tarball or clone) beside a host Hermes is
zero wiring today: the default command is `hermes acp` and `serve` puts `~/.local/bin` on `PATH`
(`cogitate.sh:521-522`). A **container** is the one place a host Hermes does not just answer — the
container cannot see the host's `~/.local/bin/hermes` — so the container's paragraph says *Exa is
inactive; bring a runtime through the command field (a relay)* and does not promise the same
zero-wiring.

**Provisioning shapes considered and rejected** (so the next reader does not re-open them):

| shape | why it lost |
|---|---|
| `docker exec` install into the running container | lands in `~/.local/bin` + `~/.hermes` on the container's writable layer — **lost on `docker rm` / image upgrade**, so the "not on PATH" door silently returns; also needs `git` in the image (the installer clones; `curl` is already there for `serve`'s health wait) |
| install into the state volume (`HERMES_HOME=/state/…`, persistent `HOME`) | survives upgrades but binds the runtime to the image's glibc and to PATH/HOME wiring across the volume — a fragile recipe to document |
| a baked flavour (`WITH_HERMES=1`, or a `:<version>-exa` tag) | ships two products on one version number; a Hermes update needs a new Cogitate image |
| a sibling Hermes container + compose | canonical later (B), not now: a second container, a relay, and the probe fix |
| Cogitate's own Hermes-like harness for Exa | a full agent runtime — harder than it looks; the ACP port keeps the door open |

## What is already settled (do not re-litigate)

- **Exa ships INCLUDED and INACTIVE**; activating it is the user's decision
  (`external_agent_router.py:163-176`), never an install side-effect.
- **Exa is out of the core image** — the user's pick (2026-12-17).
- **The command field is the seam** — `command` is shlex-split at spawn, `cwd` is the backend's own
  when empty (`schemas.py:85-90`); "Hermes-first; pluralize later by pointing elsewhere."
- **The home is state, not code** — `HERMES_HOME` is isolated per install when the binary is
  `hermes`; the provisioning script writes the local home (`activate_exa.py`).
- **Deliberately out of scope:** the ACP protocol itself; a non-Hermes ACP agent; Hermes' own
  configuration (model, keys) — the remote home owns it.

## Where the work would live if this is taken up

Stage 1: `README.md` and the container dev note — the runtime sentence and the relay commands, with
the home caveat. Stage 2 (if taken): `services.py:565-568` and `:942-965`,
`activation.py:342-354` — the probe reports what it checked; its tests live in
`backend/tests/unit/test_external_agent*.py`.
