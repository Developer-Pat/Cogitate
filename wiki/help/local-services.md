---
title: Local Services
category: local-services
subtopic: Overview
order: 1
confidence: high
created: 2026-09-03
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Local Services

The page for the LOCAL services on this machine — the local LLM
servers (llama-server, ollama) and the capability they power
(session titles today). It is the operation surface: see each
server's state, test the wiring, and set the title override — all in
one place.

## Local service providers

Each local provider row appears with its base URL and a **Test**
button:

- **Test** — checks the server is actually reachable and reports
  the result: "Reachable ✓" with a message, or "Unavailable —"
  with the reason. A local server that is down, or a model that
  cannot load (for example, no GPU memory left), shows its state
  here — never a silent empty.
- Local servers are keyless — the test checks them directly
  against their own address; no API key is required.

## Capabilities

A capability is something the system does using a provider. Each
capability has a card here with its controls.

### Session titles

The title capability names sessions from their conversation.
Controls:

- **Title Generation Model** — an OVERRIDE for who answers a rename:
  - **The agent's model** — the active chat agent's LLM.
  - **No override — the title capability's own answer** — the chain
    configured on **Capabilities** (the default).
  - **A model string** — a specific model (e.g.
    `deepseek/deepseek-v4-flash`).
  The service and fallbacks themselves are set on **Capabilities**.
- **Auto-title** — generate a title after the first message. Many
  sessions start with "hello" (uninformative titles) or get
  deleted anyway — leaving this off and renaming deliberately is a
  common setup. The rename buttons on the chat page and the
  Sessions page always work regardless.
- **Resolved state** — the capability's own model, the service
  provider and model actually chosen, and the reasoning setting.
- **Test rename** — runs a real title generation through the
  current configuration so you can verify the setup end-to-end.
- **Save** — persists the preference changes.

The same preference governs the rename buttons everywhere (chat
page and Sessions page) — one model source, consistent behavior.

## Related

- [[help/settings|Settings]] — the other application preferences
- [[help/sessions|Sessions]] — the rename actions
- [[help/providers-overview|Providers]] — the provider registry
