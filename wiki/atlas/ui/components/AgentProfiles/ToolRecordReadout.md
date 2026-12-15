---
title: ToolRecordReadout
type: atlas-component
path: frontend/src/components/AgentProfiles/ToolRecordReadout.tsx
confidence: high
updated: 2026-12-15
verified: 2026-12-15
tags: [type/component, domain/atlas-ui]
---

# ToolRecordReadout

**Path**: `frontend/src/components/AgentProfiles/ToolRecordReadout.tsx`

## Purpose

The per-agent tool record's readout: what this agent did with the tools it was offered, rolled up by
the backend over its saved chat turns (`AgentResponse.tool_record`). Rendered in two places on the
agent profiles page — the profile detail's **Tools** tab (the card) and the profile list row (the
compact line, so two agents can be compared at a glance). The numbers are never computed here.

## Props

| Prop | Type | Default | Purpose |
|---|---|---|---|
| `record` | `ToolRecord \| null \| undefined` | — | the served `tool_record`; absent or zero turns renders NOTHING (never a zero row) |
| `compact` | `boolean` | `false` | the list's one-line form (`{calls} calls · {blocked} refused · {failures}`) |

## The copy — `utils/toolRecord.ts`

`describeToolRecord(record)` produces the lines both forms show, keeping the two absences apart:

- **offers** — `offered on N of M turns` when every turn carries the denominator;
  `offered on N of M recorded turns (K not recorded)` when only some do; `tools offered: not
  recorded` when none does (an old row without `tools_offered` is NOT a zero offer).
- **usage** — `{calls} calls · {blocked} refused`.
- **failures** — `0 failures`, or `{n} failure(s): <class> <count>, …` with classes largest first
  and `unnamed` last (merged as recorded — both error vocabularies).
- **aria** — the whole sentence for `aria-label` (`N recorded chat turns — …`).

The full card adds the turn count and `last <date>` from `last_at`.

## Paths

`frontend/src/components/AgentProfiles/ProfileDetail.tsx` (Tools tab, above `AgentToolsTab`) and
`frontend/src/components/AgentProfiles/ProfileList.tsx` (compact line after the budget read).

## Related

- [[atlas/ui/components/AgentProfiles/ProfileDetail|ProfileDetail]] — the Tools tab's home for the card
- [[atlas/ui/components/AgentProfiles/ProfileList|ProfileList]] — the compact line
- [[atlas/api/routers/agents|Agents API]] — `AgentResponse.tool_record`
