---
title: Issues
type: atlas-index
category: issues
order: 1
confidence: high
created: 2026-10-10
updated: 2026-12-26
tags: [type/index, domain/issues]
---

# Issues

Problem records written to be READ WHILE WORKING: what is wrong, the evidence that shows it, the
options, and the ruling that closes it. A page here is meant to be open in a browser tab beside the
code, not filed away.

**This section is the wiki's sanctioned history surface.** Everywhere else is as-is — current state
only, no dates, no "it used to be". An issue is the opposite: it records what was measured, what was
tried, and what was decided, because the next reader hitting the same problem needs exactly that.
Its sibling surface is [[dev-notes/known-issues|Known Issues]].

## How a page is written

**A page is one decision thread** — one mechanism, one ruling. Several symptoms of one mechanism belong
on one page; a second mechanism, or a second ruling on the same one, gets its own. Name the problem in
the title, put **Status** first, then the evidence with `file:line`, then the options and the
recommendation. Diagrams are mermaid fences — the viewer renders them theme-aware. Draft in the
untracked notes, land here.

**The folder is the status.** An open page — OPEN, or RULED and waiting to land — sits at the top of this
section. A resolved one (the ruling landed, or measured and closed as not-a-defect) moves to
`resolved/<arc>/`, grouped by the arc that produced it, the same arc key a roadmap archive uses. Resolved
pages stay readable and indexed; they do not accumulate in the working folder.

**A page is written for the decision in front of us.** The queue is a local backlog, one item
per pending ruling with its measurement; a page is spent when we take one up. Several open pages at
once is a sign the previous arc was cut one step early.

**One home per status.** This index carries each page's status and is the ONLY place it is repeated —
the Site Index links this section, never its pages.

## In flight

- [[issues/cold-tail-stopping-rule|The cold tail is 388 pages, and 36 of them have no reader]] — **RULED — A** *(2026-11-30)*.
  Of **456** pages with a code pointer: **5** at 11+ commits, **36** at 3–10, **388** at 1–2, **27** at 0.
  **36** of the tail have no inbound wikilink, and **73** pointers name a directory (so 416/456 "stale by git"
  is an upper bound). Recommendation: **A** — area sweeps with the stopping rule written down: every page ends
  with `verified:` or a stated reason, `atlas/api` rides B4, the 36 no-reader pages get a stated state. *D5.*

- [[issues/embedding-model-three-facts-one-transport|The embedding model — three facts, one accepted transport, and a choice the install hands to you]] —
  **OPEN — needs a ruling.** An install with no embedding model reports `no embedding model: indexing and
  search are off` (measured: **0** documents, 0 bytes), while a working one holds **506 documents / 3,527
  chunks** at width **768** *and* reports `embedding_model: null` — the index outliving the configuration that
  built it. The three facts live in three homes (the candidate's row for the address, the candidate for the
  model, a **ten-entry** width table for the width), and a model outside that table is **reported, never
  guessed**. The transport narrows the choice more than the provider list suggests: the app speaks Ollama's
  `/api/embeddings` and `/api/embed` at three call sites and `/v1/embeddings` **nowhere**, so a llama.cpp
  server (which serves `/v1/embeddings` only) and the hosted vendors are a small client this app does not
  have. Recommendation: **A now** — ollama and `nomic-embed-text` (768, 261.6 MB) on the box, keyless — and
  **C as its own item** — the `/v1/embeddings` client, which unlocks this box's llama.cpp and every hosted
  vendor at once.

- [[issues/seven-levers-one-stable-reading|Seven parked levers, and the set holds one stable reading for them]] —
  **OPEN — needs a ruling.** The reporter arc parked seven levers; the bench holds 3 jobs over **2** of the
  charter's six axes, and the levers land on the four axes with no job. Measured against the instrument's own
  band: the set prices **one** lever outright (the brief — a 15 % band), **one** as a ceiling (verification,
  `rounds` swings 3× on an unchanged job), **one** on half its effect (detail levels — the cost half rides the
  only 0 %-spread quantity, the coverage half is untested), and **four** not at all. The lever step 4's plan
  proposes — the cap's size — is not on the list: it landed (`fab3f6b3`) and no fixture's fact sits past a
  6.4 K head window. Recommendation: **B, staged** — write the free `churn`-axis job, land detail levels, read
  one announced run of four jobs.

- [[issues/packaging-followups-three-implicit-answers|The packaging follow-ups — three answers the install leaves implicit (the chat service, the character tag, the desk's source key)]] —
  **OPEN in part — Seam 1 LANDED (`fe1274d` … `ffbafbb`); Seam 2 LANDED (`3450ebf`); Seam 3 needs a ruling.** Three seams the
  packaging arc left open, all one choice — does the host write its answer into the record, or does each
  record-holder derive it again? **Seam 1 (the install's chat service) is ruled and built:** a package
  declares its model need (`requires.model`, format 1.2), the install matches it to this installation's
  offers with `--provider/--model` overriding it and a miss refused before any claim, and the POST
  (`self-test <key>`) proves the matched model — the contract is `wiki/dev-notes/design/packaging.md`.
  **Seam 2 is ruled and built:** annotated `v1.0.0` on both character repos, pushed, and the lockfile
  records the ref when an upgrade's content is already installed (`present — recorded ref`); both
  installed agents carry `ref: v1.0.0`. **Seam 3 is open:** the desk's `canonical_source` folds a path and a URL apart
  (the desk lowercases only, the host resolves a local clone to its origin URL).

## Resolved

- [[issues/resolved/message-center/message-center-browser-local|The Message Center is one browser's queue, not the record — a months-old toast queue re-announces, and Clear all is one unconfirmed press]] —
  **LANDED — `688956e`, `6264938`** *(ruled 2026-12-19, A: browser-local, no backend messages table — the logs
  keep durability)*. The center is `messageStore` in `localStorage['cogitate-messages']`, cap 500 — there is
  no messages table; the durable record is `logs`, `workflow_execution_history`, the products. The copy now
  says "this browser", Clear all and Delete selected confirm, the "record" wording is gone, a toast-queue
  entry older than 7 days is dropped on write and on read, and the StrictMode double poll emits once.

- [[issues/resolved/container-image/container-image-the-map|A container image for a new user to try — the map of the pieces, and the boundary it draws]] —
  **LANDED — `7daac1a`, `046ec5c`, `283f470`** *(ruled 2026-12-18: A; "same as the tarball does for now we can leave that for a post-install configuration")*.
  The family's front door: this map plus four decision pages. The app is two processes over SQLite files in its own
  tree; three reaches are not code — Hermes (Exa's `hermes acp`), the `edge-tts` CLI (keyless TTS, off by default), the
  whisper bridge (system `python3`) — and GitHub serves CI, tags `v0.1.1..v0.1.5` and a release tarball + `.sha256` from
  `./cogitate.sh release`, with **no image build**; the tree's only Dockerfile is stale (`backend/Dockerfile`:
  python:3.12, `EXPOSE 5555`, `CMD python main.py` — prints hello). **The image is core-only** — the three runtimes
  stay outside through their seams; `edge-tts` left out (post-install configuration), Hermes out, LLM endpoints on the
  host.


- [[issues/resolved/container-image/one-port-what-serves-the-bundle|One port — the bundle is served by vite preview through serve, or by nginx in front]] —
  **LANDED — `7daac1a`** *(ruled 2026-12-18: A)*. `./cogitate.sh serve` runs uvicorn `:8000` + `npx vite preview --strictPort` on
  `:5173` (proxying `/api` with ws + `/static`) — the seam the systemd unit already runs — carrying Node 22 and
  **740 M** of `node_modules` (vite and both config plugins are devDependencies imported at config load) against
  **40 M** of `dist`. `serve` is the ENTRYPOINT; nginx (B) and uvicorn-serves-dist (C) are not built.


- [[issues/resolved/container-image/where-the-container-keeps-its-state|Where the container keeps its state — one volume, a symlink farm, and the re-rooting trap in DATABASE_URL]] —
  **LANDED — `7daac1a`** *(ruled 2026-12-18: A)*. State is two root DBs (`cogitate.db`, `checkpoints.db`, each with `-wal`/`-shm`),
  six state directories and `.env`. SQLite follows a symlinked database and writes `-wal`/`-shm` beside the target
  (**measured**); `DATABASE_URL` is **not** a state seam — `Paths.from_settings` re-roots **29** fields including
  **10** tracked trees (**measured**). One `/state` volume, seeded and wired by the entrypoint.


- [[issues/resolved/container-image/what-the-image-pins-and-how-it-publishes|What the image pins, and how a tag becomes an image — the GitHub interface, round two]] —
  **LANDED — `7daac1a`, `046ec5c`, released 0.1.6 (`9a0677e`)** *(ruled 2026-12-18: A, a–d; first image on the next normal release tag)*. The pins already in
  the tree: Python 3.14 via `.python-version` and uv, `uv.lock` frozen, Node 22 and `package-lock.json` (`npm ci`);
  added: a base-image digest and a tag-equals-version check. `node:22-slim` by digest with uv's Python; multi-stage
  build; a tag-push workflow pushing `ghcr.io/developer-pat/cogitate:<version>` + `:latest`; the stale
  `backend/Dockerfile` removed. The gate before `:latest` moves: local exercise → Docker-only clean-room run →
  tag-triggered CI build + smoke + anonymous pull-back.


- [[issues/resolved/container-image/exa-without-hermes-inside|Exa without Hermes inside the image — a stdio bridge, and the two things that do not follow it]] —
  **LANDED — stage 1: `7daac1a`, `283f470`, `0b96e34`** *(ruled 2026-12-18: A, staged — "we are going to leave hermes outside for now … simplify the wiring and document it
  properly so a user with Hermes installed can figure it out")*. Exa spawns an ACP agent over stdio from the `command` field
  (the protocol is Zed's ACP — Hermes is the reference adapter); a host install beside a host Hermes is zero wiring, a
  container's Exa stays inactive until a runtime is supplied through the command field. **Deferred:** the sibling Hermes
  container + compose. **Rejected:** `docker exec` install (lost on container replace), volume install (fragile across
  upgrades), baked flavour (two products, one version), an own agent harness (a full runtime; ACP keeps the door open).
  Stage 1 is the documentation; the probe honesty fix (`probe_runnable` checks only the first token) waits until a relay is
  adopted.

- [[issues/resolved/chat-reliability/chat-reliability-one-probe|Chat reliability — the failures are the models, and only a failed turn says which model works]] —
  **LANDED — `e9f3a25`** *(ruled 2026-12-18, C: no check is built, the wording only)*. The readiness copy
  now says *configured, not verified — no call is made* (`readiness.py:179`); the proposed **Roll Call**
  was ruled a convenience, not a new fact — chatting with the agent already exercises the path. The
  turn's guards hold (turn lock, error classification, the blank-reply test, the local served-model
  default); failures found along the way — the `:free` refusals, the Ling degeneration (caught now),
  two turns in one session, the empty local model id (settled), and the Bonsai `-np 1` contention
  (measured: a queued call blocks and does not fail fast).

- [[issues/resolved/atlas-detour/team-toolbox-flow-cannot-assign|The team toolbox flow cannot assign anything — a toolkit id goes to the tool route, and the schema refuses the source]] —
  **LANDED — `d3eb420`** *(ruled 2026-12-07: "Both look like option B — the recommended.")*. "Add toolboxes"
  posts a toolkit id as `tool_id` with `source_type: 'toolbox'`: the schema answered **422** and, spelled
  `direct`, the domain service **400** — into `console.error`, over a `team_tools` table with **0 rows**. Now
  `POST /teams/{id}/toolboxes` expands the toolkit's `collection_items` into one row per tool carrying the
  toolkit as `source_id`, and `DELETE /teams/{id}/toolboxes/{collection_id}` removes the set as one act. The
  page groups the result into one entry per toolkit with a **Remove toolkit** action, toasted either way.

- [[issues/resolved/atlas-detour/system-diagnostics-client-has-no-consumer|The system-diagnostics client is 402 lines nothing imports — and three of its five calls disagree with the live API]] —
  **LANDED — `1bbbe1d`** *(ruled 2026-12-07: B, kept as the MANUAL surface — Exa's automatic init sweep is a
  separate mechanism, off and provider-dependent)*. The only reference was a type-only import, so the 10 s
  poll never started; the history route did not exist and two reads used a `data` wrapper the responses do not
  carry. The client now feeds a **Diagnostics** tab on the Debugging page (metric cards + **Run diagnostics**
  + results), owns no constructor side effect, and the three broken methods are deleted rather than repaired.
  Measured live: three cards and a pass/pass/pass run.

- [[issues/resolved/atlas-detour/create-new-collection-creates-nothing|"Create new collection" creates nothing — the Add to Collection modal's one offer ends in onClose]] —
  **LANDED — `f0c445e`**. The modal offered **Create new collection** exactly where a reader had found
  nothing to add to, and the button called `onClose()` while the typed name was discarded, under a comment
  claiming creation was "handled elsewhere" — no caller created. It now creates with the **entity's own
  type** (the list filters the collection's `entity_type`, so any other type would be invisible to the modal
  that made it), adds the entity — idempotent server-side — and refetches, so the row lands under *Already in
  these collections*. Two failure sentences for its two steps; the modal's first four tests. Filed, not
  taken: `create_collection` has no duplicate-name guard, so the form can make two collections with one name.

- [[issues/resolved/atlas-detour/pipeline-config-tab-sends-nothing|The Pipeline Config tab sends nothing — four selectors, and a memory row that shows the wrong profile]] —
  **LANDED — `bd5a173`** *(ruled 2026-12-04: "Option A looks good.")*. Four strategy selects and a profile
  picker wrote a `PipelineConfig` into the page's own `useState` and nothing read it, while the memory row
  wrote `memory_manager: 'default'` for a profile whose turns run `noop` (profile 8 → memory profile 2,
  carried by Bob and Lois). What does reach a turn is the profile row, read by both chat paths — so the
  finding was **P1, not P0**, and the proposed `stateless → noop` mapping would have mapped the profile's
  *name* (the tab's option lists already matched the four registries 4/4/3/3). **A, staged:** the tab is now
  an **Inspector** — the profile picker fills four read-only rows, the memory row reads the linked memory
  profile's strategy, the copy stops promising configuration, and the four selects, Reset to Defaults and a
  tip promising a nonexistent chat-header toggle are gone, with the folder's **first test** pinning the
  memory row. Filed, not taken: `CognitiveProfilesTab`'s context-builder list is **3 of 4**, so saving
  `system-admin` or `chat-skill` silently resets it; and `memory_profiles.strategy` is an unvalidated free
  string with two different failure modes per path.

- [[issues/resolved/wiki-corpus-triage/stub-label-is-a-page-kind|Sixty-one stubs, forty-nine of them working index pages]] —
  **LANDED — `c15d2c0` `715f51b`** *(ruled 2026-11-30: "D2 Option A, label by kind")*. `confidence: stub`
  was doing a page kind's job: of 61 stubs, 49 were working `atlas-index` pages whose child list the census
  already checks, 12 were short `dev-notes` leaves, and **none** had a dead target. Rule: an index takes `high`
  + `verified:` from the inventory check (39 did), a leaf takes one read (12 verified, real corrections on
  most — dead routes, a nonexistent column, a silent fallback that is loud, two modules that never existed);
  the 10 incomplete indexes are `medium` until B5 regenerates their lists. Frontmatter stubs **61 → 0**.

- [[issues/resolved/wiki-corpus-triage/api-atlas-names-endpoints-nothing-checks|The API atlas names 439 endpoints and nothing checks one of them]] —
  **LANDED — stages 1 and 3 (`0859c4c`, `dcbafd6`) + the completeness pass** *(ruled 2026-11-30, A staged)*. **439** endpoint rows over 42 pages against **518** live `/api/v1` routes:
  **179** exact, **256** mount-unverified (router-relative), **4** name no route — the whole
  `/api/v1/messages` family, a router that does not exist. `gen_api_atlas.py` writes `wiki/api-atlas/`
  (absent), and the gate checks a page's `path:` file, never a claim. Recommendation: **A, staged** — build
  the mount-aware differ from `app.openapi()`, fix what it names, then repair or retire the generator. *D4.*

- [[issues/resolved/ci-gate/seven-ways-the-ci-gate-lied|Seven ways the CI gate lied — the green tick, the cancelled check, and the test that measured the developer]] —
  **CLOSED — five of the seven landed; two banked** *(an IRR: the report over one arc's CI failures, not one
  mechanism)*. Eighteen pushes to `main` in six days returned **5 green, 5 red and 8 cancelled**, and none of the
  words was a verdict about the code: `frontend` ran no linter while #19 merged a rule change behind its green
  tick; `cancelled` covered a superseded push, a job killed at its own 30-minute cap (**6** kills, the worst run
  **138.4 minutes**) and a stall that reported nothing — and the same job outcome reached the page as `failure`
  twice because the *frontend* job failed first. A red job's whole log was `EXIT 1`; the seven failure names lived
  in the artifact. Landed: the per-test cap that named the hang (`71f4bea`, `47a6c59`), the machine-dependent
  refusal stubbed at the seam the code calls (`591ebb0`, `4c9f7e8`, `f94516f`), the millisecond timestamp that was
  a real bug and not a flake (`bf793e2`), and the bump-is-a-migration rule (#16's **142** findings, #24's fastapi
  `_IncludedRouter` and its **7** failing observers). Banked, and named on the page: the lint step itself, and the
  runner printing no failure name to stdout.

- [[issues/resolved/github-release/the-check-reads-its-own-process-path|The check reads its own process's PATH — one install, two verdicts, and two capabilities that vanish]] —
  **LANDED — `46845da`** *(ruled 2026-11-21: "let'sgo with C", stage A; stage B measured and not taken)*. The app
  resolves two binaries by name — `hermes` (Exa's runtime) and `edge-tts` (speech) — and both live in
  `~/.local/bin`, which never reached the backend: `cogitate.sh:251-259` launched uvicorn with
  `setsid env -u CORS_ORIGINS …` and no PATH term, so the process inherited its starter's. Measured on ONE
  clone at `a3e1ccc`: after `restart` from a login terminal the readiness check read Exa's runtime **`ok`**;
  after `restart` over an SSH non-login shell the same files read **`optional`** — *"'hermes' is not on PATH"* —
  and that process could not spawn Exa at all, since the spawn gate is the same `shutil.which`
  (`services.py:860`). `ready` never moved (`counted: false`), which is why the headline number was silent.
  **A** — the launch line sets `PATH="$HOME/.local/bin:$PATH"` — proven A/B/A on the frozen guest: `optional`,
  the term, `ok`, the revert, `optional`. **B** (an in-process resolver, so a start that bypasses
  `cogitate.sh` is honest too) measured and not taken: 0 docs mention PATH and 0 tests touch the launcher.

- [[issues/resolved/github-release/one-turn-answers-twice|One turn answers twice — the server replaces the answer, and the wire never says so]] —
  **LANDED — `3737198`** *(ruled 2026-11-20: "let's go with A+B", and "brevity never earns a call")*. Measured:
  *"Bob, one word: ready?"* was answered `Ready.`, the conduit routed HYBRID on **brevity alone**
  (`content_len=6`, six of the eight profiles are `hybrid`), and a second **6,086-token** prompt answered
  `Ready.` again — the bubble read `Ready.Ready.` while the saved row held `Ready.`, because the server
  REPLACES the answer at four sites and the wire never said so. **A**: a lazy `delta.replace` frame before
  every superseding pass's first content chunk, the client resetting its accumulator (a pass that writes
  nothing clears nothing, so the empty-deep case needs no re-send). **B**: `is_short` is gone — a short answer
  that answers is a complete answer; intent (`DEEP_KEYWORDS`) or an answer cut at the output budget
  (`finish_reason == "length"`) earns the second call. The same class sat on the main loop's rounds, so a
  tool turn's narration now clears when its answer arrives. Control run: disabling the frame fails exactly
  the three supersede tests, one of which reproduces `Blue.Blue.`.

- [[issues/resolved/github-release/example-env-file-vs-the-config-surface|The example environment file names 30 keys against a surface of 50]] —
  **LANDED — `a77ea63e`** *(ruled 2026-11-18: "let's go with C")*. The app reads **50** environment keys (42
  `Settings` fields, all defaulted, plus 8 reads that bypass `Settings`); the shipped `.env.example` named
  **30**, of which **22** landed on a key something reads and **8 were dead or misspelled** — including
  `LANGFUSE_TRACING_ENVIRONMENT`, which the app does not read, while `LANGFUSE_ENVIRONMENT`, which it does, was
  absent (measured: the documented name yielded `''`, the real one `'production'`). **26 keys the app reads were
  named nowhere**, the README promised "a complete list … including … encryption configuration" while
  `COGITATE_ENCRYPTION_KEY` was in none of the three files, and **no check existed**. **C, staged**: the dead
  names and the over-claim went first, then `.env.example` became generated from `Settings` by
  `scripts/dev/generate_env_example.py`, `--check`ed in the pre-commit hook and the flat-tree gates. The landing
  exposed a **second defect in the same seam** — `Settings` resolved `.env` against the cwd, so configuration
  actually arrived through litellm's import-time `load_dotenv()`; now anchored to `BASE_DIR`.

- [[issues/resolved/github-release/script-catalog-check-no-cadence|A generated catalog, a checker with no cadence, and a stamp that would fail it every day]] —
  **LANDED — `ee422bfa`** *(ruled 2026-11-18)*. `wiki/docs/script-catalog.md` is generated and its `--check` is
  correct — 0.79 s, exit 1, and it catches a one-word docstring edit — but **nothing called it**: no hook,
  sweep, test or structural gate. On a clean tree it was already stale again, and the whole diff was one line,
  because the builder stamps `updated: date.today()` (`generate_script_catalog.py:198`). **C, staged**: the
  comparison normalises that one line (deriving the stamp from git breaks in the flattened tree the gate exists
  to clear), the check runs as a pre-commit hook, and `verify_flat_tree.sh` gains the row. The rejected options
  stay on the page with why they lost.

- [[issues/resolved/github-release/atlas-phase1-gate-cannot-run|The atlas Phase-1 gate cannot run, and the claim it made has no heir]] —
  **LANDED — `7fc54da2`** *(ruled 2026-11-18)*. `scripts/core/check_atlas_phase1.py` hardcoded
  `~/Projects/cogitate/wiki/ui-atlas/pages`, a directory that stopped existing when the atlas moved, so it died
  with `FileNotFoundError` before checking anything (**measured**); nothing called it and no test named it. Its
  stale-name half is genuinely covered (`check_atlas_validation.py:34-41` carries the same six patterns, run by
  the sweep, the flat-tree gates and a test); its coverage half — does every page have a doc, is any doc a stub
  — has no owner, and the tree moved under its hardcoded 28-name list (2 names gone, 21 docs unlisted). The
  page went; the coverage claim is filed as its own `needs-defining` item.

- [[issues/resolved/availability-bridge/is-this-provider-up|"Is this provider up?" — five answers, one channel, and no bridge]] —
  **LANDED, all four seams** *(the user's rulings, 2026-10-14)*: the app answers *"can this provider
  answer right now?"* in **five** unconnected places (the probe memo, a failure-count monitor nothing
  feeds, a 30-second browser poll that mis-reads it, a browser gate that keys off the resulting
  `undefined`, the sweep's config-only provider check) while the channel that reaches the user —
  `publish_warning` → SSE → every open tab — published only *after* a turn had already failed. The
  bridge built the missing one, in four seams: **which end failed** (`b25b3f17` — the probe names the
  class instead of collapsing every failure into *"the provider did not answer"*), **a connection verdict
  DERIVED from calls the app already makes** (`f459cedf` — one answered call proves the path works, while
  blaming the connection takes two distinct destinations silent the same way), **a state CHANGE as news**
  (`099eea87` — one rule, three producers; the first sight of a problem speaks, and a cloud failure under
  a dead connection is the network's story rather than the provider's), and **the idle poll**
  (`9ee70c74` — this machine's own rows, loopback only, so a timer puts no packet on anybody's network).
  The constraint that shaped the whole thing is the user's: the app may run on **somebody else's
  network**, so the bridge adds **zero network access of its own**, and while idle it sends **nothing that
  leaves the machine** — *"we notify when WE have a problem. We don't go looking for them."* The page also
  records the five answers it did **not** fix (the monitor trio and the sweep's config-only check are
  filed, not deleted) and the two leads its own work raised.

- [[issues/resolved/input-budget/next-focus-selection|The next focus — two lists that disagree, and three candidate premises that did not survive measurement]] —
  **RULED — the next arc is THE INPUT BUDGET** *(the user's words, 2026-10-12)*: what the app accounts for
  against what it actually sends. The selection itself was IRW'd — nine candidates measured, three premises
  falsified (the deep agents' memory chain IS wired; the path-locator sweep has **2 hits left in one file**;
  *"seed the LLM Wiki"* describes a corpus that already exists) — and four of the project's six stated
  priorities have no item at all. The arc opens on the finding that the budget counts each history message's
  `content` alone while the **tool schemas**, the **replayed `reasoning_content`** and the **in-turn tool
  results** ride along uncounted: measured at **35K–65K** tokens against a 12,800 threshold and a 16,000
  ceiling. Nothing has been decided beyond the focus — the roadmap is the arc's first work.
- [[issues/resolved/embedded-service-literals/Embedded Service Literals Index|The embedded service literals arc]] —
  **9 pages, all ruled and landed**: the embedding family's address half and model half, the `ollama_cloud`
  row's two API roots, the agent import's service, the two this arc's own landings filed — the embedding
  configuration that did not reach a running process (`3e7e067e`, `5508c9a7`) and a duplicated agent that was
  a partial clone (`9fdf1435`) — the provider addresses, refused and de-duplicated in two landings
  (`458d8462`, `a7f41276`), and the litellm provider mapping, given one home in two stages (`0f532be6`,
  `7990716a`), all on 2026-10-12.
