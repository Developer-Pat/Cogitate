---
title: Macros
type: atlas-page
path: frontend/src/pages/Macros.tsx
confidence: high
updated: 2026-12-01
verified: 2026-12-01
tags: [type/page, domain/atlas-ui]
---
# Macros

**Component**: `frontend/src/pages/Macros.tsx`
**Route**: `/macros` (`frontend/src/config/routes.ts`, title "Macros", `requiresAuth: true`, icon `collection`, breadcrumb "Macros"); sidebar **Configuration** → "Macros"
**Last Updated**: 2026-12-01

## Purpose

The authoring surface for the macro system: **meta-topics** (named collections of up to five topic mappings) and the **macro sets** behind them — the F1–F5 texts the chat keyboards insert. It also backs meta-topics up to, and restores them from, server-side files, and offers an Ask Exa hand-off for bulk macro work.

**DB rows only** — when the chat has selected an agent, the store also carries the synthesized **Personal** meta topic (id `-1`, the agent's `agents/<key>/macros/` sets). This page hides it (negative ids are filtered from its list and its selector passes `dbOnly`): the page edits DB rows and a Personal set lives in the agent's workspace, not in a row.

## Key Features

- **Two-panel layout** — the left panel lists the selected meta-topic's five topic slots (M1–M5); the right panel is the F-key editor for the selected slot's macro set.
- **Meta-topic selection** — `TopicFlyoutButton` ("Select Meta") opens the flyout that picks the active meta-topic and marks a default (★). There is no reload control: the app-wide `useMacroSync` (mounted in `App.tsx`) reloads the banks when another window publishes macro changes.
- **Meta-topic title row** — click the name to rename inline; click the description to edit it inline.
- **The A-Key source readout** — under the title, shows the meta-topic feeding the chat keyboard's A1–A5 bank for the active surface (`surface: agent|exa`), or "none — A-keys deactivated". The selection itself is made on the chat input's A selector, not here.
- **The toolbar** — Select Meta beside a three-dot menu: Create meta-topic, Delete meta-topic (confirmation), Clear selection, Save to file, Load from file. Ask Exa and Help sit in the page header.
- **Topic slots** — sortable rows: drag (`≡`) to reorder the mappings, `✕` to remove one, and a per-row flyout to remove it from the topic or delete the underlying macro set. "+ Add Topic" opens a picker of macro sets not yet mapped; a new mapping is sliced to five.
- **F-key editor** — rename the macro set's topic (the backend also repoints every meta-topic mapping that named the old topic), edit its description and `f1`–`f5`, Save; a Clear button left of Save empties the form without deselecting the meta-topic.
- **Empty slots clear the form** — selecting an M slot with no mapping loads nothing rather than falling back to the first mapping.
- **Ask Exa** — the header button opens the Exa panel with a macro-generation hand-off that embeds the `cogitate-macro-management` skill (discover existing sets, then create/update macro sets and meta-topics through the API). The hand-off surfaces with Send/Discard and no auto-fire.
- Every mutation reports through `useNotificationStore`.

## Components Used

| Component | Path | Purpose |
|---|---|---|
| TopicFlyoutButton | `frontend/src/components/features/agentInteraction/TopicFlyoutButton.tsx` | "Select Meta" button + flyout of all meta-topics; select active, mark default (★) |
| SortableTopicRow | defined inline in `Macros.tsx` | Sortable row per topic slot: drag handle (`≡`), label, delete (`✕`) |
| AskExaButton | `frontend/src/components/agentPanel/AskExaButton.tsx` | Header hand-off button |
| HelpButton | `frontend/src/components/help/HelpButton.tsx` | Help drawer, context `macros` |
| DndContext / SortableContext | `@dnd-kit/core`, `@dnd-kit/sortable` | Drag-and-drop container and sortable list (closest-center collisions, vertical strategy) |
| MoreVertical / Plus / Trash2 / RotateCcw | `lucide-react` | Toolbar and row icons |

## Hooks Used

| Hook | Path | Purpose |
|---|---|---|
| usePageTitle | `frontend/src/hooks/usePageTitle.tsx` | Title "Macros", description "Manage your macro sets and meta topics" |
| useSystemMacrosStore | `frontend/src/stores/macroSetsStore.ts` | Reads `metaTopics`, `macroSets`, `selectedMetaTopicId`, `aKeysMetaTopicId`, `surface`; exposes `loadMetaTopics`, `loadAllMacros`, `selectMetaTopic` |
| useNotificationStore | `frontend/src/stores/notificationStore.ts` | Success/error toasts |
| useSensor / useSensors / useSortable | `@dnd-kit/core`, `@dnd-kit/sortable` | Pointer sensor (8 px activation) and per-row sortable behaviour |
| useState / useEffect | `react` | Editor form, flyouts, rename modes, saving flags, mount loads |

## Data Flow

1. **Mount** — `loadAllMacros()` (`GET /api/v1/macros?all=true`) and `loadMetaTopics()` (`GET /api/v1/macros/meta-topics`), both raw `fetch` inside the store.
2. **Selection resolution** — the store keeps the surface-scoped saved selection (localStorage `cogitate_selected_meta_topic[:surface]`) when it still exists; otherwise the shipped pack's F binding for that surface (`GET /api/v1/macros/macro-packs`), then the built-in "System Guide" topic, then the first topic, then none. Selecting persists per surface; a warning toast fires when the install has no meta-topics.
3. **Editor population** — an effect watches `selectedMetaTopicId` / `metaTopics` / `macroSets` / `selectedTopicIndex` and derives `editingMacro` from `topic.topic_mappings[selectedTopicIndex]`, mapping `f1_macro`–`f5_macro` to `f1`–`f5`.
4. **Mutations** — the page posts raw `fetch` calls, reloads the store list and shows a toast: rename, description, reorder (`arrayMove`), remove mapping, add mapping, delete macro set, create/delete meta-topic.
5. **Backup / restore** — Save posts the meta-topic to a server file; Load fetches the saves list, posts the chosen folder, then reloads meta-topics, selects the returned `meta_topic_id`, reloads macro sets and repopulates the editor.

## State

`useSystemMacrosStore` holds `macroSets`, `metaTopics`, `selectedMetaTopicId`, `defaultMetaTopicId`, `aKeysMetaTopicId`, `surface`, `packBindings`, `hasNoTopics` and loading flags. Local: `editingMacro`, `selectedTopicIndex`, the three rename modes, `showDeleteFlyout`, `showAddPicker`, `showLoadPicker`, `confirmDeleteMetaTopic`, `availableSaves`, `savingMeta`, `loadingMeta`, `isSaving`.

## API Endpoints Called

All calls use raw `fetch` (page and store), with `Content-Type: application/json` where a body is sent.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/macros?all=true` | Load all macro sets |
| GET | `/api/v1/macros/meta-topics` | List meta-topics (`{meta_topics: [...]}`) |
| GET | `/api/v1/macros/macro-packs` | The shipped pack F/A bindings per surface |
| POST | `/api/v1/macros/meta-topics` | Create a meta-topic (`name`, `description`, `topic_mappings`, `namespace`, `is_active`) |
| PUT | `/api/v1/macros/meta-topics/{id}` | Rename, edit description, or replace `topic_mappings` |
| DELETE | `/api/v1/macros/meta-topics/{id}` | Delete the selected meta-topic |
| POST | `/api/v1/macros/meta-topics/{id}/save` | Save the meta-topic to a server file |
| GET | `/api/v1/macros/saves` | List saved meta-topics (`{saves: [{folder, name, description, macro_set_count}]}`) |
| POST | `/api/v1/macros/meta-topics/load/{folder}` | Load a saved meta-topic (returns `{meta_topic_id}`) |
| PUT | `/api/v1/macros/{id}` | Update a macro set (`topic`, `description`, `f1_macro`–`f5_macro`) |
| DELETE | `/api/v1/macros/{id}` | Delete a macro set |

## Related Pages

- [[atlas/ui/pages/AgentInteraction|Agent Interaction]] — the chat page whose macro keyboard (F1–F5 / M1–M5 / A1–A5) reads the same `useSystemMacrosStore`.
