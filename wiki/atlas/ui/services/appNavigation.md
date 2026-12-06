---
title: appNavigation
type: atlas-service
path: frontend/src/services/appNavigation.ts
confidence: high
updated: 2026-12-06
verified: 2026-12-06
tags: [type/service, domain/navigation, status/active]
---

# appNavigation

**Path**: `frontend/src/services/appNavigation.ts`
**Type**: service — a module of pure functions and tables; no class and no instance

ONE navigator for "take me there" requests. The page map is **generated** from `config/routes.ts`
(`getNavigationRoutes`), so a page is reachable the moment it is routed and nobody hand-keeps a list. The one
hand-kept table is `ALIASES`: Settings' tabs are `useState` and invisible to the route table, which is why
"themes" needs an entry; and a second table, `TAB_APPS`, holds the five destinations that are tab apps rather
than routes (Exa, Message Center, Sessions, Agent Chat, Wiki).

## Exports

| Export | What it does |
|---|---|
| `pageMap()` / `pageMapPrompt()` | the generated map, and its text form (what Exa is handed) |
| `allDestinations()` | routes, then aliases, then tab apps — the listing's source |
| `LISTING_WORDS` | `list`/`lists`/`pages`/`all`/`everything` — the words that ask for the whole map. They sit **above** the fuzzy stage because a bare `list` used to resolve to SESSIONS (edit distance found "list" inside "session list") |
| `resolveTarget(raw, landing?)` | path / title / alias → a `NavTarget`, or a LOUD failure carrying candidates |
| `targetForPath(to, label?)` | what a bare PATH is — a page, or a tab app with no page route. The Search box's rows carry paths, and this is what tells them where to land |
| `openTarget(target, inPlaceNavigate?)` | the only entry point that acts on a target: a `tab` target goes to `openReusing` from `crossTab/navigationService`, a `route` target to the caller's navigate or `navigateTo` |
| `parseCommand(input)` | `nav`/`open`/`config`/`list`/`help`/`back`/`exa`/`info`/`dev`/`atlas`/`search` → `{ verb, typed, rest }`, `null` when no verb matches |
| `nearVerb(input)` | a **one-edit** typo of a verb or its alias, resolved **only** when no different verb is equally close; returns the word to suggest back |
| `landingFor(verb)` | the one place that decides a verb's axis: `open` lands `tab`, everything else `replace` |
| `noCommandAnswer(input)` | what a non-command input is told **without a model call** — the nav sidebar's behaviour; `help`-pointed and one line |
| `verbHelp(which?)` | the `help` text, generated from `COMMAND_VERBS`; an unknown verb answers with a near-verb suggestion |
| `resolveWikiCommand(cmd)` | `info` / `dev` / `atlas`: the best wiki hit, or candidates on a tie; `search` / `find`: EVERY hit across the whole wiki, nothing opened |
| `searchAll(terms)` | the `list` verb: PAGES + WIKI, grouped, **nothing opened** |
| `searchWiki(q, prefix?)` | the wiki's own search endpoint |
| `extractOpenRequest(reply)` | pulls the `OPEN: <path>` marker out of an Exa answer |
| `COMMAND_VERBS`, `OPEN_MARKER` | the vocabulary (eleven canonical verbs) and the marker string |

```typescript
interface PageEntry { path: string; title: string; description?: string }

interface NavTarget {
  to: string
  label: string
  kind: 'route' | 'tab'
  app?: TabApp
  landing?: Landing        // 'tab' | 'replace'; omitted means tab
  note?: string            // set when the target came from a near-miss
}

type NavResolution =
  | { ok: true; target: NavTarget }
  | { ok: false; error: string; candidates: PageEntry[] }
```

## Rules the code enforces

- a target that is not in the map **fails loudly** — opening a plausible 404 because it looked right is worse
  than saying so
- typos resolve only when one candidate is **strictly nearer** than the runner-up, and the correction is stated
  ("read as …"), never silent
- ties break on the user's own evidence — a structural segment they named, the leftover noun in the title, a hub
  note — and otherwise return candidates
- navigation opens a **new tab** with ONE WINDOW NAME PER DESTINATION (`cog-<path>`), and a repeat request
  **switches to the tab that already has it rather than stacking a duplicate — without navigating it**. The
  switch asks for the window with no url (`openReusing`); `window.open(url, name)` on an existing window both
  focuses AND re-navigates it, which was measured and is destructive for a tab holding state. Agent Chat is
  exempt by design (see [[dev-notes/frontend/keyboard-and-focus|Keyboard and Focus]])
- **two axes, not one**: `nav`/`goto` move the current page, `open`/`show` take a new tab. The axis travels into
  `resolveTarget`, where it is what breaks a dual name (`nav messages` → the page, `open messages` → the tab)

## Data Flow / Notes

- **`searchWiki()` is the one raw `fetch` in this module** (`/api/v1/wiki/search?q=…`), not `apiClient`: no
  auth header, no retry, no timeout policy, and a non-OK response throws rather than returning an envelope.
- `verbHelp()` **throws** when a verb has no `VERB_HELP` line, so a verb added to the set without one fails
  loudly instead of hiding.
- `nearVerb()` ignores words shorter than three characters and refuses a distance above one — a wider net starts
  inventing verbs.
- Aliases (`goto`→`nav`, `show`→`open`, `conf`/`configure`→`config`, `find`→`search`) keep the typed word in
  `ParsedCommand.typed`, so a confirmation echoes what the user wrote.

## Dependencies

| Dependency | Type | Purpose |
|---|---|---|
| `getNavigationRoutes` | `config/routes.ts` | the generated page map |
| `navigateTo`, `openReusing`, `tabAppPath`, `TabApp` | `services/crossTab/navigationService` | the actual window mechanics |

## Consumers

`components/features/agentInteraction/useCommandBox.ts` — the only consumer, which uses the parser, the
resolver, `openTarget`, `allDestinations`, `pageMapPrompt`, `extractOpenRequest` and `noCommandAnswer`.

## Related

- [[atlas/ui/services/navHistory|navHistory]] — the shortcut list the same box renders
- `frontend/src/components/features/agentInteraction/useCommandBox.ts` — the box
- [[dev-notes/frontend/command-box]] — the current-state dev reference for the two mounts

## Deprecation / Obsolete Notes

Active. One consumer, but it is the whole "take me there" surface of the app.
