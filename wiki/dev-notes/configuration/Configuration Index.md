---
title: Dev Notes — Configuration
type: atlas-index
confidence: high
updated: 2026-12-20
verified: 2026-11-30
tags: [type/index, domain/configuration]
---

# Configuration — Dev Notes

The configuration dev notes — database topology, the configuration surface, and its policies.


## Inventory

- [[dev-notes/configuration/database-topology|Database Topology]]
- [[dev-notes/configuration/configuration-surface|Configuration Surface]]
- [[dev-notes/configuration/policies|Configuration Policies]]
- [[dev-notes/configuration/adding-a-provider|Adding a New Provider (howto)]]
- [[dev-notes/configuration/pricing-catalog|The Pricing Catalog]] — where prices come from (the LiteLLM map), the DeepSeek two-tier clock, the rate card on Costs
- [[dev-notes/configuration/adding-a-model|Adding a New Model (howto)]] — the curated-model intake
  walk: the provider's cached claim, the derived row, the smoke probe, and the `top_p` trap
- [[dev-notes/configuration/first-run-door|The First-Run Door]] — the two setup doors, the
  discovery read, the one adopt path, and the third shipped agent
- [[dev-notes/configuration/alembic-migrations|Alembic Migrations]]
- [[dev-notes/configuration/model-matrix|The OpenRouter Model Matrix]] — what the agents were driven
  with on a clean-room install: ranked, with speed, tokens and cost
- [[dev-notes/configuration/compat-endpoint-provider|The Compat-Endpoint Provider]] — proposed:
  one OpenAI-compatible dialect for every local engine, capabilities declared on the row and
  discovered by probe, name checks retired
