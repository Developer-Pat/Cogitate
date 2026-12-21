---
title: Settings & Configuration
category: settings
subtopic: Overview
order: 1
confidence: high
created: 2026-07-27
updated: 2026-12-21
verified: 2026-12-21
tags: [domain/help]
---

# Settings & Configuration

The app's own preferences, in four tabs (the address follows the tab:
`/settings?tab=general`, and so on). Provider and key setup is not here —
that lives on Setup and the Provider Dashboard.

## Appearance

- **Theme** — 🌙 Dark, ☀️ Light, 🎨 Vibrant; **Auto Theme** follows the
  system preference.
- **Theme Enhancements** — Font Size (12–24px), Compact Mode, Ghost Chat
  Bubbles, Quiet Mode, Keep the Command Box Open, Chat Auto-Scroll (On demand /
  Follow always / Off — whether the chat view follows new content), Show Animations, Reduced
  Motion, High Contrast.
- **Save Appearance** — writes the changes; they are stored with the
  install's settings (backend), not only in this browser.

## General

- **Language** — English, Spanish, French, German.
- **Time Zone** — the four offsets the picker offers (America/Chicago,
  America/Los_Angeles, America/New_York, Europe/London).
- **Title Generation** — points at **Local Services**, where the model and
  the auto-title toggle live.
- **Macro Development** — *Show macro IDs in tooltips*: puts the macro set's
  stable ID (e.g. `ID=29`) in the M-key and F-key tooltips.
- **Save Preferences**.

## Notifications

The same notification-sound preferences as the Notifications page: **Play a
sound with toasts**, **Sound level** (error / warning / success / info),
**Volume**, the **Temporary Mute** (30s / 1h / ∞), and **Save**. The
per-class sounds are on Notifications → Events.

## Data

- **Workflow runs** — how much the run store holds: runs kept, debug-snapshot
  size, the oldest and newest run.
- **Retention windows** — debug snapshots (days), runs (days), abandoned
  after (hours), prune at (hour, UTC), and **Prune automatically**. **Save
  the windows** persists them; **Preview** shows what a prune would remove;
  **Prune now** runs it.
- **Export Settings** downloads the settings as JSON; **Import Settings**
  restores them from one; **Reset to Defaults** returns every setting to its
  default.

## Tips

- API keys live in the project `.env` (the env-key store), not the
  database.
- The title-generation controls live on Local Services — capability config
  belongs with the capability, not in user preferences.
