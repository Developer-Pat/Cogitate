---
title: Sounds
category: sounds
subtopic: Overview
order: 1
confidence: high
created: 2026-08-29
updated: 2026-11-29
verified: 2026-11-29
tags: [domain/help]
---

# Sounds

The notification-sound assets (the **wav-assets**): a small catalog of
WAV files the app can play when a toast fires.

## The catalog

- **Curated** — the sounds that ship with the app
  (`assets/notification-sounds/`, git-tracked): gentle-ping, soft-chime,
  end-of-run, alert and emergency, self-synthesized (no external
  sources, no license files).
- **Uploads** — WAV files you add (validated `audio/wav`, max 2 MB,
  content-deduped). Upload as many as you like; nothing is
  overwritten.
- **Restore curated** — re-copies any missing curated sound back into
  the store (additive only; your uploads are untouched).
- The configured notification sound is marked **in use** and cannot be
  deleted — pick another first.

## Where the toast settings live

The play toggle, the per-class sounds, the sound level and the volume
are on **Notifications** (Configuration → Notifications), not on this
page. This page is the asset store: upload, preview, restore, and see
which sound the toasts are using.

The browser's **autoplay policy** blocks audio until the first click
on the page. When a play is blocked, a **"The browser blocked the
sound — click here to play"** banner appears above the toasts — one
click enables the audio alerts (and the sticky cycle resumes on its
next tick).

## Exa's announcements

The **send_notification** tool (the Exa agent's surface) sends a
notification through the same chain: a toast + the center record +
the class sound. Exa announces completions, findings, and the
attention-critical cases (the sticky flag makes it stay + cycle).

The tool can carry a **link** (+ a label): the toast's action link
navigates the user there when clicked — Exa's "Talk to me" / "Urgent"
flavor brings the user to the Exa chat (`/exa`). Links are gated to
app routes + http(s) URLs.

## Mute and sticky toasts

The temporary mute (30 seconds / 1 hour / until restored) and the
per-class event rules are on **Notifications** — see
[Notifications Config](/wiki/help/notifications). A sticky toast stays
on screen until you dismiss it (the ✕), and while one is present the
sound cycles every 2 seconds; sticky toasts survive page reloads.
