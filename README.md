# Postal Outreach Pipeline

Turn a niche + area into a folder of print-ready, personalised letters, with a
human approval gate before anything is printed.

**This repo currently implements Phase 0: the prospect finder.** It stands
alone, needs nothing else to exist, and permanently removes the job of
trawling the internet for candidates. Phases 1–2 (letter copy, mockups, PDFs)
are specified in [`docs/postal-pipeline-build-spec.md`](docs/postal-pipeline-build-spec.md) and not yet built.

```
discover  →  enrich  →  generate  →  preview  →  approve  →  print  →  post  →  track
└──────── built ────────┘  └────────────── not yet built ──────────────┘
```

---

## What Phase 0 does

One command → a ranked spreadsheet of candidate businesses with everything you
need to decide, worst web presence first.

```bash
./find.py --niche physiotherapist --area "Hitchin" --radius 8000 --top 25
```

It writes `shortlist.csv` and one `business.json` per row. Your job is then to
open the CSV, click the two links on each row, and cull 25 down to 10–15.
That sift is the point: you're clicking through a prepared list, not searching.

**What it deliberately does not do:** no letters, no mockups, no emails, no
publishing. It finds and it scores.

---

## Get the project

These scripts are **not standalone downloads**. `find.py` imports the
`pipeline/` package and reads `weights.json`, so it needs the whole folder.
Downloading one file on its own gives you `ModuleNotFoundError: No module
named 'pipeline'`.

```bash
git clone -b claude/tool-build-markdown-spec-vnr7ss \
    https://github.com/Bardy101/Website-Builder.git
cd Website-Builder
pip install -r requirements.txt
```

<details>
<summary>Windows / PowerShell</summary>

```powershell
cd $HOME\Downloads
git clone -b claude/tool-build-markdown-spec-vnr7ss https://github.com/Bardy101/Website-Builder.git
cd Website-Builder
py -m pip install -r requirements.txt
```

Then **double-click `gui.bat`** in the project folder. That's the whole
workflow — no command line after setup.

Use `py` (the Python launcher) rather than the full
`C:\Program Files\Python314\python.exe` path — shorter, and it picks the
right interpreter. No git installed? Download the ZIP from the branch page
(**Code → Download ZIP**), extract it, and `cd` into the extracted folder.

Paths in the examples below use forward slashes; PowerShell accepts either.
</details>

---

## The easy way: the window

**Double-click `gui.bat`** (Windows) or **`gui.command`** (macOS). Or type
`python gui.py`. Three tabs, and the output of whatever is running along the
bottom:

| Tab | What's on it |
|---|---|
| **Find prospects** | Niche, town, radius and row count; the searches you have already paid for, click one to reuse it free; tick boxes for screenshots, site checks, owner lookup and the two selection rules; a line telling you whether this run will bill Google before you press anything |
| **Shortlist** | The list on the left, the business on the right — its website screenshots, who to write to, why it scored what it did. Where you cull. See below |
| **Batches** | Every batch with its found / kept / excluded counts and status. Double-click one to review it; see what the rules excluded; build a contact sheet; import decisions. Ctrl-click several to combine them |
| **Setup** | The three API keys with what each is for and where to get it, a Check setup button and a Test keys button |

It is a skin over the same scripts — each button builds a command line, shows
it in the output pane, and runs it. Failures show in red there, completions in
green. **Stop** ends the whole run, including the browser that takes
screenshots — earlier versions left Chromium running in the background. Nothing is hidden: if a run misbehaves you
can copy the command it printed and run it yourself.

Needs tkinter, which python.org installers include by default. If the window
won't open it says why, and the menu below still works.

---

## The Shortlist tab: review a batch without a spreadsheet

Pick a batch. The list is on the left; whichever business is selected is
laid out on the right:

- **Its website, as a visitor sees it** — the desktop and phone screenshots
  side by side, from the cache. Click either for full size. A business with
  no site, or only a Facebook page, says so instead.
- **Open website** and **Google Maps**, one click each.
- **Who to write to** — the Companies House name, the person the website
  names, and which one the letter should go to. When they disagree it says
  so in an amber note, because that's the row worth ten seconds of your eyes.
- **Why it scored what it did**, itemised: "Not built for phones +25",
  "Very few reviews −20". The same breakdown that explains a negative score.
- **Contact details, reviews** (with a few quoted), **opening hours**, and
  **the website evidence** in plain English — works on phones, HTTPS,
  copyright year, platform.
- Anything that went wrong during the find — a Companies House lookup that
  timed out, say — as a note, so a blank means *unknown*, not *none*.

**Culling is keyboard-first.** **k** keeps, **c** culls with the reason in
the dropdown, **u** undecides — and each moves straight on to the next row
with the pane following, so a batch is k, k, c, k… down the list. Multi-select
works for doing several at once; the pane's own Keep and Cull buttons act on
just the business shown. The **Status** column reads "✓ kept" or "✗ chain" at
a glance.

**Letter to** and **Notes** sit in the pane and save as you type (with the
rest, when you press **Save decisions** or **Ctrl+S**). Everything else is
measured, and editing a measurement by hand would make the score a lie, so
it's read-only.

**Show** narrows the list: everything, undecided, keeps, culls — or
**Excluded by the rules**, the businesses the dormant/fine/chain rules dropped
before they reached the list, each with its reason. That view is read-only;
to bring them back, run Find again with the matching box ticked.

**Open as CSV** is still there if you want the list in a spreadsheet, but
nothing needs it any more.

**Where it is stored, and why that matters.** Decisions go to the same two
files the rest of the pipeline already uses — `approved.csv` for the keeps, a
rejection in `rejections.jsonl` for each cull. Nothing invents a private
store, so a cull done in the contact sheet or by `cull.py` shows up here, and
a cull done here feeds `tune.py` exactly as before.

Your edits live in the same row as the decision: a corrected `address_to` or
a note is in the `approved.csv` row for a keep, and in the rejection record
for a cull. There is no second copy, so **editing `approved.csv` in your
spreadsheet works** — *Open in spreadsheet*, change an addressee or a note,
save, and it's what the sheet shows next time. Excel's "CSV UTF-8" and plain
"CSV" formats both read back correctly.

Only those two columns are read back from your spreadsheet. The measured
columns (score, verdict, review count, phone…) always come from
`shortlist.csv`, because a spreadsheet re-save turns `01462` into `1462` and
`2026-08-20` into `20/08/2026`, and those shouldn't leak into the list.

If you save in the spreadsheet while the window has the same batch open,
the window notices within a couple of seconds. With no unsaved changes it
simply reloads. With unsaved changes it keeps yours, flags the conflict next
to the search box, and **Save decisions** asks which to keep — yours, or
what's on disk. If the spreadsheet still has the file open when you save in
the window, Windows won't allow the write: you're told to close it there,
and nothing is lost.

The window never throws away unsaved decisions without asking. Opening
another batch, **Reload from disk** and importing decisions all check first;
a **Find** that finishes while you have unsaved changes leaves your sheet
alone and tells you the new batch is ready.

Click any column header to sort by it, and again to reverse — numbers sort
as numbers, blanks go last, and the ✓/✗ column puts undecided rows first.

(Earlier versions also kept notes in a `review.json` side-car. It's read if
present and removed on the next save; everything in it is in the rows.)

Two behaviours worth knowing:

- **Rows you never touch count as keeps.** The sheet is a working list, and a
  row you have not got to yet is not one you have rejected.
- **A cull with no reason code will not save.** Blanks and free text are what
  make a rejection useless to `tune.py` later, so it tells you which rows and
  stops — writing nothing until they are coded.

Un-culling works: clear a decision, save, and the rejection is removed rather
than lingering in an append-only log. Rows already rejected keep their
original `rejected_at`, so re-saving doesn't restate history it didn't change.

---

## The other way: the menu

**Double-click `run.bat`** (Windows) or **`run.command`** (macOS). Or type
`python run.py`. You get a menu and never touch a flag:

```
============================================================
  Postal Outreach Pipeline — prospect finder
============================================================

  0  Open the window version (everything below, with buttons)
  1  Find prospects (one or several niches/towns)
  2  Build a contact sheet (cull by eye, from screenshots)
  3  Review a shortlist (cull to your 10-15)
  4  Combine batches into one sheet (by niche or town)
  5  Open a shortlist in your spreadsheet app
  6  Tune the scoring from your decisions
  7  Setup & configuration (keys, checks, tests)
  8  Webflow briefs for the businesses you kept
  q  Quit
```

The main menu is the daily workflow, in the order the work flows. Setup lives
behind option **7**:

```
  Setup & configuration

  1  Check setup (keys, dependencies)
  2  Set up API keys (writes your .env file)
  3  Test API keys (one small call each)
  b  Back to the main menu
```

Everything the command-line flags do is asked as a question instead:
**Find prospects** offers to add more niche/town pairs to the same run
(merged and de-duplicated into one sheet — no config file to write), and asks
whether to ignore the 30-day cache and re-fetch fresh data. Start with
**7 → 1 Check setup** — it tells you which keys are set and what's missing.

### Repeating a search without paying again

A repeat costs nothing only on an **exact** match of niche, area *and* radius
— `Hitchin` and `Hitchin, Hertfordshire` are two different cache entries. So
rather than expecting you to remember which wording you used, Find prospects
lists what's actually cached and lets you pick by number:

```
Searches you have already paid for (free to repeat):

   1  physiotherapist in Hitchin   radius 8000   cached today
   2  dentist in Letchworth        radius 8000   cached 1 day ago
   3  accountant in Stevenage      radius 8000   cached 3 days ago
   n  Type a new search instead
```

Picking one reuses its exact wording and defaults the radius to the cached
value, so the run is free by construction. The list is read from the cache
itself — the same store that decides whether you're billed — and entries past
the 30-day expiry are left out, because repeating those *would* cost.

Searches cached by earlier versions are listed too, and reused rather than
re-billed: they were paid for, and a change to how cache keys are built must
not quietly charge for them again. The first run that touches one rewrites it
under the current key.

Everything below is the same functionality driven from the command line, if
you'd rather script it.

---

## Try it right now, with no API keys

A fixture of invented businesses runs the whole stage offline:

```bash
./find.py --niche physiotherapist --area Hitchin --fixture examples/sample_fixture.json
```

> **The demo data covers physiotherapists in Hitchin only.** It's six invented
> businesses, not a copy of the internet — asking it for a plumber correctly
> finds nothing, and it will say so. To search any niche or town you need a
> Places API key and no `--fixture` flag.

```
    55  Bancroft Physio Rooms                  none         Hitchin
    45  Walsworth Road Sports Injury Clinic    social_only  Hitchin
    20  New Leaf Physio                        none         Hitchin
    15  Hitchin Osteopathy & Physiotherapy     unknown      Hitchin
```

No website beats a Facebook page beats a real site; the two-review newcomer is
penalised; the chain and the closed practice were excluded before they cost an
API call.

---

## Setup for real runs

**Do you need a `.env` file?** Only to search real businesses — the demo data
works without one. It's a plain text file holding your API keys, kept out of
the code so they never reach GitHub (it's gitignored).

The easiest way to create it is **Setup & configuration → Set up API keys**
on the menu, which prompts for
each key and writes the file for you. Windows Explorer refuses to create files
whose name starts with a dot, so this saves a genuine fight. By hand:
`cp .env.example .env` and fill it in.

| Key | Needed for | Cost |
|---|---|---|
| `GOOGLE_PLACES_API_KEY` | discover — search and details | Free allowance, then paid; cached 30 days |
| `PAGESPEED_API_KEY` | mobile scores | Free, rate-limited |
| `COMPANIES_HOUSE_API_KEY` | owner names | Free |

**Where to get them:**

- **Google Places** — [console.cloud.google.com](https://console.cloud.google.com/):
  create a project, enable **Places API (New)**, then Credentials → Create API
  key. Billing has to be enabled, but there's a free monthly allowance that
  comfortably covers this usage. Check
  [current pricing](https://mapsplatform.google.com/pricing/) before you start,
  and set a budget cap while you're in there.

### Key restrictions — one option here will break it

When Google offers to restrict the new key:

| Setting | Choose | Why |
|---|---|---|
| **Application restrictions** | **None** | "Websites" checks the browser referrer header. Python sends none, so every call is blocked. "IP addresses" works only with a static IP — home broadband rotates, so it breaks silently later. |
| **API restrictions** | **Restrict key**, tick **Places API (New)** (and PageSpeed Insights if sharing the key) | Free protection: a leaked key can't be spent on anything else. Tick the *New* Places API — the legacy "Places API" is a different one and won't work. |

Your key lives only in the gitignored `.env` on your machine, so "None" for
application restrictions is a reasonable trade here. Set a **budget cap** in
the console as the real backstop.

**Setup & configuration → Test API keys checks this for you** — one small call per key, and it names
the specific misconfiguration rather than returning a raw permission error:

```
FAIL  Google Places: the key is restricted to websites (HTTP referrers)
        Application restrictions must be 'None' (or an IP address).
        A 'Websites' restriction checks the browser referrer header,
        which a Python script does not send, so every call is blocked.
```

Restriction changes can take a few minutes to take effect, so if a test fails
right after an edit, wait and run it again.
- **PageSpeed Insights** — **no separate key needed.** Enabling an API in
  Google Cloud doesn't issue a key; keys live under **Credentials** and are
  shared across the APIs you tick on them. So: enable the PageSpeed Insights
  API, then go to Credentials → click your existing Places key → under **API
  restrictions** tick **PageSpeed Insights API** as well → Save. Paste the same
  key into both prompts (the key setup on the menu offers to do this for you). Free.

  The API does answer without any key, but on a low anonymous quota that a
  batch of 25 sites can exhaust — scores then come back empty and those sites
  are scored `unknown`.
- **Companies House** — nothing to do with Google; it's a UK government
  service with its own registration.
  [developer.company-information.service.gov.uk](https://developer.company-information.service.gov.uk/)
  → sign up → **Manage applications** → create an application → open it →
  **Create new key**. Free.

  Two choices to get right: pick the **live** environment, not test/sandbox
  (the sandbox holds invented companies, so owner lookups would return
  nonsense), and pick client type **REST**, not Streaming or OAuth2 — those
  are different products that won't authenticate here.

Each API costs nothing until you use it, and results are cached for 30 days,
so re-running a niche doesn't re-spend.

Only Places is required. Without the others you still get a ranked list —
`site_verdict` falls back to what the URL alone can tell you, and `owner_name`
stays blank (the letter then goes "FAO the Owner / Practice Manager").

**Caching:** every Places, PageSpeed and Companies House result is cached to
disk for 30 days, keyed by place ID. Re-running a niche is near-instant and
near-free, and you can widen the radius without re-paying for what you have.
A failed call is never cached, so one bad API day doesn't poison a month.

### What a run actually costs

Google retired the pooled $200 monthly credit in March 2025. Each SKU now has
its own free monthly allowance and they don't pool:

| Tier | Free calls/month per SKU |
|---|---|
| Essentials | 10,000 |
| Pro | 5,000 |
| **Enterprise** | **1,000** |

**Which tier you land in depends on the fields you ask for.** This tool's
Place Details call requests reviews, rating and photos — Enterprise fields —
so **Place Details bills at Enterprise, the 1,000/month tier**. That's the
number that matters here. Text Search asks for far less and bills at Pro.

The expensive fields aren't optional padding: the spec needs verbatim review
quotes for the letter copy, and `recent_review_date` is the single best
"still trading properly" signal in the shortlist.

Two things keep the cost down:

- **Chains and closed businesses are screened from the search response**, so
  they never cost a Place Details call. The search asks for `businessStatus`
  precisely so this is possible.
- **Everything is cached for 30 days.** Re-running the same niche costs
  nothing at all.

Every run prints what it spent:

```
Google API usage this run:
     1  Text Search    (Pro tier, 5,000 free/month)
    39  Place Details  (Enterprise tier, 1,000 free/month)
    12  served from the 30-day cache, costing nothing
  At this rate, roughly 25 more runs this month within the free
  Enterprise allowance.
```

### What a re-run costs

The cache is keyed per item, not per run, so you only ever pay for what's
genuinely new:

| You do | Google calls |
|---|---|
| Run Hitchin, radius 8000 | Search + one Details per candidate |
| **Re-run identical** | **Zero** — everything served from cache |
| Change `--top` (same or smaller reach) | Zero — a cached search serves any smaller request, and one that ran dry serves any larger one |
| Widen to radius 10000 | One search. Details only for businesses not seen before |
| Re-run at 10000 again | Zero |
| `--refresh` | Everything again, deliberately |

**Business data does not silently refresh.** A cached business keeps the
phone, rating and reviews captured at first fetch for 30 days. That's the
point — but it means a re-run won't pick up a business that has since changed
its website or gone quiet. Use `--refresh` when you want current data and are
willing to pay for it, or just wait for the 30-day expiry.

**New features apply to cached businesses for free.** Each lookup is cached
under its own key, so when a lookup is added that never ran before — the
website contact lookup, say — a re-run fills it in for every business already
cached without a single Google call. That's why scenario 2 above is zero: the
Places data came from cache, and reading the business's own website costs
nothing.

At the spec's cadence — 10–15 letters a fortnight — the free allowance is
comfortable. Widening `--top`, or running many niche/town pairs through
`--batch-config`, is what eats it. Check the Cloud console's billing report
for the authoritative figure; the tiers above were current when this was
written and Google has changed them before.

---

## The commands

### `find.py` — search, score, rank

```bash
# one niche, one town
./find.py --niche physiotherapist --area "Hitchin" --radius 8000 --top 25

# the whole patch at once, merged and de-duplicated
./find.py --batch-config examples/herts.yaml
```

Useful flags: `--no-site-checks` (skip PageSpeed, much faster),
`--no-owner-lookup`, `--no-site-contacts`, `--weights other.json`,
`--fixture` (offline), `--refresh` (ignore the cache and re-fetch),
`--workers N` (concurrent lookups, default 8).

The slow lookups — PageSpeed, page fetches, Companies House, contact pages —
run concurrently across businesses (they're independent), so a first run over
25 candidates takes a couple of minutes rather than fifteen. A page Lighthouse
completes on but cannot score is cached like a score; a transport or quota
error is retried next run instead of being remembered for 30 days.

**On `--radius`:** it's applied as a *location bias*, not a hard boundary.
Google weights results towards the circle rather than excluding everything
outside it, so widening from 8000 to 10000 pulls in more outlying businesses
but won't return a strictly bounded set. The town named in `--area` still does
most of the scoping work.

The batch-config version is the one that really kills the manual trawl: leave
it running across Stevenage, Letchworth, Hitchin, Baldock and Royston, come
back to one merged ranked sheet. A business found by two niches keeps its
higher score and appears once.

### `cull.py` — record your judgement

```bash
# walk the list one row at a time
./cull.py --batch batches/2026-09-01_physios_hitchin

# or mark up a 'reason' column in the CSV and import it
./cull.py --batch batches/2026-09-01_physios_hitchin --from-csv shortlist.csv
```

Writes `approved.csv` and appends every rejection to `rejections.jsonl` with
the full business record attached. **Always with a reason code** — free text
kills the analysis:

| Code | Meaning |
|---|---|
| `chain` | Franchise or multi-site; head office decides |
| `winding_down` | Looks dormant, sparse recent reviews, closure signals |
| `site_fine` | Existing site is genuinely good enough |
| `too_small` | One-person operation unlikely to spend |
| `wrong_niche` | Miscategorised by Places |
| `duplicate` | Same business, second listing |
| `no_owner_signal` | No named contact and no route to one |
| `gut` | You just don't fancy it — kept deliberately, and tracked |

`gut` is the interesting one. If it stays above ~20% of rejections after three
batches there's a real signal you haven't articulated yet — `cull.py` tells you
when it crosses that line.

**Reviewing a culled batch continues from its survivors.** Pick an
already-culled batch and you review the rows in `approved.csv` — rejecting
more culls further, and previously rejected rows stay rejected. The menu also
offers **Start over from the original shortlist** (`--full` on the command
line) if you want a fresh pass over everything. Rejections accumulate in
`rejections.jsonl` across passes either way, so `tune.py` sees them all.

### `tune.py` — turn rejections into weight proposals

```bash
./tune.py --batch batches/2026-09-01_physios_hitchin
./tune.py --batch batches/*/        # pool several batches
```

```bash
./tune.py --batch batches/*/ --apply      # write the proposals, after a backup
```

No machine learning: a frequency table. For each reason code it compares what
was found on the businesses you rejected — which site problems fired, the
points they add up to, platform, how long since the last review — against the
ones you kept, and proposes changes to `weights.json` where a cluster is
clear. In the window: **What have my culls taught it?** and **Apply tune's
suggestions…** on the Batches tab.

**Teaching it to stop bringing you good sites.** Cull a good-looking site as
`site_fine`. Once there are three or more, it looks at what they had in
common:

- If one signal fires on most of them and few of your keeps — say every site
  you called fine lacked HTTPS but none you kept did — it proposes weakening
  that signal.
- Only if no single signal is to blame, it proposes raising the
  `min_site_points` bar. Never both: each fixes the same leak on its own.
- If they share a platform, it proposes treating it as a maintained one.

Every proposal is **simulated on your own culls first**, and the reason says
the result in counts: "At 5, 4 of those 4 would fall below the 25-point bar
and stay off the list, and 0 of your keeps would." A change that sounds right
but wouldn't move them is not proposed, and none may cost more than a fifth
of the sites you kept.

**Each business counts once.** A combined sheet holds copies of its source
batches' businesses, so a business can be judged in several folders — kept
in the Hitchin batch, say, then culled on a second look in the combined one.
Tune counts your most recent decision only (by when each batch's decisions
were last saved), and says how many overlapped.

It also proposes a shorter dormancy window if your `winding_down` culls
cluster at a review age, and a higher few-reviews bar from `too_small` culls.
It stays quiet until a reason code has three cases.

`--apply` copies `weights.json` to `weights.json.bak-<date>` first, then
writes the change and bumps `_version`. New finds use it at once; combine a
batch to re-score it under the new weights.

(An earlier version compared PageSpeed mobile scores and proposed a
`mobile_score_dated_max` setting that nothing read — scoring had stopped using
mobile score, and the tuner hadn't followed.)

---

## Scoring

Weights live in [`weights.json`](weights.json) so tuning edits data, not code.
Keep it versioned and note the batch number that produced each change; if a
later batch performs worse you can see what moved.

| Signal | Score | Why |
|---|---|---|
| No website at all | +40 | Best lead: nothing to fix, only to build |
| Social-only presence (a Facebook page as the website) | +30 | Effectively no site |
| No viewport meta tag | +25 | The best single tell for a pre-2013 build |
| No media queries in CSS | +15 | Not responsive |
| Copyright year 3+ years stale | +15 | Nobody has touched it |
| Table-based layout | +15 | A 2000s build |
| No HTTPS | +15 | Trust problem, easy to show |
| Flash present | +10 | Rare, decisive when found |
| ≥20 reviews and ≥4.0 rating | +15 | Established, cares about reputation |
| < 5 reviews | −20 | Too new or too small |
| Reviewed within 90 days | +5 | Still trading properly |
| Squarespace / Framer / Webflow / Shopify | −15 | Someone pays for and maintains this |
| Not OPERATIONAL | exclude | |
| Chain / franchise name match | exclude | Head office decides, not the manager |
| No review in 365 days | exclude | Dead listing, moved practice or a registered-office address |
| Site verdict `fine` | exclude | Nothing wrong with it, so nothing to sell |
| Measured site with under 25 points of problems | exclude (as `fine`) | Too little wrong to sell a redesign on — see below |

### The two selection rules

Both were added after live runs. The top of the list kept filling with
hopeful-looking prospects — no website, good rating — that turned out to be
listings nobody had touched in years, because **+40 for "no website" is the
biggest number in the table and nothing asked whether the business was still
there.** Meanwhile sites with nothing wrong with them still took up rows.

**Dormant** needs positive evidence in both directions, so it never guesses:

- No `review_count` at all means the details were never fetched — a search
  stub. No evidence, no verdict.
- A count of zero is real evidence: nobody has ever reviewed this listing.
- A positive count with no dated reviews returned is *incomplete* evidence —
  Places returns at most five reviews and picks them by relevance, not
  recency — so it fails open and the business stays.

**What it saves, exactly.** Dormancy needs the review count and dates, and
Text Search doesn't return them — only Place Details does. So a dormant
listing still costs **one Place Details call** (Enterprise tier, 1,000 free a
month). What it saves is everything after that: the site fetch, PageSpeed,
the screenshot, the Companies House lookup and the About-page read. Chains
and closed businesses are the ones screened before the details call, from
fields the search does return.

**`fine`** excludes a site that was measured and came back clean — and,
since live runs kept surfacing good-looking sites, one with **too little wrong
to sell a redesign on**. A measured site needs `min_site_points` (25) of
problems: one strong sign (not built for phones, 25) or two weaker ones (15
each). A lone stale footer year — the commonest way a current, good-looking
site used to reach the list, because footers go un-updated for years — is 15,
so it isn't enough. The excluded list says what was found: "only 15 points
wrong (old copyright year); needs 25".

**Sites that block the check are measured anyway.** A site that answers the
direct fetch with a 403 or a bot challenge used to come out `unknown` and sit
on the list unjudged. The screenshot step already loads every site in a real
browser, which those walls let through, so the same checks now run on the
page the browser saw — including asking the browser whether any stylesheet
has media queries, since it has loaded ones a plain fetch can't reach. The
business pane notes "checked in a browser". A site the browser couldn't load
either stays `unknown`: nothing is inferred without a page.

To loosen either for one run, without editing `weights.json`:

```bash
./find.py --niche physiotherapist --area Hitchin --keep-dormant --keep-fine
./find.py --niche physiotherapist --area Hitchin --dormant-days 730
./find.py --niche physiotherapist --area Hitchin --min-site-points 40   # stricter
```

In the window they are under **Selection rules**: the two tick boxes, the
dormancy window, and "A site needs [25] points of problems".

**Every exclusion is written to `excluded.csv`** in the batch folder, with the
reason, the detail behind it (`last review 2024-03-01`), the review count and
the site verdict. Tightening the rules is exactly when you start asking "where
did that one go?", and the per-business JSON never held the answer for a row
that was dropped.

**Mobile PageSpeed score does not score at all.** It measures page weight, not
visual quality, and the two anti-correlate — good design costs bytes. The first
live run ranked a genuinely good site top because it was heavy, and buried
dated sparse ones because they were light. It survives as a reference column
and as a tiebreaker between equal lead scores, sorted ascending.

Exclusions are checked *before* any site check, so a chain never costs a
PageSpeed call. Every staleness signal fails open: a fetch that times out
scores nothing, because absent evidence is not evidence.

**`site_verdict`** is the column you actually scan:

| Verdict | Means |
|---|---|
| `none` | No website — the best lead |
| `social_only` | A Facebook or Instagram page as the website |
| `dated` | 2+ staleness signals |
| `poor` | Exactly 1 staleness signal |
| `fine` | No staleness signals — a weak lead |
| `unknown` | The site couldn't be fetched, so nothing was established |

Unknown is never silently rated `fine`. If a field can't be established it stays
`null` — never guessed. A wrong owner name on a letter is worse than no name.

---

## The contact sheet — culling by eye

Ranking and culling are different jobs: a score can order candidates, but it
cannot tell you whether a website *looks* bad. That's the thing being sold
against, and neither Places nor PageSpeed can see it.

So every candidate's site is screenshotted (desktop 1440×900 and mobile
390×844, above the fold) and rendered into one page:

```bash
./contactsheet.py --batch batches/2026-09-01_physios_hitchin
```

Or **menu option 2**. It writes `contactsheet.html` into the batch folder —
a single file with the thumbnails base64-inlined, so it opens with no network
and can be emailed to anyone.

Each tile shows the screenshot, name, town, `lead_score`, `site_verdict` and
`staleness_points`, with the live site linked. Click a thumbnail for the
desktop shot. Keep or cull each one, pick a reason code for the culls, then
**Export decisions** to download `decisions.json` and apply it:

```bash
./cull.py --batch <dir> --import decisions.json
```

Or menu option **3**, then "Apply decisions.json". Decisions persist in the
browser's localStorage, so closing the sheet mid-cull loses nothing. Target:
25 candidates culled in under five minutes.

**Screenshots are cached by Place ID for 30 days**, so re-running a batch
captures only genuinely new candidates. `--refresh-screenshots` forces
recapture. A site that fails to load writes no file and gets an empty
`screenshot_path`; the reason lands in `screenshot-failures.log`, and the
failure never earns points.

Screenshots need a browser downloaded once, separately from the package:

```bash
python -m playwright install chromium
```

<details>
<summary>Windows, and why the module form</summary>

```powershell
py -m playwright install chromium
```

Use `py -m playwright`, not the bare `playwright` command. pip installs
console scripts into a `Scripts` directory that often isn't on `PATH` — pip
even warns about it during install — so `playwright` alone frequently isn't
found. The module form works regardless.

If `pip install` printed dependency conflicts naming packages you don't
recognise (chromadb, huggingface-hub, langchain-core, openai), those are
unrelated packages already on your machine reporting *their* missing
dependencies. pip lists every conflict it notices, not just ones your install
caused. **Setup & configuration → Check setup** tells you what this project
actually needs.
</details>

**Setup & configuration → Check setup** verifies all of this — each package,
and whether a browser can actually launch — and prints a fix command naming
the exact interpreter that needs it:

```
bs4              installed          (staleness detection)
playwright       installed          (screenshots)
PIL              installed          (contact sheet thumbnails)
chromium         MISSING            (screenshots need a browser)
                 fix: "C:\Program Files\Python314\python.exe" -m playwright install chromium
```

Without a browser the pipeline still runs and scores normally — screenshots
are simply absent, reported once in `screenshot-failures.log` rather than as
one failure per site, and their absence never affects a lead score.

---

## Combining batches

Run small, focused batches — one niche, one town — and slice them however you
like afterwards. Combining costs **zero API calls**: it re-reads the batch
folders already on disk, de-duplicates by Place ID (a business found by two
searches appears once), and **re-scores everything with the current
`weights.json`** — so old batches pick up scoring improvements for free.

```bash
# all physios, across every town you've searched
./combine.py --all --niche physio

# every niche you've searched, Hitchin only
./combine.py --all --town Hitchin

# or name the folders explicitly
./combine.py batches/2026-08-25_physiotherapist_hitchin batches/2026-08-26_physiotherapist_stevenage

# ignore the culls and merge the original shortlists
./combine.py --all --niche physio --full
```

Or **menu option 4** — pick the batches by number, answer the filter
questions, done.

- The niche filter matches by containment both ways, so `physio` matches a
  batch searched as `physiotherapist`.
- The town filter matches the CSV's `town` column exactly (case-insensitive).
- The output is an ordinary batch folder: cull it, tune from it, open its CSV.
  Its records are copies, so it stands alone.
- A combined sheet is never folded into a later `--all` — that would silently
  double the pool.
- **Culls are respected.** A batch you have culled contributes its
  `approved.csv` rows only, and a business you rejected in *any* batch stays
  out of the merge — a rejection is a judgement about the business, and
  overlapping search radii would otherwise hand it back through the
  neighbouring town. Batches never culled contribute their whole shortlist.
  Every source prints which list it used, so the choice is never silent.
- `--full` ignores the culls and merges the original shortlists — use it when
  you want to re-cull a wider pool under changed weights. The menu asks
  instead of taking a flag, and only when a selected batch has been culled.

One thing combining can't do: conjure businesses the original searches never
kept. Each source batch holds its own top rows only, so if you plan to slice
by town later, search each town properly rather than relying on spillover
from a neighbour's radius.

---

## Mocking up a prospect in Webflow

When you've found one worth a letter, select it in the **Shortlist** tab and
press **Webflow brief**. Three things happen:

1. A prompt built from everything the prospect phase collected goes onto your
   clipboard.
2. A build sheet (`brief.html`) opens in your browser.
3. In Webflow, start a new site with the **AI Site Builder** and paste.

The prompt carries only what was verified: name, trade and town, address,
phone, opening hours, Google rating, up to three real review quotes (verbatim,
five-star first, none that contain a complaint), whoever their website names,
and — if they have a site of their own — their headline, the services they
list and a paragraph or two in their own words. It tells Webflow to leave a
`[placeholder]` for anything missing rather than invent it, to keep to one
page with no CMS Collections (so the export matches the live site), and to
put the concept banner across the top: *"Design concept for …, prepared by
…. Not a live website."* Set your business name for that banner in **Setup →
You** (it's `YOUR_BUSINESS_NAME` in `.env`).

The build sheet has a **Copy** button on every piece — the prompt, the
banner, each fact, each quote, their wording — plus the accent colour (sampled
from a screenshot of their current site, or a safe palette for the layout if
they have no site of their own), a list of what to fill in by hand, and the
screenshot of what they have now.

The layout follows the niche: **clinic** (physios, dentists, osteos…),
**professional** (accountants, solicitors…), **trades** (plumbers,
electricians…) or **generic** — the four masters the spec calls for, each with
its own sections and call to action.

**Two ways to use it.** The AI Site Builder route needs nothing prepared, but
every run makes a new Webflow site, and Core allows ten staging sites — delete
each once its mockup is exported. Once you have a master for a layout you
like, duplicate it and paste the sheet's blocks into it instead: faster, no
AI, and every mockup carries the design you chose.

For every business you've kept at once, use **Batches → Webflow briefs for
every kept one**, menu option 8, or the command line:

```bash
./mockup.py --batch batches/2026-09-01_physios_hitchin --place ChIJ... --open
./mockup.py --batch batches/2026-09-01_physios_hitchin --approved
```

Each brief lands in the business's own folder, under `mockup/`: `prompt.txt`,
`brief.html`, and `mockup.json` — the same content as data, which is the
field list tier 2's templates will be filled from.

---

## Building a master in Webflow

Previews are filled from one Webflow design per layout — clinic,
professional, trades, generic — called a master
(`docs/briefs/brief-automated-previews.md`). Claude can build most of a
master for you:

1. In Webflow, create an **empty site** called, say, "Clinic master". (No
   tool can create the site itself.)
2. In Claude, turn on the **Webflow connector** (Connectors → Webflow) and
   allow it that site.
3. In this app: **Setup → Masters**, pick the layout, **Copy build prompt
   for Claude**, and paste it into Claude. It builds the one-page site with
   every section, the colour variables `accent` and `accent-text`, and the
   `data-field` attributes the fill step looks for — and no CMS.
4. Refine the look by hand in the Designer. Keep the attributes.
5. Export the code (needs a paid Workspace plan), unzip it into
   `masters/clinic/`, and **Check an export…** (or
   `./check_master.py masters/clinic`). It lists every field found or
   missing, and fails on an exported CMS list or a missing accent colour.

From the command line: `./master_prompt.py clinic --site "Clinic master"`.
`tests/fixtures/master/clinic/index.html` is a reference master built exactly
as the prompt asks — open it in a browser to see what you're aiming for.

---

## Batches from earlier versions

**Every menu option works on batches you've already created. No re-scanning,
no new API calls.** The stored records are the source of truth, and each
action reads them rather than the API:

| Action | On an older batch |
|---|---|
| Review a shortlist | Works. A shortlist written before the contact columns existed shows `contact_check` as `n/a`, and addresses to the owner it already knows |
| Combine batches | Works, and **upgrades**: re-scored under the current weights, with an addressee derived from the stored owner |
| Open a shortlist | Works |
| Tune the scoring | Works — reads `approved.csv` and `rejections.jsonl` |

Combining is the cheap upgrade path. It re-scores every record with the
current `weights.json`, so a batch scored under the old cliff rules gets the
graded band applied for free — a business stored at 15 comes out at 27 — and
it fills in `address_to` from the owner already on file. Combine a single
batch with no filters if all you want is the re-rank.

**The one thing it can't back-fill is data that was never fetched.** A batch
predating the website contact lookup has no `site_contact`, so those columns
stay blank however often you combine.

To fill them, run **Find prospects** again with the same niche and town. The
Places data comes from the 30-day cache — **zero Google calls** — and only the
businesses' own websites are read, which nobody bills for. The run says so:

```
Google API usage this run:
     0  Text Search    (Pro tier, 5,000 free/month)
     0  Place Details  (Enterprise tier, 1,000 free/month)
    12  served from the 30-day cache, costing nothing
  Nothing was billed — every Places lookup came from the cache.
    10  pages read from the businesses' own websites (not billed by anyone)
```

It writes a new batch folder rather than editing the old one; combine the two
afterwards if you want them together.

**Three ways to accidentally pay on that re-run:**

| | Cost |
|---|---|
| Answering **yes** to "ignore the cache and re-fetch fresh data?" | Everything, again — the prompt defaults to no |
| Typing the town differently (`Hitchin` vs `Hitchin, Hertfordshire`) | One fresh search; the businesses stay cached |
| Changing the radius | One fresh search, plus details for any genuinely new business |

The last two cost one Text Search from the 5,000/month tier, so they're minor
— but match your original wording and radius if you want a strictly free
re-run. And the cache is 30 days: past that, everything is re-fetched.

---

## What's safe to delete

Two folders, doing different jobs — and only one of them is disposable:

| Folder | What it holds | Delete it? |
|---|---|---|
| `.cache/` | Saved API responses | **No.** It's the only reason re-runs are free |
| `batches/` | Shortlists, and your cull decisions | The shortlists regenerate; **the decisions don't** |

**`.cache/` is the one to protect.** It's a hidden folder full of JSON, so it
looks like junk — but delete it and your next run pays full price for
businesses you've already bought. Verified: batch deleted with the cache
intact regenerates for **0 API calls**; cache deleted costs the lot again.
**Setup & configuration → Check setup** shows how many responses it holds.

**In `batches/`, the shortlist is cheap and your judgement is not.**
`shortlist.csv` and the `business.json` files regenerate for free. But
`approved.csv` and `rejections.jsonl` are the hour you spent culling — the
reason codes `tune.py` learns from, and the record of who you've already
approached. Nothing can rebuild those.

So: **delete a batch you never culled** if it's clutter. **Keep any batch you
culled**, and keep `.cache/` regardless. Neither is large — the cache is a few
hundred KB per batch, and it self-expires after 30 days.

---

## Who gets the letter?

Two sources disagree more often than you'd expect:

- **Companies House** tells you who *legally owns* the business.
- **The website** tells you who *actually runs it day to day*.

A registered director may be a spouse, a dormant co-founder, or an
accountant's nominee. The practice manager named on the site with their own
email address may be the person who'd actually action a website conversation.
Address the wrong one and the letter reads as careless.

So the tool gathers both (spec section 5's lookup order: Companies House,
then the business's own About page) and reconciles them into a
`contact_check` verdict:

| Verdict | Means | Needs you? |
|---|---|---|
| `agree` | Both sources name the same person | No |
| `likely_same` | Same surname, different forename — often a middle name or nickname | A glance |
| `differ` | Genuinely two different people | **Yes** |
| `owner_only` | Director found, nobody named on the site | No |
| `site_only` | Named on the site, no company match — often a sole trader | A glance |
| `none` | Nothing found; falls back to "FAO the Owner / Practice Manager" | No |

`likely_same` exists because of a real case: Companies House filed a director
as `MADSEN, John Jay` while the website named "Jay". One person, two renderings.
Middle names are kept from the register specifically so this can be spotted —
matching on the display name alone would have called it a conflict.

**On a `differ`, the tool defaults to the website's person** — they run the
place and a website is their problem to solve — but flags the row so you
decide. A run tells you which rows need you:

```
2 row(s) need you to pick who to address:
  MVMNT Physio & Health Hitchin
    Website names Jay Patel (practice manager); register names John Madsen
    as director. Different people — decide who actually owns the website
    decision.
```

The cull shows both sources side by side, so the choice takes seconds:

```
    address to: Jay Madsen  [likely_same]  <-- check this
      register: John Madsen  (ltd)   |   website: Jay Madsen (practice manager)
```

**Everything from the website is confidence `low`** — it's pattern matching
over marketing copy, not a register. It's offered to you, never silently
trusted, and if nothing is found the salutation stays "FAO the Owner /
Practice Manager" rather than guessing.

Reading the About page respects `robots.txt`, fetches at most four pages per
business, identifies itself honestly in the user agent, and caches for 30 days
like everything else. Disable it with `--no-site-contacts`.

> **The `contact_email` column is a signal about who to address, not a mailing
> list.** A personal mailbox (`jay@`) tells you who runs things in a way
> `info@` doesn't. Emailing it uninvited is not permitted under the spec's
> compliance rules, and for sole traders it's unlawful under PECR.

---

## Folder layout

One batch = one folder. One business = one subfolder keyed by Place ID. No
database until batch five and it's clearly needed.

```
batches/2026-09-01_physios_hitchin/
  batch.json          niche, area, dates, status counts, rejection reasons
  shortlist.csv       ranked output of discover, before you cull it
  approved.csv        the 10-15 you actually chose
  rejections.jsonl    every rejection, with the full record attached
  ChIJxxxx.../business.json
  ChIJxxxx.../mockup/   prompt.txt, brief.html, mockup.json — the Webflow brief
```

`batches/` and `.cache/` are gitignored — they're working output, not source.

---

## Development

```bash
python3 -m unittest discover -s tests -t .      # ~480 tests, no network needed
```

Every network client takes an injectable transport, so the whole pipeline is
testable offline. Pure logic (scoring, verdicts, name matching, tuning) is
separated from I/O and tested directly.

---

## Compliance notes

Carried from the spec, and they matter before batch one goes out:

- ICO data protection fee paid before the first batch is posted.
- Privacy notice URL in the letter footer and on the preview page.
- `company_type` is recorded because it decides email permissibility later:
  ltd companies are corporate subscribers under PECR, sole traders are not —
  never email a sole trader uninvited.
- Email follow-up **only** to people who opted in, phoned, or replied.

Places data is used through the official API — no scraping.

---

## What's next

Per the spec's build order, don't start Phase 1 until Phase 0 has been run a
couple of times for real. The next steps when you get there:

1. **Copy generation + voice validator** — one Claude call per business, JSON
   out, regenerate if a banned word appears or a review quote isn't verbatim.
2. **Letter PDF + QR + short URL** — WeasyPrint, A4, two pages.
3. **Approval sheet + approve/reject scripts.**
4. **Batch one:** 10–15 letters, tier-1 hand-built mockups.

Hand-building the first few mockups is deliberate, not a shortcut: it's what
tells you which sections and fields the template actually needs.
