---
title: Provider API Keys
category: providers-keys
subtopic: Provider Keys
order: 1
confidence: high
created: 2026-08-03
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Provider API Keys

A cloud provider needs a key before it can serve anything. Two doors write the SAME store — **Setup → API
Keys** (`/setup?tab=keys`) for the install's first key, and a **provider row's Edit form** on Cloud Providers
for any provider afterwards — and both write the project's `.env`, the app's single secrets store.

## Key sources

| Badge | Meaning |
|---|---|
| **Env (.env)** | The key is in `.env` — the app's only key store |
| **None** | No key. A local model server needs none. |

## Actions

- **Set Key** (no key yet) / **Rotate** (a key exists) — writes the provider's `.env` entry and applies
  immediately: no restart.
- **Clear** — removes the provider's `.env` entry, after one confirming press.
- A local provider shows **No key needed (local)** instead of an action.

## Tips

- Keys are never shown back to you — the UI shows their source only. The Show/Hide toggle in the entry
  form lets you verify what you typed.
- **groq** may return `403 Access denied` behind a VPN; turn the VPN off and retry.
- **ollama_cloud** needs a Bearer key from https://ollama.com/settings/keys; the free tier works without
  a top-up.

## Related

- [Setup — API Keys](/wiki/help/setup-keys) — the setup step that uses this store first
- [Default Provider](/wiki/help/providers-default) — the model a key makes usable
- [Provider Reference & Quirks](/wiki/help/providers-reference) — per-provider behaviour
