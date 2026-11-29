# Setup and deployment

Stack: Supabase (Postgres + REST) + Vercel (static `public/` + functions in `api/`) + Gemini API. No build step.

## 1. Supabase
1. Create a project. Run `supabase/schema.sql` (tables, `cf_load` loader, row level security).
2. Load the data. Either host the `data/*.json` files at a public URL (for example this repo's raw GitHub URLs) and run, in the SQL editor:
   ```sql
   select cf_load('cf_campaigns',            '<base>/data/campaigns.json');
   select cf_load('cf_targets',              '<base>/data/targets.json');
   select cf_load('cf_daily_marketing',      '<base>/data/daily_marketing.json');
   select cf_load('cf_people',               '<base>/data/people.json');
   select cf_load('cf_registrations',        '<base>/data/registrations.json');
   select cf_load('cf_registration_history', '<base>/data/registration_history.json');
   select cf_load('cf_checkins',             '<base>/data/checkins.json');
   select cf_load('cf_interactions',         '<base>/data/interactions.json');
   ```
   Expected row counts: 7, 2, 481, 3685, 2840, 5907, 3370, 11650. (`cf_load` uses the `http` extension.)
3. Run `supabase/views.sql`, then `supabase/seed.sql` (the five experiments and the default plan).
4. Check: `select * from cf_v_overview;` returns 2050 unique visitors, 125 walk-ins, 2800 registrations.
5. Regenerate the JSON from the workbook any time: `python3 -I scripts/prep.py "Attendee Dataset.xlsx" data`.

## 2. Vercel
Environment variables (Production and Preview): `SUPABASE_URL`, `SUPABASE_ANON_KEY` (the **publishable** key), `GEMINI_API_KEY` (server only, mark Sensitive), optional `GEMINI_MODEL`. See `.env.example`.
- Easiest: import this GitHub repo in Vercel (framework "Other", output directory `public`, no build command). `vercel.json` sets the chat function to 60 s.
- Or the CLI: `npm i -g vercel && vercel --prod`.
- Turn off Vercel Authentication for a public demo link.

## 3. Local checks
```bash
node -e "require('./api/chat.js'); require('./api/config.js')"   # modules load
cd public && python3 -m http.server 8000                          # static pages (data needs Supabase + /api/config via vercel dev)
python3 -I scripts/model.py data/analysis.json                    # prints base 2,605 / stretch 2,951
```

## 4. Rebuild the deck
`python3 -I scripts/gen_deck.py <build-dir>` writes the HTML (needs `data/` and `scripts/model.py` in that directory); `node scripts/render.js deck.html out.pdf` prints it with Playwright's Chromium.
