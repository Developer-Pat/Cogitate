---
title: Developer Scripts Guide
type: atlas-devnote
category: api
order: 3
confidence: high
updated: 2026-11-30
verified: 2026-11-30
tags: [type/dev-notes, domain/api]
---

# Developer Scripts Guide

`[[docs/script-catalog|Script Catalog]]` is the generated inventory — every script, its docstring, its
usage line — and its check runs in the pre-commit hook, so the inventory cannot rot. This page is the
WHY for the scripts whose purpose is not obvious from a docstring; it deliberately does not repeat the
inventory.

- `scripts/core/check_atlas_validation.py` — the wiki structure gate: frontmatter, stale names,
  wikilinks, `path:` kind and subject, mermaid fence balance, `verified:`.
- `scripts/core/check_api_atlas.py` — the API-atlas claim differ: every endpoint table row is resolved
  through its router's mount and matched against the routes the app itself serves.
- `scripts/core/backup_db.py` — a database copy under `backups/<ts>/`.
- `scripts/core/make_clean_tar.py` — a clean project tarball (excludes venv, node_modules, caches,
  logs, DBs). Archive often: the archives are small, and older tarballs move to the backup drive.
- `scripts/core/seed_monitor_templates.py` — idempotent seed of the monitor workflow family
  (`rss-monitor` + market-watch templates and their triggers).
- `scripts/bench/run_bench.py` — THE BENCH: issues the fixed job set through the app's own chat
  endpoint and judges the turn's own numbers. Real paid turns, so it announces the cost and needs
  `--go`; `--list` and `--check-fixtures` are free.
- `local/scripts/file_roller.py` — session file rolling (status report / session plan archives).
