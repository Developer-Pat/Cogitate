---
title: LocalProviders
type: atlas-page
path: frontend/src/pages/LocalProviders.tsx
confidence: high
updated: 2026-12-20
verified: 2026-12-20
tags: [type/page, domain/atlas-ui]
---

# LocalProviders

**Component**: `frontend/src/pages/LocalProviders.tsx`
**Route**: `/providers/local` (`frontend/src/config/routes.ts`, title "Local Providers", `requiresAuth: true`, icon `server`, breadcrumb "Local Providers"); sidebar **Configuration** → "Local Providers"
**Last Updated**: 2026-12-01

## Purpose

The LOCAL-class roof of the provider split. The cloud page manages the SaaS catalog (curated models + browse + keys); this page is about the daemons the user runs: what is installed, whether the daemon is reachable, and what is loaded right now. **No curated manager and no keys — by class design**, not omission.

The page filters the provider list itself: `providerLocationOf(p) === 'local'` (memoized, because the probe effect keys on the array and a fresh array each render would re-probe every render).

## Two tabs

| tab | what it answers |
|---|---|
| **Occupancy** (default) | which daemon serves right now, and what each holds |
| **Daemons** | the local provider cards — reachability, the live probe, the settings |

Occupancy leads because the live state is why the page exists; daemon management is the second view.

## Occupancy — the read side

`fetchLocalOccupancy()` → `GET /api/v1/providers/local/occupancy`, answering `{daemons[], running[], generated_at}`. Each daemon carries `state`, `loaded_models` (what it holds now), `available_models` (what it can run — ollama's pulled catalogue, a llama.cpp router server's whole list), `default_model` (the row's own `config.default_model`, the install's model once adopted) and `kind` (the adopt door's vocabulary: `ollama` or `llama`). Each state:

- `healthy` → a `Serving` badge on the card and the daemon's **model list**: one row per `available_models` entry, with a `loaded` badge (when the daemon holds it) and an `install` badge (when it is the row's `default_model`), and a `Use` button. A healthy server with no models says "This server lists no models yet.";
- `down-by-occupancy` → `Swapped out`, a **choice, not an alert** — the title names who holds the GPU;
- `down` → `Stopped`.

The idle line (`No local daemon is running`) renders **only** when nothing runs: when a daemon serves, its own card carries the state, so no headline duplicates the grid. `Refresh` re-runs the probe; an occupancy read that fails says so in place rather than showing an empty grid.

## Choosing a model — the adopt press

`Use` on a model row opens the house [[atlas/ui/components/ui/Modal|Modal]] shell at `--dialog-width-md` stating what the press writes — the model becomes the install's model for chat, every enabled capability, the default provider and the shipped agents — and, when another model is loaded, the one-slot tradeoff (it unloads when the chosen model is first used; the daemon loads it on its first request). Confirming calls `adoptLocalModel({ provider_type: daemon.kind, base_url, model })` (`POST /api/v1/providers/local/adopt` — the one adopt path, which matches the row by address), toasts the outcome, then re-reads the occupancy and the provider list. A refusal is an error notification and the confirm stays open. Nothing on the daemon is started or stopped from this page — the existing `Start` / `Start instead` swap handoff is unchanged for a daemon that is not serving.

## Daemons — the live probe

One card per local provider, auto-probed when the tab opens (the probes are local and fast). Each card carries its OWN probe result — the single health system, no separate health dashboard:

- the status badge (`Connected` / `Unreachable` / the raw status), the latency in ms, the model count, and the message when the probe did not connect;
- **Edit** (the config modal), **Check** (re-run that card's probe), **Models** (`/providers/{id}/models`).

`Add Provider` opens `ProviderConfigModal` with `location="local"`, so the modal offers only the local types.

## The swap — the write side

**The page ASKS; the system agent RUNS.** `Start` / `Start instead` opens the house [[atlas/ui/components/ui/Modal|Modal]] shell at `--dialog-width-md`, which states the tradeoff first — starting a daemon while another serves stops that one and unloads what it has loaded; with nothing running it simply starts. Confirming calls `queueSwapRequest({text, label, queuedAt})` (a `localStorage` entry, `cogitate-swap-request`) and opens `/exa` in a new tab; the user sends the request from the Exa chat. Nothing is executed from this page.

## Data flow

| call | endpoint | notes |
|---|---|---|
| `useProviderConfig().providers` | `GET /api/v1/providers/config?include_inactive=true` | the class filter is applied here |
| `useProviderConfig().testProvider(id)` | `POST /api/v1/providers/config/{id}/test` | the one health check, per card |
| `useProviderConfig().createProvider/updateProvider` | `POST` / `PUT /api/v1/providers/config[...]` | through the config modal |
| `fetchLocalOccupancy()` | `GET /api/v1/providers/local/occupancy` | the occupancy read |
| `adoptLocalModel({provider_type, base_url, model})` | `POST /api/v1/providers/local/adopt` | the model choice's confirm (the one adopt path) |
| `queueSwapRequest(...)` | none — `localStorage` | the handoff to the Exa chat |

## State management

Local `useState` plus the `useProviderConfig` hook: `activeTab`, `occupancy` (+ loading/error), `probeResults` (per provider id), `probingIds`, the modal's `showConfigModal`/`modalMode`/`editingProvider`, `swapTarget`, `adoptTarget` and `adopting`. No store — the swap handoff is the only cross-surface communication and it goes through storage, not state.

## Related pages

- [[atlas/ui/pages/ProviderCapabilities|Capabilities]] — which service each capability uses, and its fallbacks
- [[atlas/ui/pages/ProviderModelsBrowser|Provider Models Browser]] — the installed models a card links to
- [[atlas/ui/pages/ProviderDashboard|Provider Dashboard]] — the cloud class of the same split
- [[atlas/ui/pages/ExaChat|Exa Chat]] — where a queued swap request is sent
- [[atlas/ui/hooks/useProviderConfig|useProviderConfig]] — the list/create/update/test hook this page drives
- [[atlas/ui/components/features/providers/ProviderConfigModal|ProviderConfigModal]]
- [[atlas/api/routers/providers|Providers API]]
