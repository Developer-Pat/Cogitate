---
title: Setup — Local LLM
category: setup-local
subtopic: Setup
order: 3
confidence: high
created: 2026-08-04
updated: 2026-12-09
verified: 2026-12-09
tags: [domain/help]
---

# Setup — Local LLM

A model server on this machine — or on another box on your LAN — can answer chat instead of a cloud
key. Nothing requires it: if you have a key, the Express tab is the shorter path.

## What the tab does

The tab asks this machine's local servers what they serve; it writes nothing until you press.

- **A server answered** — the tab shows its address and the models it lists. Pick one and press
  **Use this model**. That writes the provider row, every enabled capability chain, the install
  default and the shipped agents in one go.
- **It answers but lists no models** — the server is running with nothing pulled. Pull one (`ollama
  pull llama3.2`) and press **Check again**.
- **Nothing answered** — no server is listening on the local defaults. Install and start one below.
- **Already configured** — a server that is already a provider row is named as such; choosing a
  model there changes which model that row serves rather than adding a second row.

## Run one

```bash
curl -fsSL https://ollama.com/install.sh | sh   # install
ollama serve                                    # start the daemon
ollama pull llama3.2                            # pull a model
```

llama.cpp works too: start `llama-server` and its OpenAI-compatible address is
`http://127.0.0.1:8080/v1`.

## A server on another machine

A model on the desktop and the app on a laptop is the ordinary home-lab shape, and a check of this
machine cannot see it. Type the address (with `http://` and the port) under **A server on another
machine** and press **Check this address** — what it serves is shown before anything is written.

A local server needs **no key**.

## What a local model does and does not do

- **A local model answers chat.** The tool-using parts — agents, workflows — need a model that can
  hold a tool contract, which is why the Express picks are marked *strong*: someone drove them end to
  end. A *grab bag* local model is one nobody has driven.
- **Exa is unaffected.** It runs as an external agent over ACP, on its own model; this setting does
  not change it.

## Related

- [Setup — Default Model](/wiki/help/setup-model) — swap the model any time
- [Provider Reference & Quirks](/wiki/help/providers-reference) — the Ollama family in full
