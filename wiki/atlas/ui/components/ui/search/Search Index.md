---
title: Components — ui/search
type: atlas-index
path: frontend/src/components/ui/search
confidence: high
updated: 2026-12-05
verified: 2026-12-05
tags: [type/index, domain/atlas-ui]
---

# Components — ui/search

**No search components live here.** The directory holds one barrel, `index.ts`, which re-exports the
search TYPES from `@/types/search`; nothing imports it, and the 425-line `README.md` beside it
specifies a component family (`GlobalSearch`, `SearchSuggestions`, `SearchHistory`,
`AdvancedFilters`) that does not exist in this tree. The app's live search UI is elsewhere:
`components/features/agentInteraction/NavSearchSection.tsx` and `AgentSelector.tsx`.

## Inventory

- `index.ts` — type re-export barrel, no component

