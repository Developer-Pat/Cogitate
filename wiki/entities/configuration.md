---
title: Configuration
type: atlas-entity
path: backend/app/core/config.py
confidence: medium
verified: 2026-11-29
updated: 2026-11-29
tags: [type/entity, domain/entities]
---

# Configuration

## Overview

Settings in `backend/app/core/config.py` — pydantic-settings, env
plus `.env`. `.env` is the sole secrets store: keys never live in the
main DB (`api_key_encrypted` retired).

## Setting groups

71 fields: **Paths** (the `Paths` class — data/, agents/, macros/,
test runs, saved runs, sweep output, resolved in one place so no
router does path arithmetic), app identity, databases, CORS, default
LLM provider/model, provider keys (openai, anthropic, openrouter,
deepseek, groq, ollama_cloud, plus tavily for online search),
encryption, sync/uploads, logging/cache, testing.

## Facts

- `CORS_ORIGINS` is a quoted JSON list in `.env` — `source .env`
  breaks it; parse in Python.
- Keys are editable at runtime (the setup surface's key fields,
  EnvKeyStore): atomic write, then an in-memory settings update — no
  restart.
- `COGITATE_ENCRYPTION_KEY` encrypts stored provider secrets. Absent,
  the installation's own key file is used or created; a key that is
  present but malformed is reported and the installation key file
  used instead — a fresh key would orphan every secret already
  stored.
- Title generation has no provider setting of its own: the title
  service resolves through the provider capability resolver (explicit
  model override → the agent's default provider row → the global
  default row).

See [[dev-notes/configuration/configuration-surface]] and
[[dev-notes/configuration/policies]].
