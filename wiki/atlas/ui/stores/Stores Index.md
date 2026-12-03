---
title: Stores Index
type: atlas-index
path: frontend/src/stores
confidence: high
verified: 2026-12-03
updated: 2026-12-03
tags: [type/index, domain/atlas-ui]
---

# Stores Index

The Zustand stores — the client-side state for agents, chat, workflows, and UI preferences.

Three modules in `frontend/src/stores/` have no page of their own:
`notificationConfigStore.ts` (notification preferences read by the toast gate),
`testingSavePreference.ts` (the Testing Dashboard's save destination) and
`workflowToastPreference.ts` (the workflow-toast on/off switch).

## Inventory

- [[atlas/ui/stores/agentProfilesStore|agentProfilesStore]]
- [[atlas/ui/stores/agentStore|agentStore]]
- [[atlas/ui/stores/cognitiveHubStore|cognitiveHubStore]]
- [[atlas/ui/stores/macroSetsStore|macroSetsStore]]
- [[atlas/ui/stores/messageStore|messageStore]] — the system message queue behind the bell and the Message Center
- [[atlas/ui/stores/notificationStore|notificationStore]]
- [[atlas/ui/stores/promptHistoryStore|promptHistoryStore]] — the record of prompts the user has sent
- [[atlas/ui/stores/settingsStore|settingsStore]]
- [[atlas/ui/stores/streamStore|streamStore]]
- [[atlas/ui/stores/syncQueueStore|syncQueueStore]]
- [[atlas/ui/stores/systemStore|systemStore]]
- [[atlas/ui/stores/types|types]]
- [[atlas/ui/stores/uiStore|uiStore]]
- [[atlas/ui/stores/userStore|userStore]]
