---
title: RAG Index
type: atlas-page
path: frontend/src/pages/RagIndex.tsx
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/page, domain/atlas-ui]
---
# RAG Index

**Component**: `frontend/src/pages/RagIndex.tsx`
**Route**: `/rag-index` (title "RAG Index")
**Last Updated**: 2026-11-30

## Purpose

The retrieval-augmented-generation index: what is indexed now, the ingestion job running or the one
that ran last, and the roots the next run will read. It is the only surface with ingestion controls.

## The tabs — two, in local state

**Index** (opens) · **Ingestables**. Each tab's button carries a one-line tooltip saying what it is
for; the selection is component state, not the URL.

## The Index tab

### RAG Index Health

From `GET /api/v1/rag/status`: **indexed documents**, **total chunks**, **last indexed** ("Never"
before a first run), the database **path** and **size**, and the **embedding model** (from the
status payload's `config`). A failed read renders the error in the card rather than an empty index.

### Trigger Ingestion

A mode select — **Incremental** (default) · **Full** · **Force Re-ingest** — and a start button. A
`409` means a job is already running and is reported as such; the button is disabled while a trigger
is in flight.

### Ingest Job Status

- **Nothing yet** — the card says no job has been started.
- **Running** — the job id, its mode, a status badge, and the progress block: files discovered,
  processed and failed, chunks done out of total, the file being read now, and elapsed seconds.
  **Cancel** posts to the cancel endpoint and reports the refusal verbatim if it does not take.
- **Completed** — the result's own numbers: files discovered / processed / failed, total chunks, and
  stale rows removed.

The page polls the job every **2.5 s** while one is running, and on mount it re-reads the job so a
reload during a run resumes the display (a `404` from the job endpoint means the job is gone, and
polling stops).

## The Ingestables tab

`IngestablesTab` receives `roots` (the status payload's `config.ingestion_dirs`), `running` (a job
holds the index, so starting another is refused and Clear is unsafe), `onStarted` (switch to Index
and begin polling) and `onIndexChanged` (refresh the health card after a clear).

The six ingestion roots are the unit a person thinks in: a checkbox each, the files counted, the
chunks and minutes **estimated** beside them and one total. The estimate's rate is the last run's own
measurement — the estimate endpoint names its source — so the number cannot drift from what a run
actually costs. **Clear index** is the destructive control: a dialog carrying the counts, then a
forced run if that is what was asked for.

## Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/rag/status` | Index health, config, ingestion roots |
| POST | `/api/v1/rag/ingest` | Start a run (mode: `incremental` / `full` / `force-reingest`) |
| GET | `/api/v1/rag/ingest/status` | The current job: progress, result, or 404 |
| POST | `/api/v1/rag/ingest/cancel` | Stop the running job |
| POST | `/api/v1/rag/ingest/estimate` | Per-root file/chunk/minute estimate |
| POST | `/api/v1/rag/index/clear` | The destructive clear |

## State

`ragStatus`, `ingestJobStatus`, `isTriggering`, `isPolling`, `selectedMode`, `activeTab`, and the
polling interval's ref. Outcomes (started, cancelled, cleared) surface through `useNotifications`.

## Related

- [[atlas/api/routers/rag|RAG — API]] — the routes this page calls.
- `frontend/src/components/features/rag/IngestablesTab.tsx` — the roots, the estimate and the clear.
