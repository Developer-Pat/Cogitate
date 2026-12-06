---
title: ToolConfigModal
type: atlas-component
path: frontend/src/components/features/agentTools/AgentToolManager/ToolConfigModal.tsx
confidence: high
updated: 2026-12-03
verified: 2026-12-06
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

The editor is a body: the modal is rendered through the house shell
([[atlas/ui/components/ui/Modal|Modal]]) at `--dialog-width-lg`, so Escape, focus containment and
the `dialog` role come from the native element. **Mounted is open** — the parent
(AgentToolManager) renders it only while `configModalOpen` is set, and a backdrop click, Cancel, ✕
or Escape all end in `onClose`.

Header `Configure {toolName}`, tabs **Form** / **JSON Editor** (`role="tablist"` / `role="tab"` with
`aria-selected`), and a footer showing `Tool ID: {agentTool.tool_id}` with Cancel and **Save
Configuration** (disabled while the JSON tab holds invalid JSON). Every control is a `type="button"`;
the ✕ carries a "Close" tooltip.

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
`schema` leaves the field list empty (the Form tab says there is nothing to configure) while the
JSON textarea carries the stored config — `{}` when there is none — never an empty string.

## Saving

`handleSave` calls `onSave(agentTool.tool_id, config)` — the TOOL id, not the association's `id`.
The modal does not close itself; the parent decides what happens next.

## Props

```typescript
export interface ToolConfigModalProps {
  onClose: () => void
  onSave: (toolId: string, config: unknown) => void
  agentTool: AgentToolResponse
}
```

`FormField` (internal): `{ name, label, type, description?, default?, required, enum?, minimum?,
maximum?, pattern?, format? }`.

## Related

- [[atlas/ui/components/ui/Modal|Modal]] — the shared shell that supplies the dialog, its Escape and
  its backdrop.
- [[atlas/ui/components/features/agentTools/AgentToolManager/AgentToolManager|AgentToolManager]] —
  the parent that owns `configModalOpen` / `selectedTool` and persists the save.
- `types/tools.ts` — `AgentToolResponse`, `AgentTool`, `ToolSummary` (the `config_schema` carrier).
- `components/features/agentTools/index.ts` — the barrel re-export.
