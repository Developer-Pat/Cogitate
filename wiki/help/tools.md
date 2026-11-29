---
title: Tool Management
category: tools
subtopic: Overview
order: 1
confidence: high
created: 2026-07-27
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Tool Management

Tools extend what agents can do — connecting them to external
services, data sources, and system capabilities. The Tool Management
page shows the tool registry: every tool known to the system, with
its inputs, outputs, and status.

## What the registry shows

The table lists each tool with:

- **Name** — the tool's identifier and a one-line description, with its
  topic tags beneath.
- **Type** — builtin tools ship with the system; custom tools can be
  registered.
- **Capability** — the category of thing the tool can do
  (`file-write`, `agent-admin`, `system-diag`...). Tools with the same
  capability are interchangeable choices for the same job (e.g.
  several search providers all provide `web-search`).
- **Status** — Active / Inactive.
- **Access** — the tool's registry tier. **Keyed** tools change or
  manage things (managing agents, provider or workflow settings) and
  need the tool enabled for the agent before it can call them. **GRAS**
  tools ("safe to execute without grants" — read-only or workspace-scoped)
  work as soon as they're enabled.
- **Actions** — the row menu (see below); the row checkbox feeds the
  bulk bar.

The header filters the list: **Search** (name or description), **Type**,
**Tags**, and the **All / Active / Inactive** status tabs.

## Actions

The row's ⋮ menu:

- **Manage Permissions** — the tool's default access level (Read /
  Execute / Write / Admin / Denied) and any collection-specific
  permissions.
- **Add to Collection** — put the tool into a toolkit.
- **Duplicate** — not implemented yet; it says so in a toast.
- **Delete** — removes the tool definition and every agent's assignment
  of it, after one confirming press. Built-in tools (the app's own) are
  refused: the item and its selection box are dimmed, and the tooltip
  says why. The bulk bar's **Delete N** deletes the ticked rows at once
  (with **Clear selection** beside it).

**Toolkits** — a toolkit is a named set of tools. Toolkits are how
tools actually reach an agent: attach a toolkit to an agent and its
tools become part of that agent's surface. Manage them on the
**Toolkits** page (Utilities → Toolkits).

## How tools reach agents

Merely existing in the registry isn't enough. An agent's tool surface
is built from what it **owns**: attach **toolkits** to the agent (Agent
Profiles → **Collections** tab → Toolkits) and the surface becomes the
union of those toolkits' tools. An agent that owns no toolkit keeps the
default surface configured per-agent on the Tools tab. A keyed tool
still needs to be enabled for that agent before the runtime will call
it.

## Related

- [Agent Profiles](/wiki/help/agent-profiles) — enabling tools per agent
