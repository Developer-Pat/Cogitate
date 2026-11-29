---
title: Setup — API Keys
category: setup-keys
subtopic: Setup
order: 4
confidence: high
created: 2026-08-04
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Setup — API Keys

A cloud provider needs a key before it can serve anything. Keys live in the project's **.env**, the
app's single secrets store (gitignored, and the app parses it in Python — never `source` it and never
print a value).

## The first row

This tab lists the providers **your install already has**, with the source of each key. A key needs a
provider to belong to, so when the install has **none** the tab offers **Add your first provider** — the
add form opens right here, its type picker fills the name and address in, and the key you paste in that
same form is stored with the row. Once a row exists, keys are managed per row with **Set Key** or
**Rotate**.

## Sources

| Badge | Meaning |
|---|---|
| **Env (.env)** | The key is in `.env` — the app's only key store |
| **None** | No key. A local model server needs none. |

## Actions

- **Set Key** (no key yet) / **Rotate** (a key exists) — writes the provider's `.env` entry, applies
  immediately, no restart. The entry form shows whether it is replacing a key.
- **Clear** — removes that provider's `.env` entry, after one confirming press.
- A local provider shows **No key needed (local)** instead of an action.

## Provider quirks

- **groq** — may return `403 Access denied` behind a VPN; turn the VPN off and retry.
- **ollama_cloud** — a Bearer key from https://ollama.com/settings/keys; the free tier works without
  a top-up.

A key alone does not make the app answer: the next step is the **default model**. See
**Setup — Default Model**, and the **Installing Cogitate** topic for the whole path.

## Related

- [Provider API Keys](/wiki/help/providers-keys) — where a key comes from, and how it is replaced
- [Setup — Default Model](/wiki/help/setup-model) — the next step
- [Setup — Overview](/wiki/help/setup-overview) — the verdict these steps move
- [Provider Reference & Quirks](/wiki/help/providers-reference) — per-provider behaviour
