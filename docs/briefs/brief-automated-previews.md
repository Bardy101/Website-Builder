# Implementation Brief — Automated Previews from Webflow Masters

**For:** Claude Code
**Target repo:** this one (`find.py` and friends)
**Companion doc:** `postal-pipeline-build-spec.md` §6, §7, §8, §14
**Status:** approved by the operator 2026-11-23 — ready to implement

---

## Problem statement

The current mockup route (`mockup.py`, built 2026-09-23) writes a prompt that
the operator pastes into Webflow's AI Site Builder, one prospect at a time.
Reviewed against what Webflow can actually do in November 2026, that route
cannot be automated and does not fit the operator's set-up:

- **Every prospect is manual.** Open Webflow, paste, wait, check for CMS,
  fill placeholders, export, upload, screenshot: 20–40 minutes each, and
  none of it batches.
- **Nothing in Webflow creates sites programmatically below Enterprise.** The
  Data API's *Create Site* is Enterprise-only; *Duplicate site* is a
  dashboard click with no API; the MCP server and Claude connector cannot
  create a site. The Data API's *update static content* endpoint only writes
  secondary locales, so it cannot fill a page's primary text either.
- **The operator is on the free Starter Workspace plan,** which has no code
  export and two unhosted sites — so it cannot produce a live preview per
  prospect at batch sizes of 10–15.
- **Output is uncontrolled.** The AI builder created CMS Collections despite
  the prompt saying not to; each run produces a different design, unlike the
  master the client would actually get; and spec §7 already warns that AI
  generators produce competent, generic layouts.

What Webflow *can* automate is filling an **existing** site: the official
Claude connector (on Webflow's MCP server, v2.x) creates and edits elements,
styles, variables and components, mostly without the Designer open. That fits
the moment of sale, not batch previews.

## Decisions already made (do not reopen)

| Question | Decision |
|---|---|
| What the letter carries | Printed desktop + phone screenshots **and** a QR to a live preview page (spec §8), with banner, opt-in form and 60-day expiry |
| Where Webflow sits | **Once per layout shape** to design a master; per-prospect drafts are generated outside Webflow; Webflow returns at the sale |
| Thin data (no services list, no about text) | **Claude writes niche-typical content**, within the guardrails in Part 1, and the approval step shows which parts were AI-written |
| Current Webflow plan | Starter (free). A paid Workspace plan is needed only to export master code — see Part 0 |

## The procedure, end to end

```
ONCE PER LAYOUT (operator, in Webflow)      PER PROSPECT (automatic)                  AT A SALE
Part 0: master design + data-field marks →  Part 1 copy.py  → copy.json               Part 6: duplicate master,
        code export → masters/<shape>/      Part 2 fill.py  → preview/index.html              Claude connector fills it
                                            Part 3 shoot    → insert.png ×2                   from the same copy.json
                                            Part 4 publish  → /p/<slug> live, expires
                                            Part 5 window   → one button per batch
```

The operator's per-prospect work becomes: look at the preview, approve or
reject.

---

## Part 0 — Masters (operator task, with tooling support)

### 0.1 What the operator builds

One Webflow site per layout shape — `clinic` first (batch one is physios),
then `professional`, `trades`, `generic` (the shapes `pipeline/mockup.py`
already assigns). Single page, **no CMS Collections**, sections as in
`PLANS[shape]["sections"]` in `pipeline/mockup.py`. The existing Webflow brief
prompt and the Claude connector may be used to get started; the master is
then refined by hand. It must look like something the operator would put
their name to — it is the product.

### 0.2 Field marking convention

Every element whose content differs per business gets a Webflow **custom
attribute** (Element settings → Custom attributes), which survives code
export:

| Attribute | On | Filled with |
|---|---|---|
| `data-field="<name>"` | a text element | that field's text (escaped) |
| `data-field-href="<name>"` | a link | `tel:`, `https://maps…`, etc. |
| `data-field-list="<name>"` | a wrapper | its **first child** is the item template, cloned once per list item; **every** existing child (the master's sample items) is removed first; the clones' inner `data-field` names are relative to the item (e.g. `title`, `body`) |
| `data-field-image="<slot>"` | an image | a photo from the stock set (Part 2.4) |
| `data-field-optional="<name>"` | any element | removed entirely if that field is empty |

Required field names — the schema `fill.py` validates every master against:

`business_name, headline, subheadline, cta_label, phone, phone_href,
address, hours (list: day, time), services (list: title, body), about
(list of paragraphs: text), review_quotes (list: text), rating_line,
maps_href, footer_line`

Optional: `named_contact`, `area_served` (trades).

### 0.3 Accent colour

The master uses a Webflow colour **variable named `accent`** for buttons and
links, plus `accent-text` for text on it. On the first export, confirm how
Webflow writes variables into the exported CSS (expected: CSS custom
properties on `:root`). `fill.py` overrides them by appending a `:root{…}`
rule. If the export does not emit variables as custom properties, stop and
flag it to the operator — do not fall back to rewriting class rules.

### 0.4 Export and storage

- Code export needs a **paid Workspace plan** (not Starter). The operator
  subscribes when masters are ready, exports, and may cancel until a master
  changes. Verify current plan names and prices at the time — Webflow
  repriced in May 2026.
- The unzipped export goes in `masters/<shape>/` **in the repo** (it holds no
  third-party data). Webflow's `webflow.js` and CSS stay as exported.
- `masters/<shape>/master.json` records the Webflow site name, export date
  and the schema version it was marked against.

### 0.4a Building the master with Claude — BUILT 2026-11-26

Added to Part 0 at the operator's request for as much automation as
possible. Claude's Webflow connector (Webflow MCP v2) can create elements,
styles and colour variables and set custom attributes
(`data_element_tool.set_attributes`), so it can build the whole marked-up
master in an empty site the operator creates; it cannot create the site,
or Interactions.

- `pipeline/master.py` holds the one statement of the contract: `FIELDS`,
  `IMAGE_SLOTS`, per-shape labels and fonts, `check()` and `build_prompt()`.
- `./master_prompt.py <shape> [--site NAME] [--out FILE]` writes the build
  prompt: hard rules (no CMS, no Interactions, the two colour variables),
  design tokens, and every section with the exact attributes to set. The
  GUI's Setup tab → Masters copies it to the clipboard.
- `tests/fixtures/master/clinic/` is a reference master built exactly as the
  prompt asks — the test fixture Parts 1–5 build against, and a picture of
  the target.

**Clinic master built in Webflow, 2026-11-26** (site "Clinic Master"),
by Claude Code through the Webflow MCP connector: colour variables `accent`,
`accent-text`, `text`, `muted`, `soft`, `border` (CSS names `--accent` etc.,
as `check_master.py` expects), then each section inserted with
`data_whtml_builder` from the reference master's markup. Every attribute was
read back and matches `pipeline/master.FIELDS`. Learned on the way:
the HTML builder accepts single-class CSS selectors only; `var(--accent)` in
its CSS links to the Webflow variable; an `<img>` whose `src` is not a site
asset is inserted with its attributes dropped, so image slots need
`set_attributes` afterwards; image uploads and element snapshots need the
Designer open with the MCP Bridge app. Fonts ("Source Serif 4", "Inter")
must be added in Site settings → Fonts; the API cannot install Google
Fonts.

### 0.5 `check_master.py` — BUILT 2026-11-26

`./check_master.py masters/clinic` lists every required field present or
missing, unknown field names, list wrappers with no first child, image slots,
and whether the `accent` variable was found. Exit code non-zero if anything
required is missing. This is the feedback loop while the operator marks up a
master.

---

## Part 1 — `copy.py`: the words (spec §6, mockup half)

**Input:** `business.json`, plus the facts and site content
`pipeline/mockup.build_brief()` already assembles (verified facts, verbatim
reviews filtered by `pick_reviews`, their current site's headline, services and
paragraphs, layout shape).
**Output:** `<batch>/<place_id>/copy.json`.

- One Anthropic API call per business; key from `ANTHROPIC_API_KEY` only.
  Model from `PIPELINE_COPY_MODEL`, defaulting to the latest capable Claude
  model at implementation time. JSON-only response, validated before saving.
- **Cached** by `place_id` plus a hash of the input facts and the prompt
  version; `--refresh-copy` regenerates. Re-running a batch must not re-spend.
- Writes only the `mockup` block of spec §6's `copy.json`, shaped so the
  Phase 1 letter brief can add the `letter` block beside it later.

Every field carries its **provenance**:

```json
{"mockup": {
  "headline":      {"text": "…", "source": "ai"},
  "services":      [{"title": "…", "body": "…", "source": "their_site"}],
  "review_quotes": [{"text": "…", "source": "google_review"}],
  "phone":         {"text": "01462 …", "source": "places"}
}}
```

`source` is one of `places`, `companies_house`, `their_site`,
`google_review`, `ai`.

### Guardrails (enforced by a validator, not only asked for in the prompt)

- **Facts are never generated:** name, phone, address, hours, rating and
  review count come from the record, never from the model.
- **Review quotes are verbatim** from `business.json` — reject and regenerate
  otherwise (spec §6).
- **Services:** where their own site lists services, use those (tidied, not
  extended). Otherwise niche-typical services for the layout shape, **at most
  four**, phrased generically ("Sports injury rehabilitation"), never a
  specialism a business might not offer (e.g. acupuncture, hydrotherapy).
- **Never invented:** qualifications or memberships, prices, awards, years
  trading, staff names, outcome claims, "best/leading/No.1". The validator
  rejects digits outside the known facts, and a configurable banned-word list
  (spec §6 voice rules plus credential words such as `HCPC`, `chartered`,
  `certified`, `award`).
- **About text** is two short paragraphs written from the verified facts and
  their own wording; nothing the record doesn't support.
- British spelling, plain English, the spec §6 voice rules.
- Three failed validations → the business is marked `copy_failed` with the
  reasons, and skipped; never saved half-valid.

---

## Part 2 — `fill.py`: the page

**Input:** `copy.json`, `business.json`, `masters/<shape>/`.
**Output:** `<batch>/<place_id>/preview/` — `index.html` plus the master's
assets.

### 2.1 Filling

- Parse the master's `index.html` with BeautifulSoup; fill each
  `data-field*` element per the Part 0 convention. Text is escaped, never
  inserted as HTML.
- Lists clone the first child per item and remove every original child
  (the master's sample items).
- `data-field-optional` elements with empty fields are removed, so a missing
  rating line leaves no stray label.
- Strip the `data-field*` attributes from the output.

### 2.2 Accent

Brand colour from `pipeline/mockup.brand_colour()` (their own site only; never
a social or directory page), else the shape palette in `PLANS`. Text colour
from `text_on()`. Applied per Part 0.3.

### 2.3 Required additions

- **Concept banner** fixed across the top on every preview: "A first-draft
  concept for {name}, prepared by {YOUR_BUSINESS_NAME} — nothing here is live
  or published on your behalf." (spec §7). Injected by `fill.py`, not part of
  the master, so it can never be forgotten.
- **Opt-in form** (Part 4.3) injected above the footer.
- `<meta name="robots" content="noindex,nofollow">`.
- No Google Maps embed (it needs a key in a public page): `maps_href` is a
  "View on Google Maps" link from the record's `maps_url`.

### 2.4 Photos

From an operator-supplied, licensed stock set in `assets/stock/<shape>/`
(committed; record the licence in `assets/stock/LICENCES.md`). Each
`data-field-image` slot gets a photo chosen deterministically from the
`place_id` (so a re-run picks the same one). **No Places photos** — they are
billed per request and often poor (spec §7). An empty stock folder is an
error, not a silent blank.

### 2.5 Review mode

`fill.py --mark` writes `preview/review.html`: the same page with every
`ai`-sourced field outlined and a legend, so approval can see exactly what the
model wrote. Never published.

---

## Part 3 — Screenshots

Playwright, reusing `pipeline/screenshots.py`'s browser set-up: 1440×900
desktop and 390×844 phone of the **local** `preview/index.html` →
`insert-desktop.png` and `insert-mobile.png` in `<batch>/<place_id>/`. The
banner must be visible in both. Written via the existing `.part` rename.

---

## Part 4 — `publish.py`: live previews

### 4.1 Hosting

Cloudflare Pages (free), one project, previews at
`https://<preview-domain>/p/<slug>/`. `slug` = slugified business name plus
six random characters, generated once and stored in
`<batch>/<place_id>/preview.json` with `published_at` and `expires_at`
(published + 60 days, spec CLAUDE.md data-handling rule).

### 4.2 Deploy model

`publish.py` rebuilds a local `site/` folder from **every unexpired,
approved** preview across all batches, then deploys the whole folder
(`wrangler pages deploy` or Cloudflare's direct-upload API — pick the one
that needs least installed on Windows; token from `CLOUDFLARE_API_TOKEN`).
Expiry is therefore "not included in the next deploy": an expired slug serves
a static "this concept has expired" page. `publish.py --prune` deploys with
no new previews, for a scheduled task (Windows Task Scheduler) to run
nightly. `site/` is gitignored.

Only previews the operator approved are published (Part 5).

### 4.3 Opt-in form

The one non-static piece. A Cloudflare Pages Function at `/optin` receives
the form (email, unticked consent checkbox that must be ticked, the slug, a
timestamp) and stores it in Cloudflare KV. `optins.py` pulls new submissions
into `optins.jsonl` in the project and prints them. No email is sent to
anyone by the pipeline (CLAUDE.md: no electronic outreach); the operator
replies to an opt-in by hand. Privacy link to the operator's notice URL from
`.env` (`PRIVACY_URL`).

### 4.4 Out of this brief

QR codes, short URLs and hit logging belong to the letter stage (spec §8) and
its own brief. `preview.json` records the live URL for that stage to use.

---

## Part 5 — The window and the menu

Both stay skins over the CLIs (CLAUDE.md conventions).

- `previews.py --batch <dir> [--place ID …|--approved] [--refresh-copy]`
  runs Parts 1–3 for each business; `--approve ID` / `--reject ID` record the
  decision in `preview.json`.
- **Shortlist pane:** "Build preview" (runs it for that business, then opens
  `review.html`), and Approve / Reject once a preview exists.
- **Batches tab:** "Build previews for every kept one", "Publish approved
  previews".
- **Setup tab:** `ANTHROPIC_API_KEY` and `CLOUDFLARE_API_TOKEN` join the key
  list (`run.KEY_INFO`, same `.env` handling); `PRIVACY_URL` and the preview
  domain beside "Your business name".
- `run.py` menu entries for the same.

---

## Part 6 — At a sale

`handover.py --batch <dir> --place ID` writes
`<batch>/<place_id>/handover/`:

- `webflow-fill-prompt.txt`: instructions for Claude with Webflow's
  connector — "In site <name>, fill each element with custom attribute
  `data-field=…` with …", every value from the same `copy.json`, plus the
  accent variable value. The operator duplicates the master in Webflow (one
  click — there is no API for it), then pastes this into Claude.
- `checklist.md`: duplicate master → run the prompt → swap stock photos for
  the client's own → client buys their Site plan in their Workspace and
  invites the operator as a guest (spec §7 amendment) → publish.

The live site and the preview come from the same master and the same
content, so clause 6's "what you saw is what you get" holds.

---

## What happens to the existing `mockup.py`

Kept as the aid for **building masters** and as a manual fallback. Its
`build_brief()` facts gathering becomes `copy.py`'s input. Its prompt's
"never invent services" rule is changed to match the thin-data decision
above. The GUI button is relabelled "Webflow prompt (manual)" and moved below
"Build preview".

## Docs to update on completion

- Spec §6/§7: amendment pointing here; the §7 "Webflow brief" amendment's
  two tensions are resolved by this brief.
- Spec §14 Phase 2 table: replace "buy HTML templates" with masters.
- `package-definition.md` clause 6: Webflow Site plans were repriced in May
  2026 (Basic $15/mo billed yearly, $25 monthly; the CMS plan is now
  Premium). Flag "~£10–20/month" to the operator rather than rewriting it.
- README, CLAUDE.md build state, `.env.example`.

---

## Acceptance criteria

1. `check_master.py` passes on the operator's clinic master export, and fails
   with a named list when a required field is removed.
2. `copy.py` on a batch writes `copy.json` for every kept business; a second
   run makes **no** API calls; `--refresh-copy` makes one per business.
3. The validator rejects, in unit tests: a paraphrased review quote, an
   invented price, a credential word, a phone number that isn't the record's,
   and more than four AI-typical services.
4. `fill.py` produces a preview with every required field filled, no
   `data-field` attributes left, the banner present, and `review.html`
   outlining exactly the `ai`-sourced fields.
5. A business with no website, no hours and no reviews still yields a
   complete-looking preview, with optional sections removed rather than
   showing blanks or brackets.
6. Desktop and phone screenshots exist for every preview and show the banner.
7. `publish.py` deploys only approved previews; a preview past `expires_at`
   serves the expired page after the next deploy or `--prune`.
8. An opt-in submitted on a live preview appears in `optins.jsonl` after
   `optins.py`, with its consent flag and timestamp; nothing is emailed.
9. `handover.py` writes a fill prompt whose values match `copy.json` exactly.
10. All of the above run offline in tests (API, Cloudflare and Playwright
    injected), as the existing suite does.

## Out of scope

- Letter copy, letter PDF, QR, short URL, hit log (Phase 1 letter brief).
- Interactions/animations created by automation — Webflow's MCP cannot make
  them; they come from the master as exported.
- Multi-page previews.
- Automating site duplication at sale (no API below Enterprise).
- Claude reviewing screenshots (spec tier 3).

## Operator actions this brief depends on

1. Build and mark up the clinic master (Part 0); others can follow.
2. A paid Webflow Workspace plan for the export.
3. A licensed stock photo set per shape.
4. A Cloudflare account, a preview domain, and an API token.
5. An Anthropic API key.
6. A privacy notice URL.

Parts 1–5 can be built and tested against a small sample master committed
under `tests/fixtures/master/` before the operator's real master exists.
