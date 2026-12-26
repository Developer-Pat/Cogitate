---
title: Dev Notes — Design
type: atlas-index
confidence: high
verified: 2026-12-02
updated: 2026-12-23
tags: [type/index, domain/design]
---

# Design — Dev Notes

The **why-we-build-this-way** layer. Where `architecture/` documents
how the system IS built (structure, topology, patterns), design notes
document the PHILOSOPHY that drives those structures — the principles
we hold and why, distilled from real decisions.

These are forward-looking and transferable: they apply to the next
feature, not just the last one.

## Pages

- [[dev-notes/design/research-framework|The Research-Framework Identity]] —
  Cogitate's purpose: the factoring hypothesis — small models do the grunt,
  capable agents orchestrate
- [[dev-notes/design/honesty-loop|The Honesty Loop]] — the
  verification loop: operate → verify → record → report. The
  framework insight (honesty = loop property, trust =
  f(verification coverage)), the verify tools, the
  verification store, the panel surface, the limits. The Exa
  program's verification layer.
- [[dev-notes/design/integration-boundaries|Integration Boundaries]] —
  integrating EXTERNAL systems (agents, services): thin clients,
  enforcement points, boundaries, vendor neutrality. Founded on the
  external-agent / consulting-agent integration.
- [[dev-notes/design/control-system|The Control System]] — the UI
  house rules: hue meanings, the one-solid-CTA ladder, the selected
  state, Quiet Mode, the tooltip + expander + dropdown rules, the
  cascade law. Distilled from the UI-loudness passes (start here
  before any page's button/badge work).
- [[dev-notes/design/ui-redesign-vision-reports|UI Redesign Reports via Exa's Vision]] —
  the dual-brain howto: the main brain orchestrates, the vision model reads the
  screenshot and writes the report
- [[dev-notes/design/packaging|Packaging and Ownership]] — the three layers
  (system, application, agent): what each ships from, what each owns, the
  manifests, the install/uninstall transaction, and the model a package needs (the match, the
  override, the POST)

## Reading order

Start with integration-boundaries — it is the most complete.
