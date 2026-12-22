---
name: news-filing
description: "The News Desk — file a short headline (area, subject, headline, blurb, sources) into the desk's archive when the user asks, read the desk back by area or subject, and check or record a source's access policy (white / gray / black). Use when you check the news or run a sweep (report in chat — do not file unless asked), when you file a headline, when you check what is tracked on a subject, when you fetch a site or a source refuses you — look the domain up in the source access policy list and record a refusal there — or when you read the board."
version: 1.5.0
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

## Before you fetch a site: check the source access policy

The desk keeps one shared list of sites and how they treat automated readers — the
**source access policy list**:

| status | meaning | what you do |
|---|---|---|
| `white` | vetted open access — answers the reader | fetch freely |
| `gray` | a partial or soft limit — metered, paywalled, rate-limited | try rarely, retry later, prefer another source |
| `black` | the site refuses automated access — a bot wall, robots/AI policy, terms | do not fetch it again; go elsewhere |

Call `source_policy_lookup(domain="<host>")` before you fetch a page from a site you
have not checked — a `black` entry means do not fetch; go to another source.
`source_policy_lookup(status="black")` lists every site that refuses;
`source_policy_lookup()` lists the whole list. No entry means the desk has no record
yet: fetch, and record it if the site refuses you.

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

## When a source refuses: record it in the source access policy list

A source that refuses the fetch is a fact the desk keeps — **record it; do not retry
in a loop and do not claim content you could not read.** The rule is detection, not a
bypass: if the site does not want automated readers, we do not force it.

1. **Classify it** from the status and the site's own policy page (its FAQ, its
   robots.txt, its terms):
   - **status** — `black` when the site refuses automated access (a bot wall, a
     robots/AI policy, the terms); `gray` when the limit is partial or soft (metered
     free access, a subscription, rate limiting); `white` when you vetted it as open
     access.
   - **reason** — `open` · `paywall` (metered or subscription) · `rate_limit` (429) ·
     `bot_wall` (401/403 to an automated reader) · `robots` (robots.txt or the site's
     policy forbids agents) · `other`.
   - **evidence** — what you saw: the HTTP status, the line on the FAQ / robots.txt it
     rests on, and what you could or could not read.
2. **File it** with `source_policy_file(domain=..., status=..., reason=...,
   evidence=..., evidence_url=..., byline="<you>")` — `evidence_url` is the policy
   page, robots.txt or the article you probed. The list holds one row per domain:
   filing the same domain again replaces its entry.
3. **Report it** to the user with the evidence, then stop. Say what you saw — the
   reader service got that response: "the reader got 403 on …", not "the site refuses
   us". The list is the desk's shared record: `source_policy_lookup(domain=...)` reads
   one site back; `source_policy_lookup(status="black")` lists every refused site.
