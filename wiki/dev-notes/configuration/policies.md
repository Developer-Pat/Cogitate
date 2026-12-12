---
title: Configuration Policies
type: atlas-devnote
category: configuration
order: 2
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/configuration]
---

# Configuration Policies

## Principles

- **Secrets live in `.env` only.** Provider keys are written through `EnvKeyStore` (atomic temp + rename,
  `0600`); the API reports key presence, never a value. The retired `api_key_encrypted` column is gone
  from the schema, not merely unwritten.
- **The DB is the source of truth for curated data** — curated models, the tool registry, agent
  definitions. The frontend seed (`frontend/src/config/curatedModels.ts`) is a fallback and must agree
  with the rows.
- **Migrations extend forward.** Backend migrations are hand-written under `backend/alembic/versions/`
  — autogenerate is unsafe against this models metadata — and a historical migration is never edited.
- **The default provider** is the `Provider` row carrying `is_active` + `is_default`. A fresh install
  has none: the packaged picks (`domain/providers/express_setup.json`, loaded into `setup_picks`) offer
  one-press setups — DeepSeek, Ollama Cloud, and the rest of the list — and the user chooses.
- **CORS comes from `.env`** (`CORS_ORIGINS`). Never `source .env` in a shell — the JSON breaks; parse
  it in Python.
- **Docs describe the current system.** History lives in the untracked working notes and in git.
