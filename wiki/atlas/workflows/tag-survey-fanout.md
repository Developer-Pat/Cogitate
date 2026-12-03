---
title: The Tag-Survey Fan-Out
type: atlas-devnote
path: backend/app/workflows/graphs/tag_survey_graph.py
category: workflows
order: 1
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/dev-notes, domain/workflows, domain/deep-agents]
---

# The Tag-Survey Fan-Out

> The deterministic batching pipeline behind the `tag-survey` workflow kind: the LLM lives at
> the EDGES (the workers + the boss); the orchestration is pure code. Image:
> `tag-survey-fanout.svg`.

## The pipeline (the named parts)

```mermaid
flowchart LR
    subgraph ORCH[the deterministic core — no LLM]
        D[list_files<br/>tag_discover_node<br/>the corpus]
        P[tag_dispatch<br/>tag_dispatch_node<br/>count-based batches]
        C[tag_merge<br/>tag_merge_node<br/>the manifest]
    end
    subgraph LLM[the LLM at the edges]
        W[batch_workers xN<br/>tag_extract_worker_node<br/>1 call per batch]
        B[the_boss<br/>boss_node<br/>the consolidation]
    end
    D --> P --> W --> C --> B
    W -->|tag_rows JSON| C
    B -->|proposals: renames adds drops| R[consolidation-report.md]
    C --> M[the manifest]
```

## The parts

| graph node | function | role | the LLM? |
|---|---|---|---|
| `list_files` | `tag_discover_node` (`tag_survey_nodes.py`) | walks the corpus for `.md` files; the root comes from the inputs (`folder_path`/`base_path`) or the config's `base_path` | no |
| `tag_dispatch` | `tag_dispatch_node` → `boss_dispatch_node` (`boss_agent_nodes.py`) | sets the config's `worker_fn` to `tag_extract_worker_node`, then hands off to the generic count-based batcher | no |
| `batch_workers` | `batch_workers_node` (`boss_agent_nodes.py`) | a thread pool over the batches, one call per batch through `worker_fn` | yes (the batch's `worker_model`) |
| `tag_merge` | `tag_merge_node` | assembles `tag_rows` + `tag_counts` into the manifest, with provenance counts and a LIMITED-RUN label when the run was capped | no |
| `the_boss` | `boss_node` | reads the manifest + the taxonomy rules and PROPOSES renames/adds/drops | yes |

## The knobs (template config)

| knob | meaning | default |
|---|---|---|
| `batch_size` | files per batch | `MAX_BATCH_SIZE` (`boss_agent_nodes.py`) |
| `max_workers` | concurrency (a local GPU wants 1–2) | the batch count |
| `max_batches` | run only the first N batches — a smoke test | all batches |
| `batch_delay_seconds` | the pause between batches | 0 |
| `trickle` | adaptive pause: halve the delay while the route is still booting, restore once it answers | off |
| `worker_fn` | the worker node the fan-out calls | set by `tag_dispatch` (not by the template) |
| `worker_model` | the extraction brain | the template's choice |

A capped `max_batches` run is labelled limited in the manifest — a smoke test is never mistaken
for the deliverable.

## The deliverable

The merge returns the manifest (`tag_rows` + `tag_counts`); the boss writes its proposals to
`out/consolidation-report.md` and returns them in `outputs`. **No wiki writes**: the apply step
(the wet-run half) does not exist — this pipeline surveys and proposes.
