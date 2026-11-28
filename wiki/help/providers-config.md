---
title: Provider Configuration
category: providers-config
subtopic: Provider Setup
order: 1
confidence: high
created: 2026-08-03
updated: 2026-11-28
verified: 2026-11-28
tags: [domain/help]
---

# Add / Edit Provider

Use this form to add a new provider or edit an existing one.

## Fields

- **Provider Name** * — unique identifier (locked when editing; it is
  the provider's identity).
- **Display Name** — human-friendly label shown in the UI.
- **Provider Type** — the integration type: `ollama`, `llama` (llama.cpp), `ollama_cloud`,
  `openai`, `anthropic`, `openrouter`, `deepseek`, `groq`. The list is narrowed to
  the page's class — the cloud page offers the hosted vendors, the local page the
  two daemons. Locked when editing.
- **Base URL** — API endpoint. Pre-filled per type from the provider registry;
  change only if the provider requires a custom endpoint. A type with **no
  address on file** (llama.cpp — a server you run yourself) gets no prefill:
  the field is empty and the hint asks for the server's address. Switching to
  such a type clears a name and address the form filled in, so the row cannot
  carry the previous type's address.
- **API Key** — for cloud providers. On edit: if a key is already stored
  the hint says so — leave blank to keep it, or type a new one to
  replace it. Keys are encrypted at rest (DB) or read from .env.
- **Active** — whether the provider is enabled.
- **Priority** — order used for provider fallback chains (lower = first).

## Tips

- Ollama (local) needs no API key and uses http://localhost:11434.
- Ollama Cloud uses https://ollama.com with a Bearer key from
  https://ollama.com/settings/keys.
- After saving, open the provider's **Health** check on the Cloud or Local
  Providers page to verify connectivity.
