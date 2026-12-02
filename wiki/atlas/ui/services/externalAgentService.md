---
title: externalAgentService
type: atlas-service
path: frontend/src/services/externalAgentService.ts
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/service, domain/agents, status/active]
---

# externalAgentService

**Path**: `frontend/src/services/externalAgentService.ts`
**Type**: service (a module of functions, not an object singleton)

The frontend client for the Exa (external ACP agent) backend at
`/api/v1/external-agent`: config and live status, the restart, the activation
decision, and Exa's own model.

## Methods

| Function | Endpoint | Returns |
|---|---|---|
| `getExternalAgentConfig()` | `GET /api/v1/external-agent/config` | `ExternalAgentConfig` (command, cwd, `enabled`, brains, permission tier, limits, face) |
| `updateExternalAgentConfig(patch)` | `PUT /api/v1/external-agent/config` | the updated `ExternalAgentConfig` |
| `getExternalAgentStatus()` | `GET /api/v1/external-agent/status` | `ExternalAgentStatus` — connected, `enabled`, `runnable`, `blocked_reason`, session, model |
| `restartExternalAgent()` | `POST /api/v1/external-agent/restart` | `{ status: "restarted" }` |
| `activateExa()` | `POST /api/v1/external-agent/activate` | `ExaActivation` — the decision, what it seeded, and whether a model is still needed |
| `deactivateExa()` | `POST /api/v1/external-agent/deactivate` | `ExaActivation` |
| `getExaModel()` | `GET /api/v1/external-agent/model` | Exa's model/provider/base_url/reasoning_effort/vision_model, plus this install's model as `offer` |
| `updateExaModel(patch)` | `PUT /api/v1/external-agent/model` | `{ status, model, provider, reasoning_effort }`; throws the backend's refusal message on an undialable provider |
| `setExternalAgentFixMode(on)` | `POST /api/v1/external-agent/fix-mode` | `{ fix_mode, granted }` — the session-scoped YOLO grant |

## Types

```ts
interface ExternalAgentConfig {
  enabled?: boolean        // Exa ships switched OFF; activation is the user's decision
  command: string          // the ACP backend command
  cwd: string              // working dir; "" = the backend's cwd
  brains?: ExaBrain[]      // the quick-switch list — config, not bundle code
  permission_tier?: string // 'chat' | 'fix' | 'yolo'
  fix_mode?: boolean       // deprecated compat view of the tier
  max_turn_seconds?: number
  image?: string           // the face, a /static asset path
}

interface ExternalAgentStatus {
  connected: boolean
  enabled: boolean         // the user's decision
  runnable: boolean        // whether THIS machine can honour it (command on PATH)
  blocked_reason?: string | null
  session_id?: string | null
  command: string; cwd: string
  permission_tier?: string; fix_mode?: boolean; max_turn_seconds?: number
  model?: string | null; provider?: string | null
  error?: string | null
}

interface ExaActivation {
  enabled: boolean; runnable: boolean; blocked_reason?: string | null
  provisioned?: string[]   // what activation seeded, line by line
  model?: string | null; provider?: string | null
  needs_model?: boolean    // no model of its own — it cannot answer until one is chosen
  offer?: ExaModelOffer | null  // this install's chat model, as the one press that fills the gap
}
```

## Helpers

- **`modelAskFrom(res: ExaActivation)`** — one reading of "activated" vs "able to
  answer", shared by BOTH doors (the integrations page and the Exa chat page). On a
  home with no model the runtime's session fails as an opaque `RequestError:
  Internal error`, so the pages must ask before the user types.
- **`seededFileCount(log)`** — how many files activation seeded into Exa's home
  (`0` when it was already provisioned).

## Consumers

- `pages/AgentIntegration.tsx` — the activate/deactivate switch and the model card
- `pages/ExaChat.tsx` — activation from the chat door, and the model question
- `components/features/exa/ExaModelAskDialog.tsx` — the picker the question opens

## Notes

- `updateExternalAgentConfig` closes the running subprocess server-side so the next
  panel open spawns with the new config.
- `updateExaModel` does not silently succeed: the route returns `{error}` for a
  provider nothing can dial, and the client throws it so the card cannot toast a
  save that wrote nothing.
- `GET /model` carries `offer` — this install's chat answer, named as the field
  accepting it would write. Exa's model is never inherited silently.
