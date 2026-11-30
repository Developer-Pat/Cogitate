---
title: Dynamic Agent Routing
type: atlas-devnote
category: workflows
order: 2
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/workflows]
---

# Dynamic Agent Routing

How a request is sent to the right workflow. The selection is **name-based**, not learned: the caller
names a kind or a template, and the graph is built for it.

## Kind → graph

- `app/domain/workflows/kinds/registry.py` holds `KIND_GRAPH_FACTORIES`, a `kind → (module, factory)`
  map resolved lazily by `resolve_kind_graph_factory()`, so a kind's graph module is imported only when
  that kind runs.
- `KIND_REGISTRY` declares each kind (name, `builder_key`, input schema); the `workflow_kinds` table
  mirrors it for the browsable catalogue, carrying the same `builder_key`. Behaviour stays in code — the
  table carries display fields only.

## Per-template graphs

`app/workflows/api/workflow_router.py` keeps `_LEGACY_TEMPLATE_GRAPHS`, the templates whose graph is
chosen per template rather than per kind (`test-llm-connection`, `test-llm-chain`, `test-llm-summary`,
`test-llm-comparison`, `agent-hello`, `rss-monitor`, …). A kind with one generic graph does not appear
there.

## Inside a run

The compiled graph's edges decide the next node; `app/workflows/dispatcher.py` dispatches each node.
There is no separate router/classifier node module — a graph that needs a decision encodes it as a node
itself (the file clerk's document grouping is the nearest thing to a classifier, and it groups
documents, not requests).

## At the chat layer

Whether a message is answered directly, deeply or delegated is the conduit's decision, not a workflow
kind's — see [[entities/conduit-routing|Conduit Routing]].
