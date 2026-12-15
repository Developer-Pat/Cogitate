---
title: Dashboard
category: dashboard
subtopic: Overview
order: 1
confidence: high
created: 2026-07-27
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Dashboard

The dashboard is the home page — a launchpad for the main features,
the install's verdict, the app's own lifecycle, and a message preview.

## Quick Navigation

Five cards: **Agent Chat** (`/agent-interaction`), **Sessions**, **Logs**,
**Wiki** (the project knowledge base), and **Setup**. The Setup card carries
the one readiness state — `ready`, or what is still missing — and opens
`/setup`.

## The System card

The readiness verdict, first on the page so an install that cannot answer
does not look completely healthy. It reads one sentence (for
example **Ready — a model answers and agents are installed**), offers
**Review setup**, and refreshes from the same `/api/v1/setup/readiness`
payload as Setup → Overview and `./cogitate.sh verify`.

## Application Lifecycle

**Last exit** says how the previous run ended — **Clean exit**, **Died
mid-shutdown**, **Died while running**, or **No record** (a first run and a
wiped store look identical, so it claims nothing).

- **Stop** and **Restart** control the app itself; each asks for a
  confirmation first. The page stops responding once the request is
  accepted — that is the expected outcome, not an error.
- The launcher prints a clean-exit record on a normal shutdown, which is
  how the next visit can tell a clean exit from a crash.

## Visual Check Links

A short list of pages worth a human look after a UI change — the Component
Gallery, Agent Profiles, Workflow Automation, Provider Dashboard, Image
Management, Collections, Sounds and Workflow Templates — each with the
token or control it is checking.

## Header indicators

- **Backend status dot** — green when the backend API is reachable.
  If it's red, the UI will still work but live data (stats, sessions,
  chat) won't load.
- **Version tag** — the current app build.
- **Build mode** — a **`DEV`** or **`PROD`** badge naming which build you are
  being served; hover it for the difference in one line. **Development** is
  the working build: unbundled and unminified, so it renders slower but
  picks up edits the moment they are saved. **Production** is the bundled,
  minified build — the one a deployment runs, and the one to use when you
  want to see the app the way a user would. The badge reports the **build,
  not the address**: a scratch server and a deployed one can both be `PROD`,
  and both would be right.
- **Switch to production** / **Switch to development** — moves the frontend
  between the two builds. It keeps the **same address**, so you stay signed
  in and your sessions, settings and open tabs are untouched. Switching **to
  production builds first** and swaps the server only if that build
  succeeds — a failed build leaves the running app exactly as it was. When the
  switch lands, every other open tab reloads onto the new build by itself; a
  tab that was asleep (or a switch made from the terminal) shows a **New Build
  Available!** banner when you return to it — press **Reload**.
- **Clear Cache** — clears the browser's cached copy and reloads.
- **Help button** — opens this help drawer.

## The Messages card

The **Messages** card shows the recent system messages + the unread
count — click **View all** to open the Message Center page.

## Related

- [Chat & Agent Interaction](/wiki/help/chat)
- [Logs](/wiki/help/logs)
- [Setup — Overview](/wiki/help/setup-overview)
