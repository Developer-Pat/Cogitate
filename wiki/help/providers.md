---
title: Provider Management
category: providers
subtopic: Overview
order: 1
confidence: high
created: 2026-07-27
updated: 2026-11-28
verified: 2026-11-28
tags: [domain/help]
---

# Provider Management

Configure the AI providers that power your agents. The providers are split by
class, and each class has its own page:

- **Cloud Providers** (`/providers/cloud`) — the hosted vendors: `deepseek`,
  `openrouter`, `ollama_cloud`, `groq`, `openai`, `anthropic`. Tabs: **Curated**
  (the tab the page opens on), **Overview**, **Usage**.
- **Local Providers** (`/providers/local`) — the daemons on this machine:
  **Ollama** and **llama.cpp** (a server you run yourself), with the models each
  one has installed.
- **Capabilities** (`/providers/capabilities`) — which service each part of the
  app resolves to, and its fallbacks.

Two settings are not on these pages: the provider **keys** live on
**Setup → API Keys**, and the **default chat model** on **Setup → Default
Model**. The tiles at the top of Cloud Providers show how far your install has
got and link to the page that fixes what is missing.

## On a provider card

- **Edit** — display name, base URL, API key, priority, active.
- **Health** — the live check: the provider's own `/models` endpoint, with its
  latency and model count. Health is not a tab; it is this dialog.
- **Models** — the model browser: live discovery with search and filter.
- **Sync Settings** — automatic model-list synchronisation.

## Supported provider types

Each class page offers its own types: the cloud page the hosted vendors, the
local page the two daemons. Per-provider setup quirks are in
[Provider Reference & Quirks](providers-reference.md).

## Tips

- Each agent selects its own provider and model — the default is just the
  starting point.
- Model IDs must match what the provider actually serves; the curated list is
  checked against live catalogs (see the Curated tab help).
- Cloud providers need an API key (stored in the database, or read from
  `.env`); Ollama and llama.cpp run locally and need none.
- Use the ? help button in the page header for the active tab's own help page.
