# CampusFest Growth Center: Challenge A (Attendee Growth), Mumbai

Presented by **Jainendrajeet Gupta**. Growth APM assignment.

| Deliverable | Where |
|---|---|
| 3-slide strategy (PDF) | `Growth_Strategy_3_Slides.pdf` (also `deck/`) |
| Working product (dashboard + campaign/task management + AI analyst) | https://campusfest-growth-center-raj24wc-6209.vercel.app (alias: https://campusfest-growth-center-olive.vercel.app) |
| Code | this repository / zip: `public/` (app), `api/` (serverless), `supabase/` (schema, views, seed), `data/` (dataset exports), `scripts/` (export, model, deck) |

## 1. Choices
- **Challenge A, Mumbai.** The workbook has **no city field**, so Mumbai is a judgement, not a measured fact. Reason: four of the five cheapest 2025 channels (Referrals Rs 69, College Partnerships Rs 81, Community Groups Rs 97, Ambassadors Rs 108 per attendee) run on peer, club and campus networks, which a dense metro lets compound.
- **Only the provided workbook is used** (`Attendee Dataset.xlsx`, its Read me and Field guide). The Sponsor workbook is not used. No external market data was added: audience size is therefore measured as *people identified*, because the workbook says `target_audience` is "not an observed audience count".

## 2. Data handling (all from the workbook's own Read me)
| Rule | Effect |
|---|---|
| Remove exact repeats of the same stable ID (import retries) | daily marketing 483 to 481, registration history 5,911 to 5,907, check-ins 3,390 to 3,370 |
| Visitor = distinct **external** person with result `admitted` AND verification `verified` | **2,050** (1,925 campaign-attributed + 125 walk-ins with no campaign) |
| Latest status version per registration | 2,500 confirmed, 183 cancelled, 88 waitlisted, 29 interested (2,800 external registrations) |
| Spend = net posted ledger | Rs 2,74,000 against Rs 3,00,000 approved (revised plan) |
| Reach, impressions, clicks, sessions | Non-unique platform counts: shown for diagnosis only, never funnel stages |
Everything loads into Supabase unchanged (`data/*.json`, 3,685 people, 11,650 interactions, 2,840 registrations, 5,907 status rows, 3,370 check-ins, 481 marketing rows); the rules above are SQL views (`supabase/views.sql`), so the app and chatbot always compute from source records.

## 3. What the 2025 data shows (sourced; computed in `supabase/views.sql`, checked against pandas)
- Paid Social + Creators: 55% of spend, 27% of attendees; Rs 274 / Rs 337 per attendee; show-up 59% / 60%; opt-out 12% / 9% (others 3-4%).
- Confirmed people **without a brochure download**: 1,140 of 2,500, show-up **70.6%** vs **82.4%** with one. Question submitters: 85.7% (n=175).
- **Early registrants** (43+ days before the event): 982 people, show-up **72.7%** vs 79.9% for those who registered 15-28 days out.
- **Abandoned registrations**: 3,075 identified people started registering, 2,800 finished; Paid Social and Creators finish 87% / 83% of starts, the median channel 94%.
- **Unconfirmed pool**: 183 cancelled + 88 waitlisted + 29 interested = 300 registrations already paid for. Day 1 visitors 1,430, day 2 1,345, 725 came both days.
- Nurture-email clickers show up at 77.0%, the same as everyone else, so email is not a show-up lever.

## 4. The 2026 model and calculations (`public/model.js`, `scripts/model.py`; JS and Python agree exactly)
Per channel *c* with 2025 spend S, attendees A, identified I, started T, registered R, confirmed C:
1. **Move budget (idea 1).** Factor f = 1 + m x (plan - S) / S, applied to I, R, C and A. Rule for the plan: Paid Social and Creators are cut to 50%; freed money (plus any headroom) fills channels in order of lowest 2025 cost per attendee (Referrals, Organic, College, Community, Ambassadors), each capped at +100% of its 2025 spend.
2. **Follow up on abandoned sign-ups (idea 3).** Start-to-registered rate moves toward the cross-channel median (94.3%) by gap fraction g.
3. **Win back cancelled and waitlisted people (idea 5).** Recovered confirmations = 300 x (registrations scale) x recovery rate (stretch only).
4. **Brochure at confirmation (idea 2).** Show-up of everyone rises by g x (82.35% - 70.61%) x 45.6% (share of confirmed without a brochure download).
5. **Reminder for early registrants (idea 4).** g x (79.94% - 72.71%) x 39.3% (share who are early) x (1 - 51.9%), the last term removing the overlap with idea 2 (share of early registrants who also skipped the brochure).
6. Visitors = attendees + 125 walk-ins (held flat). Contributions are added one idea at a time, so they sum exactly to the total.

| | 2025 actual | Base | Stretch |
|---|---|---|---|
| Spend (channels + ops reserve) | Rs 2.74L | Rs 3.0L (2.74L + 26k) | Rs 3.26L (3.0L + 26k) |
| Identified / Registered / Confirmed | 3,500 / 2,800 / 2,500 | 3,898 / 3,254 / 2,938 | 4,124 / 3,489 / 3,227 |
| **Unique visitors** | **2,050** | **2,605** (+555, +27%) | **2,951** (+901, +44%) |
| Gain by idea 1 / 2 / 3 / 4 / 5 | | +433 / +79 / +23 / +20 / +0 | +580 / +173 / +46 / +44 / +58 |
| Sensitivity to m = 0.4 / 0.6 / 0.8 | | 2,458 / 2,605 / 2,751 | 2,745 / 2,951 / 3,156 |

**Assumptions (not in the data):** `m` = 0.6 (share of a channel's average efficiency kept by each added or removed rupee; the data has no spend experiments); g = 0.5 base and 1.0 stretch (share of each measured gap closed); recovery 20% (stretch only); cut Paid/Creators to 50%; +100% cap per channel; Rs 26k ops reserve for ideas 2-5 (the headroom between 2025 spend and the approved Rs 3.0L); walk-ins flat. Cohort gaps are **correlations**, to be confirmed by the hold-outs in slide 3. **Venue capacity is not in the data and is not modelled** (88 waitlisted people hint at a limit).

## 5. Prioritization framework
Score = base-case visitors x evidence grade / Rs 10k of new budget. Evidence grade (my own scale): 1.0 effect visible across 2,000+ people (ideas 1-2), 0.7 visible in a subgroup of 275-982 people (ideas 3-4), 0.4 only the pool size is known (idea 5). Idea 1 is money-neutral so it ranks first as the enabler. Scores: brochure at confirmation 79, abandoned sign-ups 27, early reminder 23, win-back stretch only. Not doing: a bigger paid or creator push, more nurture email, buying reach, and a day-2 return campaign (the target counts unique people).

## 6. The product
Single-page app (`public/index.html`, no build step) reading **Supabase** over REST, plus two Vercel functions: `api/config.js` and `api/chat.js` (Gemini).
- **Overview**: KPIs vs the revised and launch targets, funnel, spend vs results, day split, unconfirmed pool, projection.
- **Campaigns & data**: diagnosis table (Scale/Hold/Fix, weakest step, trend). Management: edit owner/status, add a campaign, **add a spend entry, record a check-in, change a registration status**. Each creates an `APP-` row; every metric, the plan and the chatbot recompute. Source rows from the workbook cannot be edited or deleted (row level security); app rows can be removed.
- **2026 plan**: editable spend per channel, m, g, recovery; base/stretch projection, per-idea contributions, sensitivity; saved to `cf_settings`.
- **Experiments**: five ideas with scale/change/stop thresholds from slide 3; enter a reading, the verdict updates; "Add action" creates a task.
- **Actions**: tasks with owner, due date, status, persisted in Supabase.
- **AI analyst**: Gemini with tools over the live database, with a free-only OpenRouter fallback. Simple questions (cancelled and waitlisted counts, day 1 vs day 2, the headline summary) are answered by rules straight from the data with no model call. Everything else starts with a fresh snapshot (headline totals, the full funnel per campaign and per owner) already in the prompt, so most answers need one model call, and identical questions on identical data are cached for 30 minutes. For anything else it searches: `describe_data` lists every table and view with its columns, `query_data` filters (`=`, `!=`, `>`, `<`, `>=`, `<=`, `~` like, `in`), sorts and limits any of them, `count_rows` counts matches, `lookup_person` pulls everything about one person id, and `simulate_plan` runs a what-if (for example move Rs 20,000 between channels) through the same model as the Plan tab. Other tools: `get_overview`, `get_campaigns`, `get_cohorts`, `get_weekly`, `get_plan`, `get_experiments`, `list_tasks`, `calculate` and `propose_task` (tasks are created only after you click Confirm). The prompt keeps facts, assumptions and correlations apart and lists what the data cannot answer.
- **Suggested test workflow**: ask "Which campaign should I cut and why?", then "Create actions for the top 2 fixes" and Confirm (see Actions); in Campaigns add a spend entry and ask again; ask "What is Paid Social ticket revenue?" to see the refusal; ask "How many check-ins came from the manual source?" for a raw-data count.

## 7. Setup
See `DEPLOY.md` (Supabase schema + data load, Vercel environment variables, local checks).

## 8. Testing performed
- Model parity: Python and JS give identical base/stretch (2,605 / 2,951) and contributions.
- Database: every view reproduces the workbook numbers (2,050 visitors, all seven channel funnels, 183/88/29 pool, brochure and lead-time show-up, day split).
- Front end: real browser (Playwright) with mocked REST: all five tabs render with no console errors; plan save, task add, spend entry and AI-proposed task confirm produce the expected writes. **This found one bug (a `step` attribute rejected valid spend amounts) which is fixed.**
- Chat reliability: a failure-injection suite replaces both Gemini and OpenRouter with fakes that return 429 quota errors (including "per day" limits and errors inside a 200 body), 503s, 404s for retired models, 400s, 401 and 402 for the OpenRouter key, hangs, truncated (`MAX_TOKENS` or `length`), empty, blocked and malformed replies, endless tool loops, tool errors, an OpenRouter model-list outage, a database outage and oversized requests. 69 cases pass. They also check the OpenRouter request itself: the OpenAI-style tool format, tool calls and results matched by id, history carried across providers in both directions, Google-only provider routing with fallbacks off, only free `google/gemini*:free` models that support tools, the model list cached for 10 minutes, and the key sent only in the Authorization header and never present in any output. The handler never returns an empty reply: when every model fails it answers from the live data and says so. A few real calls then check the live site. The browser retries once on a bad gateway and shows a plain message on a hard failure.
- Deployment: build succeeds; `/api/config` serves; `/api/chat` boots and loads the shared model.
- **Not verified from my sandbox** (it cannot reach vercel.app or supabase.co from a browser): an end-to-end click-through of the live site, (the live chat path was confirmed working by use). Please run the workflow in section 6 once.

## 9. Tools and what was reused
Claude Code (AI-assisted development of all code here), Python (pandas, openpyxl) for the export, model and deck, Chromium/Playwright for the PDF and browser tests, Supabase (free), Vercel (Hobby), Google Gemini API (the four lite models first, then the larger ones) and, as an optional free-only fallback, OpenRouter limited to free Google Gemini models. The earlier draft's `gemini-2.5-flash` default no longer works for new keys and was replaced. Nothing was copied from the reference deck: the model, numbers, ideas and thresholds here are derived from the workbook.

## 10. Known limitations
- `m`, g, the recovery rate and the +100% cap are assumptions; the 2025 data has no cost-vs-scale experiments, so response curves are unproven.
- Attribution is first-source, not causal; 125 walk-ins are unattributed. Cohort differences are correlations.
- **Demo security:** no login. Anyone with the link can add tasks, plan changes, spend entries, check-ins and status versions (source records are protected). `/api/chat` is open and uses the owner's Gemini key without rate limiting; add auth and a rate limit before real use. The Supabase publishable key is public by design.
- **Free quotas only.** The larger Gemini models allow only 20 requests a day per model on the free tier, and some are often overloaded. The handler rotates the starting model across the four Google lite models, then the larger Google models, then OpenRouter's free Google Gemini models (listed at request time, kept for 10 minutes, and skipped if there are none). It remembers which models are failing (a 429 "per day" limit pauses a model for 30 minutes, other 429s for the retry time given, 503s for 45 seconds, retired models for hours), starts a backup from a different provider if a model has not answered in 5 seconds, answers simple questions with no model call, caches repeats, and falls back to answers built from the live data. No paid credits or billing are used or required. **Current status of the OpenRouter fallback:** on 29 Nov 2026 OpenRouter listed 439 models, 39 of them Google Gemini, but none free. The only free Google models were two Gemma 4 models, which are not Gemini, so by the rule above the fallback is idle and the handler answers from Google or from the live data. It checks the list every 10 minutes and starts using a free Gemini model as soon as one appears. The OpenRouter request format and failure handling are verified with the simulated suite only, because there was no eligible model to call for real.
- The free Supabase project pauses when idle. Venue capacity, revenue and demographics are not in the data.
- The Vercel project is not linked to GitHub (the GitHub integration is not installed on that account). Each deployment runs `scripts/vercel-build.sh`, which downloads a pinned commit of this repo and assembles the site and the two functions from it, so what is live always matches a commit here. To update, push and redeploy with the new commit hash (see `DEPLOY.md`).
- Rotate the GitHub token and Gemini key that were shared in chat.
