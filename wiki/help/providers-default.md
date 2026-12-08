---
title: Default Provider
category: providers-default
subtopic: Provider Management
order: 1
confidence: high
created: 2026-09-29
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Default Provider

**Setup → Default Model** (`/setup?tab=model`) sets the one provider and model the system runs on. There is
ONE default, not one per surface: the same value the provider rows mark as default and that
`PUT /providers/default` writes.

## What it is used by

- **Every LLM capability** — saving this value rewrites the chain of every enabled `llm` capability to it
  (chat, title, summary, memory, workflow), so those capabilities name it rather than inherit it. Speech,
  embedding and Exa capabilities are different families and never read it.
- **The ladder's last rung** — a capability whose chain is empty, or an LLM call that names no provider,
  still resolves to this row.
- The **model factory**, as the base configuration for a request that names no provider.

Agents that were given their own provider or model ignore it — those are set in agent setup. **Exa keeps
its own provider** (Exa Config), and the vision model has its own setting, so neither reads this value.

## Setting it

- **Provider** — which configured provider the default model runs on. The current default is marked.
- **Model** — that provider's catalogue, narrowed before the list is drawn: free only, tools only, a
  minimum context window, one vendor, and a text search. Each row is labelled with its price marker
  (`free`) and with `no tools` when the model cannot call tools. If the stored model is not in the
  catalogue it is still offered, marked *(current)* — saving cannot silently swap a working model string
  for a different one.
- **Save Default Model** — persists the pair and **rewrites every enabled LLM capability's chain to it**,
  replacing a chain set on the Capabilities page. Until you press it the readout says the selection is not
  saved yet, so a choice you did not save cannot be mistaken for the install's answer. Setting the default
  seeds the shipped agents immediately.

## Tips

- The default shows in agent setup as the starting point; each agent can override it.
- A provider needs a working API key (stored key or `.env`) before it can serve models — the **Health**
  action on its card (Cloud Providers → Overview) checks connectivity, latency and the models it serves.
- Providers carry a **Priority** for fallback ordering (lower = first). See
  [Provider Reference & Quirks](/wiki/help/providers-reference) for per-provider setup gotchas.

## Related

- [Setup — Default Model](/wiki/help/setup-model) — the setup step, and what arrives once it resolves
- [Provider API Keys](/wiki/help/providers-keys) — what makes a model usable
