"""Generate the 3-slide strategy HTML from the model + workbook facts. Usage: python3 -I gen_deck.py <build_dir>"""
import sys, json, importlib.util, pandas as pd
B = sys.argv[1]
sys.argv = ["model.py", f"{B}/data/analysis.json"]
import os
spec = importlib.util.spec_from_file_location("model", os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.py")); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
F, ST, IDS = M.F, M.ST, M.IDS
dm = pd.DataFrame(**{"columns": json.load(open(f"{B}/data/daily_marketing.json"))["cols"], "data": json.load(open(f"{B}/data/daily_marketing.json"))["rows"]})
camp = json.load(open(f"{B}/data/campaigns.json")); AUD = {r[0]: r[3] for r in camp["rows"]}
tot = dm[["impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts"]].sum()
OPS = 26000                                        # headroom between 2025 spend (Rs 2.74L) and the approved Rs 3.0L
base_P, str_P = M.alloc(274000), M.alloc(300000)
rb = M.run(base_P, g=0.5, rec=0.0); rs = M.run(str_P, g=1.0, rec=0.20)
att25 = sum(ST[c]["att"] for c in IDS); vis25 = att25 + F["walkins"]
ident = lambda P: sum(ST[c]["ident"] * (1 + 0.6 * (P[c] - ST[c]["spend"]) / ST[c]["spend"]) for c in IDS)
ib, is_ = ident(base_P), ident(str_P)
def seq(P, g, rec):
    prev, out = vis25, []
    for k in range(1, 6):
        v = M.run(P, g=g, rec=rec, ideas=tuple(range(1, k + 1)))["visitors"]; out.append(round(v - prev)); prev = v
    return out
cb, cs = seq(base_P, 0.5, 0.0), seq(str_P, 1.0, 0.2)
sens = {k: [round(M.run(P, m=m, g=g, rec=rec)["visitors"]) for m in (0.4, 0.6, 0.8)] for k, P, g, rec in (("base", base_P, .5, 0.0), ("str", str_P, 1.0, .2))}
n = lambda v: f"{round(v):,}"
k = lambda v: f"{v/1000:.1f}".rstrip("0").rstrip(".")
V = dict(vb=round(rb["visitors"]), vs=round(rs["visitors"]))
tb, ts = 300000, 326000                               # base: channels 2.74L + 26k ideas = 3.0L ; stretch: channels 3.0L + 26k ideas
cpa_b, cpa_s = tb / (rb["visitors"] - 125), ts / (rs["visitors"] - 125)
rows = ""
CALL = {"C01": "Hold; +Rs 22k only in stretch", "C02": "Cut to 50%", "C03": "Cut to 50%", "C04": "Scale x2", "C05": "Scale x2", "C06": "Scale x2", "C07": "Scale x1.75 (x2 stretch)"}
SHORT = {"C01": "Peers hearing via ambassadors", "C02": "Students seeing paid social", "C03": "Followers of creator content", "C04": "College clubs and groups", "C05": "Friends invited by interested students", "C06": "People searching for event info", "C07": "Student interest and community groups"}
for c in IDS:
    s = ST[c]; comp = M.COMP[c]
    rows += f"<tr><td><b>{s['name']}</b> <span class=s>&middot; {SHORT[c]}</span></td><td>{s['ident']}</td><td>{s['att']}</td><td>Rs {s['cpa']:.0f}</td><td>{s['att']/s['conf']*100:.0f}%</td><td>{comp*100:.0f}%</td><td>{s['spend']/1000:.0f} &rarr; {base_P[c]/1000:g} / {str_P[c]/1000:g}</td><td>{CALL[c]}</td></tr>"
json.dump(dict(base=V["vb"], stretch=V["vs"], cb=cb, cs=cs, sens=sens, ib=ib, is_=is_, regb=rb["reg"], regs=rs["reg"], confb=rb["conf"], confs=rs["conf"]), open(f"{B}/data/deck_numbers.json", "w"), indent=1)
CSS = """
*{box-sizing:border-box;margin:0}@page{size:1456px 816px;margin:0}body{font:13.5px/1.38 'Inter','Segoe UI',Helvetica,Arial,sans-serif;color:#17212b;background:#fff}
.sl{width:1456px;height:816px;position:relative;overflow:hidden;page-break-after:always;background:#fff}
.hd{background:#0f2a30;color:#fff;padding:24px 46px 16px;border-bottom:5px solid #19b394}.hd h1{font-size:34px;letter-spacing:-.4px}.hd p{color:#a9c4c9;margin-top:4px;font-size:14.5px}
.bd{padding:12px 46px}.ft{position:absolute;bottom:12px;left:46px;right:46px;color:#7a8b90;font-size:11.5px;display:flex;justify-content:space-between}
table{border-collapse:collapse;width:100%}th{background:#0f2a30;color:#fff;text-align:left;font-weight:600;padding:6px 8px;font-size:12px}td{padding:3px 8px;border-bottom:1px solid #e3ebed;vertical-align:top}tr:nth-child(even) td{background:#f5f9f9}
.s{color:#5f7378;font-size:11px}.t{font-weight:700;font-size:14.5px;margin:7px 0 4px}.k{display:flex;gap:12px;margin:8px 0 6px}.k div{flex:1;border:1px solid #d5e3e5;border-radius:8px;padding:6px 12px;background:#f5f9f9}.k b{display:inline-block;font-size:25px;letter-spacing:-.5px;margin-right:8px}.k .g{background:#19b394;border-color:#19b394;color:#04201b}.k .g span{color:#04201b}
.k span{font-size:12px;color:#506369}.two{display:grid;grid-template-columns:1.12fr 1fr;gap:22px}.n{font-size:12.2px;color:#2a3a40}.n li{margin:2px 0 2px 16px}.bar{display:inline-block;height:9px;background:#19b394;border-radius:2px;vertical-align:middle}.red{color:#b3361f;font-weight:700}.grn{color:#0a7a62;font-weight:700}
"""
S1 = f"""<section class=sl><div class=hd><h1>How high can I aim? {n(round(rs['visitors'],-1))} unique visitors, with {n(round(rb['visitors'],-1))} as the base</h1><p>Challenge A: Attendee Growth &nbsp;|&nbsp; CampusFest, Mumbai &nbsp;|&nbsp; Presented by Jainendrajeet Gupta</p></div><div class=bd>
<p class=n><b>Why Mumbai.</b> Four of the five cheapest 2025 channels (Referrals Rs 69, College Partnerships Rs 81, Community Groups Rs 97, Ambassadors Rs 108 per attendee) run on peer, club and campus networks, which a dense metro lets compound. The workbook has no city field: this is a judgement, not a measured fact.</p>
<div class=k><div><span>2025 actual (workbook)</span><b>{n(vis25)}</b><span>unique visitors; goal 2,200 (93%)</span></div><div><span>Base 2026</span><b>{n(rb['visitors'])}</b><span>Rs 3.0L; +{n(rb['visitors']-vis25)} (+{(rb['visitors']/vis25-1)*100:.0f}%); Rs {cpa_b:.0f} per attendee</span></div><div class=g><span>Stretch 2026</span><b>{n(rs['visitors'])}</b><span>Rs 3.26L; +{n(rs['visitors']-vis25)} (+{(rs['visitors']/vis25-1)*100:.0f}%); Rs {cpa_s:.0f} per attendee</span></div></div>
<div class=two><div><div class=t>Funnel model (campaign-attributed; 125 walk-ins held flat)</div><table><tr><th>Stage</th><th>2025 actual</th><th>Base</th><th>Stretch</th><th>How it is built</th></tr>
<tr><td>Identified people</td><td>3,500</td><td>{n(ib)}</td><td>{n(is_)}</td><td>2025 x spend factor, by channel</td></tr>
<tr><td>Registered</td><td>2,800</td><td>{n(rb['reg'])}</td><td>{n(rs['reg'])}</td><td>+ finish-line rescue</td></tr>
<tr><td>Confirmed</td><td>2,500</td><td>{n(rb['conf'])}</td><td>{n(rs['conf'])}</td><td>2025 confirm rate; stretch adds recoveries</td></tr>
<tr><td>Attended (verified)</td><td>{n(att25)}</td><td>{n(rb['att'])}</td><td>{n(rs['att'])}</td><td>2025 show-up + pass-pack, early-bird lift</td></tr>
<tr><td>+ Walk-ins</td><td>125</td><td>125</td><td>125</td><td>Unattributed; held flat</td></tr>
<tr><td><b>Unique visitors</b></td><td><b>{n(vis25)}</b></td><td><b>{n(rb['visitors'])}</b></td><td><b>{n(rs['visitors'])}</b></td><td>m 0.4 to 0.8: base {n(sens['base'][0])}-{n(sens['base'][2])}, stretch {n(sens['str'][0])}-{n(sens['str'][2])}</td></tr>
</table>
<p class=s style="margin-top:4px">Above the funnel (platform counts, not unique people; diagnosis only): reach {k(tot.reported_reach)}k, clicks {k(tot.clicks)}k, sessions {k(tot.landing_page_sessions)}k, registration starts {k(tot.registration_starts)}k. First funnel stage = identified people.</p></div>
<div><div class=t>Why believe it: what 2025 already shows</div><ul class=n>
<li>Paid Social and Creators took <b>55% of spend for 27% of attendees</b> (Rs 274, Rs 337 each) and showed up at 59-60%, against 81-92% elsewhere.</li>
<li><b>1,140 of 2,500 confirmed never opened the brochure</b>: 70.6% show-up vs 82.4% for those who did. <b>982 early registrants</b> (43+ days out): 72.7% vs 79.9% at 15-28 days.</li>
<li><b>275 started registering and stopped.</b> Paid Social and Creators finish 87% and 83% of starts; the median channel finishes 94%.</li>
<li><b>300 registrations never confirmed</b> (183 cancelled, 88 waitlisted, 29 interested): leads already paid for.</li></ul>
<div class=t>Assumptions I could not source</div><ul class=n>
<li><b>m = 0.6:</b> an added rupee keeps 60% of a channel's 2025 average efficiency (no spend experiments in the data). Any channel is capped at +100% of its 2025 spend.</li>
<li>Base closes half of each measured gap, stretch all of it; second-chance recovery 20%, stretch only. Gaps are correlations until slide 3's hold-outs confirm them.</li>
<li>Venue capacity is not in the data (88 waitlisted hint at a limit); I do not size to one.</li></ul></div></div>
<div class=t>Audiences and spend plan (2025 columns are workbook data; spend in Rs thousand, 2025 &rarr; base / stretch; audience size = people identified, as the workbook has no population counts)</div>
<table><tr><th>Audience (campaign)</th><th>Identified</th><th>Attended</th><th>Rs / attendee</th><th>Show-up</th><th>Start &rarr; registered</th><th>Spend plan</th><th>Call</th></tr>{rows}</table></div><div class=ft><span>Growth APM assignment | CampusFest Mumbai | Jainendrajeet Gupta</span><span>slide 1 of 3</span></div></section>"""
ideas = [
 ("1", "Swap the money. Cut Paid Social and Creators to 50% (Rs 76k out) and move it, in order of 2025 cost per attendee, to Referrals, Organic, College Partnerships and Community (each capped at 2x). Stretch adds Rs 26k: Community to its cap, Ambassadors +Rs 22k.", f"+{cb[0]} / +{cs[0]}", "Money-neutral in base (Rs 2.74L). Owners: Arjun, Nisha (cuts), Dev, Meera. Cut in week 1, redeploy in 25% steps across weeks 2-6.", "Raise each channel in 25% tranches; read marginal cost per attendee. KPI: Rs per attendee by channel, opt-out %.", "free"),
 ("2", "Pass-pack at confirmation. Make the brochure, schedule and an 'ask a question' prompt part of confirming. 1,140 of 2,500 confirmed never opened the brochure (70.6% show-up vs 82.4%); 175 who asked a question showed up at 85.7%.", f"+{cb[2+1]} / +{cs[2+1]}", "Rs 10k (design, messaging). Owner: Arjun. Live by week 3.", "50/50 hold-out on about 2,900 confirmed (about 1,450 per arm). KPI: pack open rate (54% now), show-up vs hold-out.", f"{cb[3]*1.0/1.0:.0f}"),
 ("3", "Finish-line rescue. 275 people started registration and stopped (Paid Social 100, Creators 70). Follow up within 24 hours; aim to bring completion from 87% and 83% toward the 94% median.", f"+{cb[1]} / +{cs[1]}", "Rs 6k. Owner: Nisha. Live by week 2.", "Compare completed / started to the 2025 weekly rate. KPI: start-to-registered by channel, opt-outs.", "x"),
 ("4", "Early-bird refresh. 982 confirmed people registered 43+ days out and showed up at 72.7%. A touch at T-14 and T-3 days with the pass-pack, net of the 52% who overlap with idea 2.", f"+{cb[4]} / +{cs[4]}", "Rs 6k. Owner: Dev. Starts 4 weeks before the event.", "Early cohort show-up vs 79.9% (15-28 day registrants). KPI: show-up of early cohort, refresh response.", "x"),
 ("5", "Second-chance desk. 300 registrations never confirmed (183 cancelled, 88 waitlisted, 29 interested). Personal outreach, zero new acquisition cost. Stretch only: no recovery rate exists in the data, and waitlists hint at a capacity limit.", f"+{cb[2]} / +{cs[2]}", "Rs 4k. Owner: Meera. Week 4 onwards, after capacity is confirmed with the venue.", "Recovery rate of the 300 (needs a number first). KPI: recovered confirmations, their show-up.", "x"),
]
def score(i):
    base = {2: cb[3], 3: cb[1], 4: cb[4], 5: cb[2]}[i]; cost = {2: 10, 3: 6, 4: 6, 5: 4}[i]; ev = {2: 1.0, 3: .7, 4: .7, 5: .4}[i]
    return base * ev / (cost / 10)
order = [1, 2, 3, 4, 5]
idrows = ""
for (num, txt, vis, bud, test, _), i in zip(ideas, order):
    sc = "enabler (free)" if i == 1 else ("stretch only" if i == 5 else f"{score(i):.0f}")
    idrows += f"<tr><td>{num}</td><td>{txt}</td><td><b>{vis}</b></td><td>{bud}</td><td>{test}</td><td><b>{sc}</b></td></tr>"
S2 = f"""<section class=sl><div class=hd><h1>Where I place my bets: five ideas, ranked</h1><p>Score = base visitors x evidence grade / Rs 10k of new budget. Contributions are added one at a time, so they sum exactly to base +{n(rb['visitors']-vis25)} and stretch +{n(rs['visitors']-vis25)}</p></div><div class=bd>
<table><tr><th>#</th><th style="width:36%">Idea and why it should work (2025 evidence)</th><th>Visitors base / stretch</th><th>Budget, owner, timeline</th><th>Test design and KPIs</th><th>Score</th></tr>{idrows}</table>
<p class=n style="margin-top:6px"><b>Evidence grade</b> (my own scale): 1.0 = effect visible across 2,000+ people in the 2025 data (ideas 1-2); 0.7 = visible in a subgroup of 275-982 people (3-4); 0.4 = only the size of the pool is known (5). <b>Budget</b>: ideas 2-5 total Rs 26k, the headroom between 2025 spend (Rs 2.74L) and the approved Rs 3.0L; stretch asks for the same Rs 26k again, Rs 3.26L in all.</p>
<div class=t>Deliberately rejected, and why</div><ul class=n>
<li><b>A bigger paid or creator push.</b> Rs 274 and Rs 337 per attendee, 59-60% show-up, 12% and 9% opt-out, against 3-4% on the other five channels.</li>
<li><b>More nurture email.</b> 209 confirmed people who clicked a nurture email showed up at 77.0%, the same as everyone else, and only half of the 1,400 people emailed ever registered.</li>
<li><b>Chasing reach.</b> About {tot.reported_reach/1000:.0f}k of platform reach (non-unique) became 1,925 attributed attendees. Impressions are not attendance.</li>
<li><b>A day-2 return campaign.</b> 725 of the 1,430 day-1 visitors came back on day 2, but the target counts unique people, so a second visit adds nothing.</li></ul>
<p class=n><b>Sequence and dependencies.</b> Idea 1 first, because it funds the rest and its cuts are reversible. Ideas 3 and 2 in parallel from weeks 2-3 (different funnel steps, no overlap). Idea 4 after 2, since both touch show-up and share a pack; its figure already removes the 52% overlap. Idea 5 last and only after the venue confirms capacity.</p></div><div class=ft><span>Growth APM assignment | CampusFest Mumbai | Jainendrajeet Gupta</span><span>slide 2 of 3</span></div></section>"""
S3 = f"""<section class=sl><div class=hd><h1>How I will know what is working, and change course in time</h1><p>Every threshold comes from a 2025 benchmark in the workbook. Reviewed each Monday; scale, change or stop decisions within 48 hours</p></div><div class=bd>
<table><tr><th>Idea</th><th>Critical variable and biggest risk</th><th>Early signal (weeks 1-3)</th><th>Scale if</th><th>Change if</th><th>Stop if</th><th>Action when it moves</th></tr>
<tr><td><b>1 Swap the money</b></td><td>Cost of the next attendee in boosted channels. Risk: saturation (the m = 0.6 assumption).</td><td>First +25% tranche: cost per attendee no worse than 2025 average / 0.6 (College Rs 134, Referrals Rs 115)</td><td>Added rupees stay under Rs 140 per attendee: release the next 25%</td><td>Rs 140-274: hold spend, test a second audience</td><td>Added rupees cost more than Rs 274, the price of the Paid Social we cut</td><td>Move the tranche back to the best channel; never above +100%</td></tr>
<tr><td><b>2 Pass-pack</b></td><td>Show-up of treated vs hold-out. Risk: the 11.7-pt gap is correlation, not cause.</td><td>Pack open rate from 54% (2025 brochure rate) to at least 75% by week 3</td><td>Treated show-up at least 4 pts above hold-out (77% base)</td><td>+1 to +4 pts: change the pack, keep the test</td><td>Zero or negative difference at T-0 with about 1,450 per arm</td><td>Scale: ship to all confirmed. Stop: drop it and keep the cost</td></tr>
<tr><td><b>3 Finish-line rescue</b></td><td>Start-to-registered in Paid Social and Creators. Risk: late follow-up annoys people.</td><td>Completion rate weekly vs 2025: 87% and 83%</td><td>Completion at least 91% by week 5 (half the gap to the 94% median)</td><td>87-91%: tighten the 24-hour window</td><td>Below 87% after 3 weeks, or opt-outs above 8%</td><td>Extend the follow-up to all channels, or end it</td></tr>
<tr><td><b>4 Early-bird refresh</b></td><td>Show-up of 43+ day registrants. Risk: overlap with idea 2 hides its effect.</td><td>Refresh response rate (no 2025 benchmark; set from week 1)</td><td>Early cohort show-up at least 78% (from 72.7%)</td><td>74-78%: add one more touch</td><td>Below 74% at T-0</td><td>Fold into the pass-pack if idea 2 already explains it</td></tr>
<tr><td><b>5 Second-chance desk</b></td><td>Recovery rate of the 300. Risk: no capacity left; no benchmark.</td><td>Venue capacity confirmed in writing before any outreach</td><td>At least 20% of the pool recovered and capacity free</td><td>10-20%: narrow to the 88 waitlisted</td><td>Below 10% after 2 weeks, or capacity reached</td><td>Release stretch budget only if scaled</td></tr></table>
<div class=t>Dashboard and AI analyst in the loop (working product: campusfest-growth-center-raj24wc-6209.vercel.app)</div><ul class=n>
<li>The Growth Center reads the full 2025 workbook from Supabase (3,685 people, 11,650 engagement records, 3,370 check-ins) and applies these rules: each campaign is called Scale, Hold or Fix against blended cost per attendee; the weakest funnel step is named.</li>
<li>Adding spend, check-ins or status changes updates the funnel, targets vs actuals, campaign calls, the plan and the analyst's answers; experiment readings, actions and owners are saved in the database and drive a scale, change or stop verdict.</li>
<li>The AI analyst queries live data through tools, shows its arithmetic, separates evidence from assumption, proposes tasks only after a click to confirm, and says plainly when the data cannot answer (revenue, demographics, venue capacity, causal uplift).</li>
<li><b>Cause and effect guardrail:</b> 2025 attribution records the first source, not causal uplift. No budget moves on a scale decision without a hold-out or a week-over-week marginal-cost check.</li></ul></div><div class=ft><span>Growth APM assignment | CampusFest Mumbai | Jainendrajeet Gupta</span><span>slide 3 of 3</span></div></section>"""
open(f"{B}/deck/deck.html", "w").write(f"<!doctype html><html><head><meta charset=utf-8><title>Growth Strategy - Jainendrajeet Gupta</title><style>{CSS}</style></head><body>{S1}{S2}{S3}</body></html>")
print("deck.html written", V, cb, cs, sens, "ident", round(ib), round(is_))
