// AI growth analyst. Gemini function-calling loop; every tool reads live data from Supabase (REST, anon key, RLS-protected).
// Env: GEMINI_API_KEY, SUPABASE_URL, SUPABASE_ANON_KEY, optional GEMINI_MODEL.
const M = require('../public/model.js');
let DEADLINE = 0;
const SB = process.env.SUPABASE_URL, KEY = process.env.SUPABASE_ANON_KEY, GKEY = process.env.GEMINI_API_KEY;
const MODELS = (process.env.GEMINI_MODEL ? [process.env.GEMINI_MODEL] : []).concat(['gemini-3-flash-preview', 'gemini-3.1-flash-lite', 'gemini-3.5-flash', 'gemini-flash-latest']);
const TABLES = ['cf_v_funnel', 'cf_v_overview', 'cf_v_status_pool', 'cf_v_weekly', 'cf_v_checkin_quality', 'cf_v_show_cohorts', 'cf_v_signal_showup', 'cf_campaigns', 'cf_targets', 'cf_daily_marketing', 'cf_people', 'cf_interactions', 'cf_registrations', 'cf_registration_history', 'cf_checkins', 'cf_tasks', 'cf_experiments'];
const H = { apikey: KEY, Authorization: 'Bearer ' + KEY };
const get = async (p, extra = {}) => { const r = await fetch(`${SB}/rest/v1/${p}`, { headers: { ...H, ...extra } }); if (!r.ok) throw new Error('database error ' + r.status + ' ' + (await r.text()).slice(0, 160)); return r; };
const rows = async p => (await get(p)).json();
const r1 = (x, d = 1) => (typeof x === 'number' ? +x.toFixed(d) : x);
const filt = s => String(s || '').split(',').map(x => x.trim()).filter(Boolean).map(x => { const [c, ...v] = x.split('='); if (!/^[a-z_]+$/.test(c) || !v.length) throw new Error('bad filter ' + x); const val = v.join('='); if (!/^[\w\-. :+]+$/.test(val)) throw new Error('bad filter value'); return `${c}=eq.${encodeURIComponent(val)}`; }).join('&');

async function state() {
  const [f, ov, pool, coh, set] = await Promise.all([rows('cf_v_funnel?order=campaign_id'), rows('cf_v_overview'), rows('cf_v_status_pool'), rows('cf_v_show_cohorts'), rows('cf_settings?key=eq.plan')]);
  return { f, ov: ov[0], pool, coh, plan: set[0] && set[0].value };
}
const TOOLS = {
  async get_overview() {
    const { f, ov, pool } = await state(); const t = await rows('cf_targets?order=effective_at.desc'); const { T } = M.diagnose(f);
    return { overview_2025: ov, status_of_registrations: pool, targets_latest_revised_plan: t[0], targets_launch_plan: t[1], blended_cost_per_attendee_inr: r1(T.cpa), totals: { ...T, spend: r1(T.spend, 0) },
      note: 'unique_visitors counts distinct external people admitted and verified (campaign-attributed attendees + walk_ins). Spend includes any entries added in the app.' };
  },
  async get_campaigns({ campaign_id } = {}) {
    const { f } = await state(); const { R, T } = M.diagnose(f);
    return { rule: 'scale if cost/attendee <= 0.85x blended and show-up >= 80%; fix if > 1.5x blended; else hold', blended_cost_per_attendee_inr: r1(T.cpa),
      campaigns: R.filter(r => !campaign_id || r.campaign_id === campaign_id).map(r => ({ id: r.campaign_id, name: r.campaign_name, owner: r.owner_name, status: r.status, audience: r.target_audience, spend_inr: r.spend, identified: r.identified, started_registration: r.started, registered: r.registered, confirmed: r.confirmed, attended: r.attended, opted_out: r.opted_out,
        cost_per_attendee_inr: r1(r.cpa), spend_share: r1(r.spendShare, 3), attendee_share: r1(r.attShare, 3), identified_to_registered: r1(r.idreg, 3), start_to_registered: r1(r.startreg, 3), registered_to_confirmed: r1(r.regconf, 3), show_up: r1(r.show, 3), opt_out_rate: r1(r.opt, 3), call: r.verdict, weakest_step: r.weakest,
        platform_counts_not_unique: { impressions: r.impressions, clicks: r.clicks, reach: r.reach, sessions: r.sessions, registration_starts: r.reg_starts } })) };
  },
  async get_cohorts() {
    const { coh } = await state(); const sig = await rows('cf_v_signal_showup'); const agg = (key) => { const m = {}; coh.forEach(r => { const k = key(r); (m[k] = m[k] || { confirmed: 0, attended: 0 }); m[k].confirmed += r.confirmed; m[k].attended += r.attended; }); return Object.entries(m).map(([k, v]) => ({ group: k, confirmed: v.confirmed, attended: v.attended, show_up: r1(v.attended / v.confirmed, 3) })); };
    return { by_brochure_download: agg(r => 'brochure=' + r.brochure), by_registration_lead_time_days_before_event: agg(r => r.lead_bucket), by_question_submitted: agg(r => 'question=' + r.question),
      by_engagement_event: sig.map(s => ({ event: s.event_type, confirmed_with: s.confirmed_with, show_up_with: r1(s.attended_with / (s.confirmed_with || 1), 3), show_up_without: r1((s.attended_all - s.attended_with) / ((s.confirmed_all - s.confirmed_with) || 1), 3) })),
      caution: 'Correlations among confirmed registrants; not causal uplift.' };
  },
  async get_weekly({ campaign_id } = {}) { return { columns: ['campaign_id', 'week_start', 'spend_inr', 'clicks', 'registration_starts'], rows: (await rows('cf_v_weekly?order=week_start' + (campaign_id ? '&campaign_id=eq.' + encodeURIComponent(campaign_id) : ''))).map(r => [r.campaign_id, r.week_start, r.spend, r.clicks, r.reg_starts]) }; },
  async get_checkin_quality() { return { rows: await rows('cf_v_checkin_quality'), note: 'result/verification/source of every check-in record (after removing exact import repeats). Only admitted + verified external people count as visitors.' }; },
  async get_plan() {
    const { f, coh, pool, ov, plan } = await state(); const F = M.facts(coh, pool, ov); const o = (c) => ({ m: plan.m, g: c === 'base' ? plan.g_base : plan.g_stretch, rec: c === 'base' ? 0 : plan.rec_stretch });
    const out = {}; for (const c of ['base', 'stretch']) { const P = plan['spend_' + c], res = M.run(f, F, P, o(c)); out[c] = { planned_channel_spend_inr: P, ops_reserve_inr: plan['ops_' + c], total_budget_inr: res.spend + plan['ops_' + c], projected_unique_visitors: Math.round(res.visitors), projected_registered: Math.round(res.registered), projected_confirmed: Math.round(res.confirmed), idea_contributions_visitors_in_order: M.contributions(f, F, P, o(c)).map(Math.round) }; }
    return { assumptions: { m: plan.m, note: 'm = share of a channel\'s average efficiency kept by each added rupee. It is an ASSUMPTION; the data has no spend experiments.', gap_closed_base: plan.g_base, gap_closed_stretch: plan.g_stretch, second_chance_recovery_stretch: plan.rec_stretch, walk_ins_held_flat: F.walkins }, evidence_inputs: F, scenarios: out,
      sensitivity_visitors_by_m: { base: [0.4, 0.6, 0.8].map(m => Math.round(M.run(f, F, plan.spend_base, { m, g: plan.g_base, rec: 0 }).visitors)), stretch: [0.4, 0.6, 0.8].map(m => Math.round(M.run(f, F, plan.spend_stretch, { m, g: plan.g_stretch, rec: plan.rec_stretch }).visitors)) } };
  },
  async get_experiments() { return { experiments: (await rows('cf_experiments?order=idea')).map(e => ({ ...e, verdict: M.verdict(e) })) }; },
  async list_tasks() { return { today: new Date().toISOString().slice(0, 10), tasks: await rows('cf_tasks?order=due') }; },
  async count_rows({ table, filters }) { if (!TABLES.includes(table)) throw new Error('table not allowed; choose from ' + TABLES.join(', ')); const r = await get(`${table}?select=*${filters ? '&' + filt(filters) : ''}`, { Prefer: 'count=exact', Range: '0-0' }); return { table, filters: filters || '', count: +(r.headers.get('content-range') || '').split('/')[1] }; },
  async sample_rows({ table, filters, limit }) { if (!TABLES.includes(table)) throw new Error('table not allowed'); return { rows: await rows(`${table}?select=*${filters ? '&' + filt(filters) : ''}&limit=${Math.min(+limit || 5, 20)}`) }; },
  async calculate({ expression }) { const x = String(expression).replace(/\^/g, '**'); if (!/^[0-9+\-*/().\s%]+$/.test(x) || x.length > 120) throw new Error('unsupported expression'); return { expression, result: Function('"use strict";return (' + x + ')')() }; },
};
const D = (name, description, props = {}, req = []) => ({ name, description, parameters: { type: 'object', properties: props, required: req } });
const S = { type: 'string' };
const DECL = [D('get_overview', 'Headline 2025 results: unique visitors, walk-ins, registrations, confirmed, spend, day-wise visitors, registration status pool, targets (launch and revised), blended cost per attendee.'),
  D('get_campaigns', 'Per-campaign funnel (identified, started registration, registered, confirmed, attended), spend, cost per attendee, conversion and show-up rates, opt-out rate, Scale/Hold/Fix call and weakest step. Optional campaign_id C01..C07 (or N.. for campaigns added in the app).', { campaign_id: S }),
  D('get_cohorts', 'Show-up of confirmed registrants by brochure download, registration lead time, question submitted and every engagement event.'),
  D('get_weekly', 'Weekly spend, clicks and registration starts per campaign.', { campaign_id: S }),
  D('get_checkin_quality', 'Check-in records by result, verification and source (scanner/manual).'),
  D('get_plan', 'The 2026 plan: base and stretch projections, idea contributions, assumptions and sensitivity.'),
  D('get_experiments', 'The five experiments with thresholds, current readings and the Scale/Change/Stop verdict.'),
  D('list_tasks', 'Tracked actions with owner, due date, status.'),
  D('count_rows', 'Count rows in a table or view with equality filters, e.g. table cf_checkins, filters "source=manual,result=admitted". Tables: ' + TABLES.join(', '), { table: S, filters: { type: 'string', description: 'col=value pairs separated by commas' } }, ['table']),
  D('sample_rows', 'Fetch up to 20 raw rows from a table with equality filters.', { table: S, filters: S, limit: { type: 'number' } }, ['table']),
  D('calculate', 'Evaluate arithmetic: digits and + - * / ( ) ^ % only.', { expression: S }, ['expression']),
  D('propose_task', 'Propose a tracked action. It is NOT created until the user clicks Confirm. Needs title, owner, due (YYYY-MM-DD); optional campaign_id.', { title: S, owner: S, due: S, campaign_id: S }, ['title', 'owner', 'due'])];
const SYS = `You are the embedded growth analyst for the CampusFest Mumbai attendee-growth campaign (Challenge A). You work only from the live Supabase data through your tools.
RULES: (1) Every number you state must come from a tool result in this conversation turn; never use memory, outside knowledge or guesses for figures, and if you have no tool result for a number, say you do not have it. (2) Do any arithmetic you add with the calculate tool and show it inline, for example 337 / 142 = 2.4x. (3) Keep facts from the tools apart from assumptions (the plan's m, gap closure, recovery rate) and correlations (cohort show-up differences are not causal), using plain words such as 'this assumes' or 'this is a correlation, not proven' only when it matters. (4) Recommend scale / change / stop with the numbers behind them. (5) To create work, call propose_task; never say a task exists until the user confirms. (6) If the data cannot answer, say so plainly and name what is missing.
THE DATA CAN ANSWER: spend, platform counts (impressions, clicks, reach, sessions: NOT unique people), identified people, registration starts, registrations and status history, confirmed, verified check-ins (including day 1 vs day 2, scanner vs manual, denied/pending), opt-outs, engagement events, weekly trends, the 2026 plan, experiments, tasks.
THE DATA CANNOT ANSWER: ticket price or revenue, attendee demographics/college/city, venue capacity, creative- or influencer-level results, causal uplift or incrementality, sponsor cash, any 2026 actuals (2026 figures are a model, not results), reasons for cancellations.
STYLE: talk like a sharp colleague. Give the answer first in one or two plain sentences, then at most three short sentences with the key numbers. No labels such as Evidence, Arithmetic or Recommendation, no markdown, no bullets, no headings, no tables. Mention an assumption or a data limit in one short sentence only if it changes the answer. Under 90 words unless the user asks for detail. Use Rs for rupees and round sensibly. Example of the right tone: Cut Creator Partners first. It costs Rs 337 per attendee, 2.4x the Rs 142 average, and only 60% of confirmed people showed up. Paid Social is next at Rs 274 and 59% show-up; together they took 55% of spend for 27% of attendees. Today's date: ${new Date().toISOString().slice(0, 10)}.`;

async function gemini(model, body) {
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), Math.max(3000, Math.min(16000, DEADLINE - Date.now())));
  try { const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`, { method: 'POST', signal: ac.signal, headers: { 'Content-Type': 'application/json', 'x-goog-api-key': GKEY }, body: JSON.stringify(body) }); const j = await r.json(); if (!r.ok) throw Object.assign(new Error((j.error && j.error.message) || 'HTTP ' + r.status), { status: r.status }); return j; } finally { clearTimeout(t); }
}
module.exports = async (req, res) => {
  if (req.method !== 'POST') return res.status(405).json({ error: 'POST only' });
  if (!GKEY || !SB || !KEY) return res.status(500).json({ error: 'Server is missing GEMINI_API_KEY, SUPABASE_URL or SUPABASE_ANON_KEY' });
  const b = req.body || {}; if (!Array.isArray(b.messages) || !b.messages.length || JSON.stringify(b).length > 20000) return res.status(400).json({ error: 'bad request' });
  const contents = b.messages.slice(-10).map(m => ({ role: m.role === 'assistant' ? 'model' : 'user', parts: [{ text: String(m.content).slice(0, 2000) }] }));
  DEADLINE = Date.now() + 50000; const proposals = [], used = []; let text = '', model = null, mi = 0;
  try {
    for (let i = 0; i < 8; i++) {
      let j = null, lastErr; if (Date.now() > DEADLINE - 2500) throw new Error('time budget used up; please ask a narrower question');
      for (; mi < MODELS.length && !j; ) { try { j = await gemini(MODELS[mi], { systemInstruction: { parts: [{ text: SYS }] }, contents, tools: [{ functionDeclarations: DECL }], toolConfig: { functionCallingConfig: { mode: i === 0 ? 'ANY' : 'AUTO' } }, generationConfig: { temperature: 0.2 } }); model = MODELS[mi]; } catch (e) { lastErr = e; mi++; } }
      if (!j) throw lastErr || new Error('no model available');
      const parts = (j.candidates && j.candidates[0] && j.candidates[0].content && j.candidates[0].content.parts) || [];
      const calls = parts.filter(p => p.functionCall);
      if (!calls.length) { text = parts.map(p => p.text || '').join('').trim(); break; }
      contents.push({ role: 'model', parts }); const resp = [];
      for (const c of calls) {
        const { name, args = {} } = c.functionCall; let out; used.push(name);
        try { if (name === 'propose_task') { const p = { id: 'T' + Date.now().toString(36) + Math.floor(Math.random() * 99), title: String(args.title).slice(0, 200), owner: String(args.owner).slice(0, 60), due: String(args.due).slice(0, 10), campaign_id: args.campaign_id || null }; proposals.push(p); out = { status: 'awaiting_user_confirmation', note: 'A confirmation card is shown to the user; the task is NOT created until they click Confirm.' }; } else if (TOOLS[name]) out = await TOOLS[name](args); else out = { error: 'unknown tool' }; } catch (e) { out = { error: String(e.message) }; }
        resp.push({ functionResponse: { name, response: { result: out } } });
      }
      contents.push({ role: 'user', parts: resp });
    }
    return res.status(200).json({ reply: text || 'I could not produce an answer. Please rephrase.', proposals, tools_used: used, model });
  } catch (e) { return res.status(502).json({ error: 'The analyst could not reach the language model: ' + e.message }); }
};
