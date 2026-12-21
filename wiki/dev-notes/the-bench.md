---
title: THE BENCH
type: dev-note
path: scripts/bench/
created: 2026-12-20
updated: 2026-12-20
verified: 2026-12-20
confidence: high
tags: [type/dev-note, domain/testing, domain/measurement]
---

# THE BENCH

`scripts/bench/` is the instrument that prices a change to the reporter agents' process: a fixed,
versioned job set issued through the app's own chat endpoint against a real agent, judged by a
mechanical check, read per call, and compared against a measured band.

**It is not a pytest test and never joins the suite** — neither deterministic nor free. It is not a
model-quality leaderboard, and never a mock (a mock measures the mock): it measures the PROCESS —
what a turn costs, what it re-sends, what it fetched, and whether the answer carried the facts its
own sources hold.

The turn's own accounting (the `TURN ACCOUNT` line, the prompt's composition, the output budget)
is [[dev-notes/agents/turn-limits-and-budgets|Turn Limits and Budgets]]; this page is the
instrument that reads it. The script inventory entry is
[[dev-notes/api/scripts-guide|Developer Scripts Guide]].

## The contract

**The job set** is `scripts/bench/jobs/*.json`, one JSON fixture per job:

| field | what it says |
|---|---|
| `id`, `why` | the job's name, and what it prices (printed by `--list`) |
| `axis` | the census dimension it covers: `{size, kind}` today |
| `agent` | the real agent it runs as, resolved by name through `GET /api/v1/agents` (all three name `Bob`) |
| `state.assignment` | the notebook state it asks for — every fixture says `fresh` |
| `message` | the turn exactly as a user would send it |
| `budget` | the ceilings: the gates and the alarm (below) |
| `check` | the mechanical pass: `type: contains_all`, `needles`, `case_sensitive`, `min_answer_chars`, `require_fetched` |

**The set** is three jobs. Each declares the census axis it covers — `scan-1-source` is `size` 1,
`scan-5-sources` is `size` 5, `report-must-explain` is `size` 5 with `kind` `report`; the driver
records the axis on the row and prints it in `--list`, and nothing requires the set to cover any
list of axes. What the set does and does not cover, and which levers no job can price yet, is
[[issues/seven-levers-one-stable-reading|the open issue on the parked levers]].

| job | axis | what it prices | needles | rounds ceiling |
|---|---|---|---|---|
| `scan-1-source` | size 1, scan | the floor — the fixed cost of a turn that reads one page | 2 | 6 |
| `scan-5-sources` | size 5, scan | the marginal cost per source | 5 | 10 |
| `report-must-explain` | size 5, report | the same five sources asked for a report — the depth delta against `scan-5-sources` | 5 | 8 |

**The check is mechanical and carries no answer key.** A needle is a fact only that job's own
sources hold (a county, a founding year), so an answer written from the model's memory fails.
`min_answer_chars` is a SHAPE gate — without it a report prompt answered like a scan would pass the
facts and make depth look free. `require_fetched` requires every URL the message names to appear in
a successful fetch result, so "five sources" means five sources. There is no judge, no second
model's opinion and no mock anywhere.

**One run costs real paid turns at the agent's own model.** The driver's announcement counts 2–3
provider calls per job — 6–9 for the three jobs — and stops unless `--go` is on the command line.
That estimate is the floor, not the bill: the six runs in `data/bench/` took 9–17 provider calls
for one run of the set (79 calls over the six). Per job the measured rounds are 2–6
(`report-must-explain`), 3–4 (`scan-1-source`) and 4–8 (`scan-5-sources`).

**Run it from the project root.** The driver refuses a tree without `backend/`; the log, the
database and the endpoints are resolved from where the app runs, and the driver's paths are
cwd-relative.

## The modes

| command | what it does | cost |
|---|---|---|
| `--list` | the jobs, their ceilings and needle counts, the `why` line | free, no network |
| `--check-fixtures` | reads each job's sources over HTTP and reports whether its needles are still there (exit 1 with the missing ones) | free, network reads, no LLM |
| `--measure-band` | min / median / max / spread / n per job and metric over every run on disk; writes `data/bench/band.json` | free |
| `--run` | prints the jobs and the provider-call estimate, and stops | free — this is the announcement |
| `--run --go` | issues the turns | the agent's paid calls; `--go` is the consent, per run |

`--diff data/bench/baseline.json` prints each job's delta against a stored baseline (the decompose
below); `--save-baseline` stores the run as `data/bench/baseline.json`; `--jobs a,b` runs a subset;
`--run-id` names the run folder; `--sleep-between` (default 2 s) keeps the turns' log blocks
separable. `--base-url`, `--log-file`, `--jobs-dir` and `--runs-dir` point the driver elsewhere.

**The artifacts a run leaves** under `data/bench/<ts>/` (untracked — local evidence, never
committed):

| file | holds |
|---|---|
| `rows.json` | one row per job — the report is rendered from these |
| `report.md` | the comparison table and one block per job |
| `answers/<job>.md` | each answer whole — a FAIL nobody can read is a FAIL nobody can explain |
| `pre-state/` | the notebooks the run MOVED aside to give its jobs a fresh state |

## How to read a row

### Per call, not per turn

A row is read off the app's own log lines for the turn (`backend/logs/app.log`). Two horizons:

| line | horizon | what it carries |
|---|---|---|
| `🧮 TURN ACCOUNT` | once per turn, in the turn's `finally` — after the last frame the client saw | `provider_calls`, `paths`, `tools_offered`, `tool_calls`, `tool_calls_blocked`, `tool_failures`, `tokens_in` (the SUM over calls), `tokens_out`, `tokens=reported\|estimated\|mixed\|none`, `elapsed_s` |
| `📐 PROMPT ACCOUNT` | once per call, before its stream | the app's own ESTIMATE of the prompt's composition: total measured, system, history, tool results, tool schemas, replayed reasoning, counted-by-trim, the ceiling and the soft |
| `📊 STREAM COMPLETED` | once per call | the usage THIS call reported: `prompt_tokens`, `completion_tokens`, chunks, chars, finish_reason, truncated |
| `✅ LLM STREAM OPENED` / `📦 FIRST CHUNK RECEIVED` | once per call | the per-call spine |
| `📡 LLM REQUEST START` | **once per turn** | `messages_count`, `tools_count` — the FIRST call's |
| `💰 EFFECTIVE OUTPUT BUDGET` | once per call | `max_tokens_sent`, `reason`, `declared` |
| `🔧 TOOL CALL START` / `✅ TOOL EXECUTION SUCCESS` | per tool call | the tool name and the result preview (fetches are counted from it) |
| `Jina Reader: fetched '<url>' (N chars` | per handler fetch | the page the reader pulled |
| `Jina Reader: capped '<url>' to N of M characters` | per capped fetch | what actually went into the prompt |

The driver opens a per-call record on a `PROMPT ACCOUNT` or a `STREAM OPENED` and closes it on
`STREAM COMPLETED`; a second `PROMPT ACCOUNT` on the same record opens the next call.

**A job's input cost is `rounds × the prompt it re-sends`.** `tokens_in` is the turn's sum — every
call's prompt added (`TurnState.input_tokens`). One total cannot say which side moved, so
`decompose()` splits a change in `tokens_in` into a rounds effect and a prompt-size effect. Depth
shows in `answer` and `tokens_out`, never in the input price: a longer answer is one bigger call,
while a scan that re-reads pays for every round.

### The gates, and the alarm

`budget_verdict()` is the one home for the comparison. A fixture's `budget`:

| key | sits on | kind |
|---|---|---|
| `rounds` | the turn's `provider_calls` | gate |
| `schemas_max` | the most tool-schema tokens any one call carried | gate |
| `system_max` | the most system-prompt tokens any one call carried | gate |
| `capped_chars_per_fetch` | the largest capped passage one fresh fetch put in the prompt | gate |
| `capped_chars` | the capped chars over the whole turn | gate where a fixture sets it |
| `tokens_in_alarm` | the turn's `tokens_in` | **ALARM** — the row says so, and says why |

**Why the split.** Measured over the runs of the unchanged jobs on disk (the band, below):

| quantity | range over the runs | spread |
|---|---|---|
| `tool_schemas` per call | 3,560 on every tool-bearing call (74 of 79); 0 on a call that sends no tools (5 of 79) | **0%** — `schemas_max` is 3,560 in every row |
| cap per fresh fetch | 24,301–24,302 chars | **0%** |
| `system` per call | 2,206–2,596 across the three jobs (7–15% within a job) | near-constant |
| `rounds` (`provider_calls`) | 2–8 | the agent's own route |
| `tokens_in` | 25,822–260,447; `report-must-explain` alone 45,959–260,447 (5.7×) | the route × the prompt |
| `peak_prompt_tokens` | 11,525–58,810 | swings with the route |
| `tool_results_max` (a row's largest call) | 4,017–44,533 (11×) | a fresh-window hit carries almost nothing |

The gates sit on the quantities that hold still; `tokens_in` can only catch an order-of-magnitude
regression, so its ceiling is labelled an ALARM and never fails a row. **A value inside the band is
a re-roll, not a result.** The band's width is the honest answer to "can this job judge a change
at all?" — and `scan-1-source`'s tight peak prompt (12,917–14,842) is why it is the control the
bigger jobs are read against.

### The band

`--measure-band` reads every run on disk (`data/bench/*/rows.json`) and, per job and metric,
prints min, median, max, spread (`max / min − 1`) and n; it writes `data/bench/band.json`.
Metrics: `tokens_in`, `provider_calls`, `peak_prompt_tokens`, `tok_per_round`, `answer_chars`,
`capped_chars`, `fetches`, `schemas_max`, `system_max`, `capped_per_fetch`, `peak_call_total`,
`tool_results_max`. The report's `vs band:` line marks each value inside or **OUTSIDE** the band of
the earlier runs of that job, with the run count; an outside value is a candidate finding, an
inside one a re-roll.

### What the report prints per job

- the table row: `tokens_in` (with the delta against `--diff`), `peak prompt`, `calls`,
  `tok/round`, `answer` chars, chars `into prompt`, seconds, PASS/FAIL;
- `check: PASS|FAIL` — needles missing, answer size against its minimum and, where the job pins its
  sources, coverage: fetched N of M given sources and any missing URL;
- `notebook:` — asked / used / resumed / notes / cleared pre-run / as asked (the state block);
- `vs baseline:` — the decompose, and the answer / `tokens_out` deltas;
- `vs band:` — per metric, inside or **OUTSIDE**;
- `OVER BUDGET` — every ceiling the run broke, the ALARM labelled;
- `CONTAMINATED BLOCK` — other sessions' ids found in the turn's lines (the block is not this
  turn's alone);
- `STREAM ERRORS`, the tool calls, each fetch (page size, capped size, or `size n/a` for a
  fresh-window hit), any tool failure, and the per-call list: `prompt_tokens`,
  `completion_tokens`, ttfc, chunks, chars, finish reason, stream ms and the composition line.

### What is NOT the reading

- **`usage_logs`** — one row per turn holding the turn's totals: the turn account's summed
  `input_tokens` / `output_tokens` reach `finalize_response` from the chat router, which writes the
  row (the app's own estimates when the provider reported nothing). It carries no per-call
  breakdown and no prompt composition, so it cannot answer a per-call question; the reading is
  `STREAM COMPLETED` per call and `TURN ACCOUNT` for the turn.
- **`data/pipeline_traces.db`** — one `cognitive_traces` row per session/message: a stage-keyed
  trace dict (`context_builder`, `executor`, `memory_manager`, `response_formatter`) and a metrics
  blob (`total_duration_ms`, `total_tokens`, `llm_calls`, `tool_calls`, `cache_hits`) — no
  per-call record.
- **`None` is not zero.** A provider that reports no usage leaves the per-call numbers `None`; a
  job whose calls all read `None` is reported as an unmeasured prompt, not a cheap one.

## The fresh state: notebooks

A job declares `state.assignment` — today every job asks for `fresh`. The notebook is the agent's
`agents/<workspace_key>/assignments/<id>.json`, and two doors write it:

- **the app's automatic fetch capture** — on any successful fetch result in the chat turn
  (`_capture_gathered` → `capture_fetch`) it opens the notebook for the turn's GOAL, with no tool
  call at all;
- **the agent's own `open-assignment`** — names its OWN goal (a slug the message cannot
  attribute).

The goal the app keeps is the message truncated to **`GOAL_LIMIT` = 300 characters plus `…`**
(`AssignmentStore.open`). A stored goal is a clean prefix of the message only while the message is
300 characters or shorter; a longer message's goal ends in `…`, so a `startswith` test fails. The
driver's `_same_job()` therefore matches two ways — a clean prefix either way, else the first
**`MATCH_PREFIX` = 60** characters agree — and `clear_job_notebooks()` also moves any notebook a
previous bench run of the same job recorded touching (`previous_run_notebooks`). Everything moved
goes to the run's `pre-state/` — move, never delete — and each entry names the rule that matched.
No notebook the bench never wrote is ever a candidate.

**`resumed` comes from the notebook's own `created_at` against the run's start time**
(`notebooks_touched`), not from "the file existed before": a notebook the driver cleared and the
app then re-created has the SAME NAME, so a name-in-`before` test would call a genuinely fresh
notebook resumed. A `fresh` job whose run used a notebook created before it started is `NOT AS
ASKED`, with a note saying whether the cleared notebook was replaced underneath the run or the
pre-run clear missed it; a run that touched more than one notebook is ambiguous and marked so.

## Pitfalls

- **`LLM REQUEST START` is logged ONCE per turn** and describes the first call. Grouping per-call
  data by it collapses a four-call turn into one; the per-call spine is the `STREAM` lines.
- **A fresh-window fetch logs nothing.** Inside `FRESH_FETCH_MINUTES` = 30 the reader answers from
  the notebook (`📓 NOTEBOOK: served '<url>' from the notebook … — no fetch`) and writes NO
  `Jina Reader: fetched` line and NO `capped` line. Count the fetch tool RESULTS, not the handler's
  lines; a fresh-window hit keeps `chars: None`, `capped: None` and the note "no handler line (a
  fresh-window hit, or a fetch that never reported)". Measured over the runs on disk: three of six
  runs read `fetched_chars` 0 while the turn billed 50,658 / 57,554 / 79,161 `tokens_in`.
- **The fetched size is the page; the cap is the passage.** The reader keeps the head and the tail
  plus a notice naming the true size — 24,000 + the notice = 24,301–24,302 chars (24,302 of
  288,172 on a Wikipedia article, 12×).
- **The goal is truncated at 300 characters** (above) — never match a notebook by `startswith`
  alone.
- **The log rotates at ~10 MB.** The driver records the log's size before a turn and refuses a
  block that shrank (a rotation mid-run) rather than guess; a block carrying another session's ids
  is flagged `CONTAMINATED BLOCK`.
- **The turn account arrives late** — the `TURN ACCOUNT` line is written in the turn's `finally`,
  after the last frame the client saw, so the driver polls the block for it (30 s).
- **A ceiling inside the band fires on re-rolls.** Set ceilings from `--measure-band`, generously:
  they are alarms for a SHAPE change.
- **A needle can rot.** A source whose fact churns needs a check derived from what the run itself
  fetched; verify needles with `--check-fixtures` before a run.
- **Keep the tree still while a run is in flight.** An edit under `backend/**` triggers the app's
  reload and splits the turn's lines across a restart; an edit also overtakes the run's own row.

## Extending the set

A new job is a JSON fixture in `scripts/bench/jobs/` carrying the driver's required eight keys —
`id`, `why`, `axis`, `agent`, `state`, `message`, `budget`, `check`. `--list` rejects a duplicate
id, a missing key, or a check type other than `contains_all`. Choose sources whose
needles do not rot (a county, a founding year) and verify them with the free `--check-fixtures`.
**Pin the path** — name the tool, one fetch per page, `require_fetched: true`: unpinned, the agent
chose a different route each run and no metric held still. Set the ceilings from the measured band,
generously.

After a run: read the check first, then the gates, then the band. Move nothing by hand — the next
run clears the bench's own notebooks into its `pre-state/`, and an agent's own assignments are its
work product, never the bench's to delete.

## The numbers the code owns

| what | value | where it lives |
|---|---|---|
| The goal's length cap | 300 characters (`GOAL_LIMIT`) | `backend/app/domain/agents/assignments.py` |
| The fresh-fetch window | 30 minutes (`FRESH_FETCH_MINUTES`) | `backend/app/domain/agents/assignments.py` |
| The goal-matching window | 60 characters (`MATCH_PREFIX`) | `scripts/bench/run_bench.py` |
| The reader's fetch cap | 24,000 characters (`DEFAULT_MAX_CHARS`) | `backend/app/domain/tools/builtin/jina_reader_handler.py` |

## Where the machinery lives

| piece | home |
|---|---|
| the job set | `scripts/bench/jobs/*.json` |
| the driver | `scripts/bench/run_bench.py` |
| runs, baseline, band | `data/bench/<ts>/`, `data/bench/baseline.json`, `data/bench/band.json` (untracked) |
| the endpoint a job is issued through | `POST /api/v1/chat/stream` (`backend/app/api/v1/chat/router.py`) |
| the log lines it reads | `backend/app/api/v1/chat/logging_service.py` (REQUEST START, STREAM OPENED/COMPLETED), `backend/app/services/cognitive_pipeline/prompt_accounting.py` (PROMPT ACCOUNT), `turn_state.py` (TURN ACCOUNT) |
| the notebooks | `backend/app/domain/agents/assignments.py`; the automatic capture in `backend/app/api/v1/chat/router.py` (`_capture_gathered`) |
| the reader the jobs fetch through | `backend/app/domain/tools/builtin/jina_reader_handler.py` (the cap, the fresh window) |
| the log | `backend/logs/app.log` |

**Check it is still true** (all free):

```bash
python3 scripts/bench/run_bench.py --list           # the jobs, ceilings, needles
python3 scripts/bench/run_bench.py --measure-band   # the band over every run on disk
python3 scripts/bench/run_bench.py --check-fixtures # needles still at the sources (network, no LLM)
```

The table above is pinned to the code by `backend/tests/unit/test_bench_docs_table.py`: it reads
this page and fails when a constant moves, or when a job appears in `scripts/bench/jobs/` that the
set table does not name (or the reverse).
