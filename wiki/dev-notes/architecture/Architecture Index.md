---
title: Dev Notes — Architecture
type: atlas-index
confidence: high
updated: 2026-11-29
verified: 2026-11-30
tags: [type/index, domain/architecture]
---

# Architecture — Dev Notes

The architecture dev notes — the frontend/backend state patterns.


## Inventory

- [[dev-notes/architecture/Paths and Path Resolution|Paths and Path Resolution]] — the one locator, and why a path re-derived by hand escapes it

- [[dev-notes/architecture/trash|The Trash]] — the shelf domain, its contract, its one distinction (row-backed vs residue), the API over it, and what guards destruction

- [[dev-notes/architecture/zustand-stores|Zustand Store Patterns (FE↔BE)]] — the Cognitive Hub store and its slices, the catalogue, the ESLint rules

- [[dev-notes/architecture/connection-budget|The Connection Budget]] — the browser's per-host connection cap, the visibility gate that fixed it, and the owner-tab path for the rest

