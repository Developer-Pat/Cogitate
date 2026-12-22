---
name: news-filing
description: "The News Desk — file a short headline (area, subject, headline, blurb, sources) into the desk's archive when the user asks, and read the desk back by area or subject. Use when you check the news or run a sweep (report in chat — do not file unless asked), when you file a headline, when you check what is tracked on a subject, when a source refuses you — file a blockage incident under area Blockages — or when you read the board."
version: 1.4.0
tags: [news, desk, filing, headlines, subjects]
---

# Filing at the News Desk

A filing is a **short headline record** — not the full story. It carries your
byline, the area, the subject, a one-line headline, a short blurb, and the
sources you cite. Full-length stories come later, in the newsroom's CMS.

## When you file

- **Not filing is the default.** Reporting in chat is the whole job of a check or a
  sweep: when the user asks you to check the news, run a sweep, or look something
  up, report what you found and STOP — do not decide for yourself what is worth
  filing, and do not file. Wait until you are asked.
- **File when the user asks.** "file this", "file these headlines", "file X under
  Y" — file exactly what they name, under the area and subject they name. A macro
  that asks you to file (e.g. "File the headlines above.") is an ask too.
- **Nothing to file** — a question answered without news (the time, the weather,
  a fact from a search) is not a headline.

## What each field is

| field | what it is |
|---|---|
| `byline` | your workspace key (e.g. `bob`) |
| `area` | the broad bucket, e.g. `technology` |
| `subject` | the specific thing, e.g. `RAM prices` |
| `headline` | one line — what happened |
| `blurb` | a short summary — the gist in a sentence or two |
| `sources` | what this headline rests on: `[{"name": "...", "url": "...", "note": "..."}]` |
| `sourcing_grade` | optional: `sourced`, `single-source`, `infotainment`, `opinion` — recorded, never enforced |

## Before you file: reuse the names

Call `news_subjects` first (optionally with an `area`). Reuse a tracked subject
when the story really belongs to it — use the **exact area and subject spelling**
it lists. The desk matches names case-insensitively, so `ram prices` and
`RAM prices` are one subject — but the first spelling filed is the one everyone
sees. When it is a different subject, mint a new one (short and specific): don't
fit a story into an existing name just because that name exists.

## Your sources are your lens

Pick sources from your own list — the outlets you trust, kept in your workspace
(your beat sheet / `state.json` sources). Two reporters on the same subject cite
different sources on purpose: the desk never supplies, pools, or scores a source
list. Cite what the headline actually rests on.

## Filing

`news_file(byline="<you>", area=..., subject=..., headline=..., blurb=..., sources=[...])`

Then report the id the tool returned. If the tool refuses (422), the message
names the field — fix it and file once more, and never file the same headline
twice.

## Reading the desk back

- `news_board(area=?, subject=?, limit=?, before_id=?)` — the newest filings,
  newest first; page back with `before_id` (the last id on the page). Filter
  by area or subject to follow one thing over time.
- `news_read(id)` — one filing in full.
- `news_subjects(area=?)` — what the desk tracks: area, subject, filing count,
  last filed time.

Read the subject's existing filings before you file, so you do not repeat a
headline the desk already carries.

## When a source is blocked: file a blockage incident

A source that refuses the fetch is a fact the desk keeps — **file it; do not retry in
a loop and do not claim content you could not read.**

1. **Classify it** from the status and the site's own policy page (its FAQ, its
   robots.txt, its terms):
   - **type** — `bot wall` (401/403 to an automated reader) · `paywall` (metered
     free access or a subscription) · `rate limit` (429) · `robots` (robots.txt or
     the site's policy forbids agents)
   - **severity** — `black` when the site refuses automated access (`bot wall`,
     `robots`): the site does not want us — do not fetch it again, record it and go
     elsewhere. `gray` when the limit is partial or soft (`paywall`, `rate limit`):
     try rarely, retry later, prefer another source.
2. **File it** with `news_file`:
   - `byline` — your workspace key
   - `area` — `Blockages`
   - `subject` — the site's domain (e.g. `reuters.com`)
   - `headline` — `<domain> — <type> (<severity>)`, e.g. `reuters.com — bot wall (gray)`
   - `blurb` — `Type: <type> · Severity: <severity> · what you saw` — the HTTP status,
     the line on the FAQ / robots.txt it rests on, and what you could or could not read
   - `sources` — the pages you probed: the article (or homepage), the FAQ / robots.txt
3. **Report it** to the user with the evidence, then stop. The site's history lives on
   the desk: `news_board(subject="<domain>")` is that site's record;
   `news_subjects(area="Blockages")` lists every blocked site. Say what you saw — the
   reader service got that response: "the reader got 403 on …", not "the site refuses
   us".
