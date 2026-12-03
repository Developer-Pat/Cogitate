---
title: ToolConfigModal
type: atlas-component
path: frontend/src/components/features/agentTools/AgentToolManager/ToolConfigModal.tsx
confidence: high
updated: 2026-12-03
verified: 2026-12-03
tags: [type/component, domain/atlas-ui]
---

# ToolConfigModal

**Path**: `frontend/src/components/features/agentTools/AgentToolManager/ToolConfigModal.tsx`

## Purpose

The per-tool configuration editor. The form is generated from the tool's JSON Schema
(`agentTool.tool.config_schema`), so any tool's settings render without hardcoded fields, and a
**JSON Editor** tab exposes the same object as raw text. The component is presentational: saving
hands `onSave(toolId, config)` to the parent, which persists through
`agentToolService.updateAgentTool` → `PUT /api/v1/tools/agents/{agentId}/tools/{toolId}`.

`isOpen === false` renders `null`.

## The shell

A hand-rolled fixed overlay (`fixed inset-0 z-50`, `bg-black bg-opacity-50`) with a
`sm:max-w-2xl` panel — not the house `<dialog className="modal">`; it has no Escape handler and no
`role="dialog"`. Clicking the overlay calls `onClose`, as do Cancel and the ✕.

Header `Configure {toolName}`, tabs **Form** / **JSON Editor**, and a footer showing
`Tool ID: {agentTool.tool_id}` with Cancel and **Save Configuration** (disabled while the JSON tab
holds invalid JSON).

## Form tab

- Fields come from `schema.properties`; `title` is the label (fallback: the key), `required` comes
  from `schema.required`, and `description` renders under the control.
- No properties → the Settings icon and "This tool has no configuration options."
- Control by type: `string` + `format: "password"` → password input inside a
  `tooltip tooltip-right` reading "Sensitive value — stored with the tool's config"; `string` + `enum` →
  `<select>` (with a "Select an option" placeholder); plain `string` → text input;
  `number` / `integer` → number input honouring `minimum` / `maximum`; `boolean` → checkbox; any
  other type → a JSON textarea that keeps the raw string when the content will not parse.

## JSON Editor tab

A textarea over the pretty-printed config. Valid JSON replaces `config`; invalid content sets
`jsonError` to `Invalid JSON`, shows it under the area, and blocks **Save Configuration**.

## Seeding

On mount and whenever `agentTool` changes: the fields are regenerated, and the config starts as
`agentTool.config` with any missing key filled from that field's schema `default`. A tool with no
`schema` leaves the field list empty and the JSON textarea at its initial empty string.

## Saving

`handleSave` calls `onSave(agentTool.tool_id, config)` — the TOOL id, not the association's `id`.
The modal does not close itself; the parent decides what happens next.

## Props

```typescript
export interface ToolConfigModalProps {
  isOpen: boolean
  onClose: () => void
  onSave: (toolId: string, config: unknown) => void
  agentTool: AgentToolResponse
}
```

`FormField` (internal): `{ name, label, type, description?, default?, required, enum?, minimum?,
maximum?, pattern?, format? }`.

## Related

- [[atlas/ui/components/features/agentTools/AgentToolManager/AgentToolManager|AgentToolManager]] —
  the parent that owns `configModalOpen` / `selectedTool` and persists the save.
- `types/tools.ts` — `AgentToolResponse`, `AgentTool`, `ToolSummary` (the `config_schema` carrier).
- `components/features/agentTools/index.ts` — the barrel re-export.
