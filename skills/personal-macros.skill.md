---
name: personal-macros
description: "Your own macro sets — the prompt banks that live in your workspace (agents/<you>/macros/*.json). Use when the user asks you to save or edit a prompt set of your own, asks what macro sets you have, or says to switch to one of your sets (it goes on the chat's F keys)."
version: 1.0.2
tags: [macros, prompts, workspace, self-state]
---

# Your personal macro sets

You keep your own macro sets in your workspace — `agents/<you>/macros/<slug>.json`,
one file per set, up to **five sets** of **five prompts**. They belong to you: they
travel with your folder. The desk's action keys (the News Desk meta topic) are the
desk's, not yours — do not edit them.

The tool is **`personal-macros`** (list · read · write · select). Every write returns
the read-back from disk — always check it matches what you intended.

## What a set looks like

| field | what it is |
|---|---|
| `topic` | the set's key (e.g. `Tech Watch`) — defaults to `name` |
| `name` | the display name |
| `description` | one line — what this set is for |
| `f1_macro` … `f5_macro` | the prompts, F1 to F5; at least one, blanks allowed |

## When you use it

- **"List your macro sets"** / **"what prompt sets do you have"** → `list`. If you have
  none, say so plainly, **in the first person about yourself** — "I have no personal
  macro sets yet" (never "you have none": the sets are YOURS, the agent's, not the
  user's). Never invent sets you do not have.
- **"save this as a set" / "write a tech set" / "add a prompt to my tech set"** →
  `write` (create or edit). Prompts are short canned text, context-first: "the headlines
  above", "this" (the subject the user just named); `XXXX` is a paste target the user
  completes after the macro lands.
- **"switch to your tech set"** → `select` that set — it goes on the chat's F keys so
  the user's keyboard shows it. Confirm what is now selected.
- **The user asks what is selected** → `list` reports YOUR saved selection (`selection`:
  the personal set you chose, `null` if you have not chosen one). It does **not** report
  what the F keys currently show — the chat can be on a desk or DB meta topic (e.g. News
  Desk) with prompts already on the F keys. So say "no personal set is selected", never
  "the F keys have nothing" — they may well have macros.

## Rules

- **Your sets only.** No desk actions, no A-key prompts — the tool has none.
- **Five sets, five prompts** — that is the bank's size. At the limit, edit an existing
  set (same topic overwrites its file) rather than asking for a sixth.
- **Say what you did.** After a write or a select, report the set (its name, prompts)
  and the read-back; if the tool refused, repeat its reason.
- **A set is prompts, not a news filing.** It does not go to the News Desk – it stays in
  your workspace until you select it.
