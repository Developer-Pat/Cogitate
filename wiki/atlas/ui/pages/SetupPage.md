---
title: SetupPage
type: atlas-page
path: frontend/src/pages/SetupPage.tsx
confidence: high
verified: 2026-12-02
updated: 2026-12-02
tags: [type/page, domain/atlas-ui]
---

# SetupPage

First-run setup page (tabbed, not a wizard).

## Location & integration

- Route `/setup` (routes.ts) + sidebar link (App.tsx, Utilities)
- First-run auto-redirect: `FirstRunRedirect` component (App.tsx,
  inside Router) — redirects to /setup when zero working keys AND
  zero chat history; localStorage flag prevents re-fire; never fires
  once configured

## Tabs

| Tab | Content |
|---|---|
| Express | The short path: `GET /api/v1/setup/express` lists the model picks, `POST /api/v1/setup/express/{key}/apply` applies one — one model, one key, one press (`components/features/setup/ExpressSetup`) |
| Overview | The readiness verdict: `GET /api/v1/setup/readiness` (one call, measured in `domain/providers/readiness.py`) → four items — provider+key, chat model, agents, Exa's runtime (optional, never counted). Each item links to where it is fixed; a failed call says it cannot say |
| Local LLM | The RESULT: [[atlas/ui/components/features/setup/LocalLLMTab|LocalLLMTab]] reads `GET /api/v1/providers/local/discover` (row or no row), renders what answered with the models it lists, adopts one through `POST /api/v1/providers/local/adopt`, and dials a typed address for a server on another box |
| API Keys | Reuses `ProviderKeyManager` (writes .env — the secrets store) |
| Default Model | The ACT: [[atlas/ui/components/features/setup/SetupDefaultModel|SetupDefaultModel]] — provider + model, pending until Save |
| Agent | Link to Agent Profiles + Chat |

## Help

Per-tab HelpButton contexts: `setup-express`, `setup-overview`, `setup-local`,
`setup-keys`, `setup-model`, `setup-agent` (plus `setup-install` for the install
path) → `wiki/help/setup-*.md`. HelpModal machinery reused.

## Notes

- Keys decision: .env is THE secrets store; the Keys tab here reuses
  `ProviderKeyManager`, and the cloud-providers page no
  longer hosts a Keys or Default tab of its own (a setup act lives on the
  Setup page).
- The page computes nothing of its own (no POST to provider id 1, no
  `agentReady`); both the verdict and the Express picks are the backend's.
- Tested: `src/pages/__tests__/SetupPage.test.tsx` (7 tests).
