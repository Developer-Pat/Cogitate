---
title: The system-diagnostics client is 402 lines nothing imports — and three of its five calls disagree with the live API
type: issue
category: issues
order: 2
confidence: high
created: 2026-12-07
updated: 2026-12-07
tags: [type/issue, domain/debugging, domain/diagnostics]
---

# The system-diagnostics client is 402 lines nothing imports — and three of its five calls disagree with the live API

**Status**: **LANDED — `1bbbe1d`** *(ruled 2026-12-07: B, kept as the manual surface)*. The manual, backup
surface a user reaches when the app misbehaves — not the automatic sweep. Exa was meant to run a diagnostic
sweep on application initialisation/activation; that is a separate mechanism, off for now, and it cannot run
at all without a configured provider. The client now has its surface.
**Found**: 2026-12-07, reading the traces/logs/metrics family against the atlas, then probing the running API.
Every line number below was re-measured today; the HTTP shapes are live responses from `localhost:8000`.
**Where**: `frontend/src/services/domain/SystemDiagnosticsService.ts`,
`frontend/src/pages/Debugging.tsx`, `frontend/src/components/features/debugging/`,
`backend/app/api/v1/diagnostics/router.py`, `backend/app/api/v1/health.py`.

---

## The short version

The service is a complete-looking client — metrics, run-all diagnostics, run-one, history, health, a
subscriber cache and a 10-second background poll — and **nothing in the app ever loads it**. `Debugging.tsx`'s
only reference is `import { type DiagnosticResult }`, which the TypeScript compiler erases: the module body never
runs, so the constructor's `setInterval` and every method are dead in production (they run only in its own test,
which constructs the class by hand). Three of its five backend calls are also wrong against the live API:
`GET /api/v1/diagnostics/history` is **405** (no such route), and `POST /diagnostics/{id}/run` and
`GET /api/v1/health` both return bare objects while the client reads `response.data.data` — so the one method
would hand back `undefined`, and the health read would answer a fabricated `overall: 'healthy'` from a literal
whenever the real shape comes back. Meanwhile the API itself works: `/diagnostics/metrics` returns live CPU,
memory and disk figures, and `/diagnostics/run` returns real check results. The Debugging page — the natural
home, with eight tabs and a Live Monitoring tab built on mock session data — renders none of it.

## The evidence

| # | site | what it is | who reaches it |
|---|---|---|---|
| 1 | `frontend/src/services/domain/SystemDiagnosticsService.ts:106-118` | the class; the constructor calls `startMetricsSync()` | nothing — the module is never evaluated |
| 2 | `frontend/src/services/domain/SystemDiagnosticsService.ts:344-357` | the 10 s `setInterval` that calls `loadMetrics()` | the constructor only |
| 3 | `frontend/src/pages/Debugging.tsx:5` | `import { type DiagnosticResult }` — TYPE-ONLY, erased at build | — |
| 4 | `frontend/src/pages/Debugging.tsx:37` | `_diagnosticResults` state, underscore-prefixed and unused | nothing |
| 5 | whole-tree grep (excluding the service and its test) | **zero** value imports of `SystemDiagnosticsService` or `systemDiagnostics` | — |
| 6 | `frontend/src/services/domain/SystemDiagnosticsService.ts:287-295` | `getDiagnosticHistory` GETs `${diagnosticsPath}/history` | no caller |
| 7 | `backend/app/api/v1/diagnostics/router.py:29,71,116,165,215,228,241` | the real routes: `GET /metrics`, `GET ""`, `POST /run`, `POST /{id}/run`, `POST /{id}/resolve`, `DELETE /{id}`, `DELETE /resolved` — **no `/history`** | the app; **405 on GET /history** (measured) |
| 8 | `frontend/src/services/domain/SystemDiagnosticsService.ts:228-243` | `runDiagnostic` reads `response.data?.data` | no caller |
| 9 | live `POST /api/v1/diagnostics/cpu-check/run` | returns the result **bare** — `{"id":"cpu-check","status":"pass",…}` | would unwrap to `undefined` |
| 10 | `frontend/src/services/domain/SystemDiagnosticsService.ts:300-318` | `getSystemHealth` reads `response.data?.data`, else returns `{overall: 'healthy', services: [], resources: {cpu:0,…}}` | no caller |
| 11 | live `GET /api/v1/health` | `{"status":"healthy"}` — no `data` wrapper | the fallback above is what any caller would get |
| 12 | live `GET /api/v1/diagnostics/metrics`, `GET ""`, `POST /run` | real data: CPU 49–56 %, memory 14.2 %, disk 76.6 %, **3** check results (`cpu-check`, `memory-check`, `disk-check`) | **no UI consumes any of it** |
| 13 | `frontend/src/services/domain/SystemDiagnosticsService.ts:259-285` | `loadMetrics` reads `response.data.metrics` | correct against the live shape |
| 14 | `frontend/src/services/domain/__tests__/SystemDiagnosticsService.test.ts:34-40` | constructs `new SystemDiagnosticsService()` and immediately `stopMetricsSync()` — the poll is exercised ONLY here | the test runner |

**How far the module actually loads** — checked rather than assumed:

- **The only importer** is `Debugging.tsx:5`, whose specifier carries `type`. TypeScript erases it, so
  `SystemDiagnosticsService.ts` is not in the bundle graph at all: no singleton, no interval, no fetch.
- **The test** is the module's only executor: `SystemDiagnosticsService.test.ts:39` builds the class directly
  and `:40` stops the interval it just started.
- **The backend is not callerless in principle** — the routes answer on a running server — but every in-app
  reference to them lives in this one file, and a search that leaves the app (the skill library, the wiki)
  finds no other client. There is nothing else to break by wiring it.

## The issue, drawn

**Figure key** — red: the defect · green: a home the app honours or the recommendation · amber: the decision point.

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart LR
  DBG["Debugging page<br/>8 tabs, no diagnostics"] -.->|"type-only import<br/>never evaluated"| SVC
  SVC["SystemDiagnosticsService<br/>402 lines, 5 calls"] --> M["GET /diagnostics/metrics<br/>bar: {metrics}"]
  SVC --> R["POST /diagnostics/run<br/>bar: {results}"]
  SVC --> H["GET /diagnostics/history"]
  SVC --> R1["POST /diagnostics/{id}/run<br/>reads data.data"]
  SVC --> HL["GET /health<br/>reads data.data"]
  M --> OKM["live: CPU 49-56%, mem 14.2%,<br/>disk 76.6%"]
  R --> OKR["live: 3 check results"]
  H --> E405["405 — no such route"]
  R1 --> UND["undefined — the result is bare"]
  HL --> FAKE["overall healthy + zeros<br/>from a literal fallback"]
  OKM --> NOTAB["no surface renders it"]
  OKR --> NOTAB
  classDef bad fill:#3d1f1f,stroke:#c05050,color:#ffd0d0
  classDef good fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  classDef choice fill:#3d3418,stroke:#c9a227,color:#ffe9b3
  class E405,UND,FAKE,NOTAB bad
  class OKM,OKR good
  class SVC choice
```

**Fig. 1 — the client and the API it cannot reach through.** Red: the 405, the bare-result unwrap, the
fabricated health, and the working data with no surface · green: the two calls whose shapes already match ·
amber: the client itself, which is the decision.

The health fallback is the sharpest red: a health read answering `healthy` from a literal is worse than no read
at all, because a reader cannot tell it from a real one.

## The options

```mermaid
%%{init: {"theme":"base","flowchart":{"subGraphTitleMargin":{"top":12,"bottom":12}},"themeVariables":{"background":"#111726","primaryColor":"#26324a","primaryTextColor":"#ffffff","primaryBorderColor":"#7aa2f7","lineColor":"#93a1c0","textColor":"#e8ecf4","mainBkg":"#26324a","nodeBorder":"#7aa2f7","clusterBkg":"#1f242e","clusterBorder":"#5a6a8a","edgeLabelBackground":"#1f242e","labelBackground":"#1f242e","labelTextColor":"#e8ecf4"}}}%%
flowchart TB
  subgraph A["OPTION A — remove the client"]
    direction LR
    A1["delete service + 273-line test<br/>+ the type import + dead state"] --> A2["/api/v1/diagnostics keeps no client"]
  end
  A ~~~ B
  subgraph B["OPTION B — wire a compact panel (recommended)"]
    direction LR
    B1["new DiagnosticsTab<br/>metrics cards + Run"] --> B2["delete the 3 mismatched calls<br/>poll moves to the panel's mount"]
  end
  B ~~~ C
  subgraph C["OPTION C — wire it complete"]
    direction LR
    C1["same panel + a history view"] --> C2["needs NEW backend<br/>GET /diagnostics/history"]
  end
  style A fill:#20242c,stroke:#6b7280,color:#d0d0d0
  style B fill:#1f3a24,stroke:#4caf50,color:#c8f7c5
  style C fill:#16233a,stroke:#5b9bd5,color:#dbeafe
```

**Fig. 2 — the three shapes, grouped vertically with the recommendation marked.** A deletes the client and
leaves the API with no caller · B gives the working half a surface and deletes the broken half · C needs a route
that does not exist.

| | A — remove | B — compact panel | C — complete |
|---|---|---|---|
| sites touched | 3 frontend files removed, 1 atlas page retired | 1 new tab component, 3 service methods deleted, 1 unwrap fixed, service tests updated | B + a backend route + a history view |
| what it removes | the dead client AND the last in-app reference to `/api/v1/diagnostics` | the dead poll and the three mismatches | all of B, plus the gap |
| where it breaks down | the diagnostics API becomes a surface nothing in the app can reach (silent 404s if anything is added later) | — | `/history` has nothing to serve FROM: `diagnostics/router.py:116-160` computes the three checks per request (psutil) and stores nothing, so a history endpoint needs a store decision first |
| agrees with earlier rulings | the atlas rule that a service page names its consumers — here there are none | same rule, satisfied by the surface · the claim discipline: a health read never fabricates health | — |
| cost | S | M | L |

**Recommendation: B.** The working half is real data the Debugging page does not have; the broken half is not
worth saving. Concretely: a `DiagnosticsTab` beside Live Monitoring showing the metric cards (CPU, memory,
disk with their status and thresholds — the `/metrics` shape already carries them), a **Run diagnostics** button
writing `/diagnostics/run`'s three results, and the 10 s poll moved from the constructor to the tab's mount so
importing the module can never start a timer. `getDiagnosticHistory` goes (no route), `getSystemHealth` goes
(its only honest implementation would be `/health`'s `{status}` string, which says less than the metrics cards
already do), and `runDiagnostic`'s unwrap is fixed or the method deleted if nothing runs a single check.

**Ruled: B** *(2026-12-07)* — the client is kept and wired as the manual/backup surface. A lost because the
diagnostics API would keep no in-app client at all; C lost because a history view needs a store that does not
exist yet. The automatic sweep stays a separate mechanism (Exa, off, provider-dependent).

## What is already settled (do not re-litigate)

- **A service page must name its consumers, and a service with none is a finding** — the atlas rule; this
  service's page records the absence, which is how it reached this list.
- **An endpoint is not callerless until the search leaves the app** — measured: no skill, doc or second frontend
  module names `/api/v1/diagnostics`; the only hits are this client and its test.
- **A health read must not fabricate health.** The fallback at `SystemDiagnosticsService.ts:303-308` returns
  `overall: 'healthy'` with zeroed resources; that is the class the claim discipline forbids, and it is why
  removing the method is part of the recommendation rather than a tidy-up.
- **The Debugging page owns diagnostics** — eight tabs (`Debugging.tsx:38`), Live Monitoring already there and
  built on mock session data; a real-metrics tab is the first honest thing that page would carry.
- **This is the MANUAL surface, not the automatic sweep** (the user's framing, 2026-12-07): Exa was meant to run
  a diagnostic sweep on application initialisation/activation. That is a separate mechanism — currently off,
  and it cannot run at all without a configured provider — and a user-visible switch for it is a deferred
  requirement, not part of this page.
- **Deliberately out of scope:** Exa's initialisation sweep and its future enable/disable toggle; Live
  Monitoring's mock sessions; the error-tracking client's own stubs — each a separate mechanism with its own
  record.

## What shipped (`1bbbe1d`)

`DiagnosticsTab.tsx` (metric cards with their threshold bars, **Run diagnostics**, the results table, both
empty states) mounted as the Debugging page's ninth tab; `SystemDiagnosticsService` keeps only the two
calls the panel uses — `loadMetrics` and `runDiagnostics`, both envelope-checked — with the poll started and
stopped by the tab's mount/unmount and the constructor emptied of side effects. `getDiagnosticHistory`,
`getSystemHealth` and `runDiagnostic` are deleted with their types; the Debugging page's type-only import and
its dead `_diagnosticResults` state went with them. Atlas: the service page rewritten, a new `DiagnosticsTab`
component page, the folder index and the Debugging page both say nine tabs.

**Verification:** the service test pins the no-poll constructor, a single poll after `startMetricsSync`, and
both envelope refusals; `DiagnosticsTab.test.tsx` pins the metric rendering, the mount/unmount pair, the run
with its pushed results and the empty states. Measured live: three cards (CPU 56.5 %, memory 16.0 %, disk
76.6 %) and a run returning pass/pass/pass with its toast.
