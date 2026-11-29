---
title: Exa Agent
category: agent-integration
subtopic: Overview
order: 1
confidence: high
created: 2026-08-12
updated: 2026-11-29
verified: 2026-11-29
tags: [type/help, domain/agents]
---

# Exa Agent

**Exa** is the external consulting agent. You work with it from its own page
(`/exa`), and this page — **Exa Config** — is where the connection, the model,
the permission tier and the process settings live. Currently **Hermes** is the
default Exa agent.

## Connection

- **Status** — `active` when the process is up, and the word beside it says
  what it is doing (`idle`, `thinking`…). Exa starts when you open its chat, so
  this reads `idle` until then. A stopped Exa reads as inactive.
- **Deactivate Exa** — closes the subprocess so the next chat spawns a fresh
  one. On an inactive install the same button reads **Activate Exa**.
- **Restart agent** — stops Exa and starts it fresh with the saved settings.
  Use this after changing the configuration.

## Activating Exa

Exa ships switched off. **Activate Exa** provisions its private home — its seed
skills and the provider keys from the project's `.env` — and switches it on, in
one press.

A fresh home has **no model**, so the page then asks one question, with this
install's chat model already named; **Use this model** writes it. Without a
model Exa answers as a plain agent with none of its own character, which is why
the question is asked rather than assumed. A home that already has a model
keeps it — nothing is overwritten, and nothing is inherited from another Hermes
home.

## The model card

- **This install answers chat with …** — the install's chat model, with **Use
  this model** to adopt it for Exa.
- **Quick switch (tested brains)** — a shortlist of models this install has
  tested (DeepSeek V4 Flash, its Vision variant, Nemotron 3 Ultra, Gemini 3.1
  Flash Lite). Picking one fills the fields below; **Save** applies.
- **Model / Provider / Base URL** — Exa's own model triple. The provider key
  must exist in Exa's `.env`; saving applies on the next connection.
- **Thinking level** — off / low / medium / high / max, forwarded to the
  provider as the reasoning effort. Low or off is fast; high or max is slower
  and deeper.
- **Vision model (screenshot analysis)** — the model `browser_vision` uses
  (`AUXILIARY_VISION_MODEL` in Exa's config). Needs a vision-capable model; the
  list offers the tested ones, and **None** means `browser_vision` is
  unavailable.
- **Save model** — applies the triple; the change takes effect on the next
  connection.

## Permission tier

How much write access Exa gets is the **Permission tier** card — a 3-way
selector:

| Tier | What Exa can write | The badge |
|---|---|---|
| **Chat approval** (default) | propose edits — EVERY one shows an Allow / Deny card in the chat | per-edit approval |
| **Fix mode** | write anywhere inside its workspace without asking | fix granted |
| **YOLO** | write anywhere — no per-edit approval (the secret-file guard still protects .env/.ssh/.git) | unrestricted |

- **YOLO is not unsupervised**: every action is still recorded and audited, and
  the chat's **Stop** button (while Exa streams) halts a run instantly — that's
  what bounds the runaway risk.
- The tier applies to the whole session; **Save** restarts Exa with the selected
  tier (the old `fix_mode` setting in saved configs maps to the equivalent tier
  automatically).
- The **badge always shows the current state** — exactly what Exa can do now.

## Configuration

- **Agent command** — the program that starts Exa (default: `hermes acp`). You
  normally don't need to change this.
- **Working directory** — where the agent runs. Empty uses the backend's
  working directory.
- **Whole-turn time limit** — how long a single run may take before Exa stops it
  and says why: a slider from **1 to 10 minutes**, 5 minutes by default. The
  panel shows the elapsed time while it works. There is no unlimited setting.
- **Face image** — the picture shown on Exa's chat page; pick one from the
  image store (the store has more than the two the card shows).

## Saving

- **Save** applies your settings and restarts Exa with them.
- The button is disabled until you change something.
