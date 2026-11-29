import sys, json, importlib.util, pandas as pd
B = sys.argv[1]
sys.argv = ["model.py", f"{B}/data/analysis.json"]
import os
spec = importlib.util.spec_from_file_location("model", os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.py")); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
F, ST, IDS = M.F, M.ST, M.IDS
dm = pd.DataFrame(**{"columns": json.load(open(f"{B}/data/daily_marketing.json"))["cols"], "data": json.load(open(f"{B}/data/daily_marketing.json"))["rows"]})
camp = json.load(open(f"{B}/data/campaigns.json")); AUD = {r[0]: r[3] for r in camp["rows"]}
tot = dm[["impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts"]].sum()
OPS = 26000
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
tb, ts = 300000, 326000
cpa_b, cpa_s = tb / (rb["visitors"] - 125), ts / (rs["visitors"] - 125)
CSS = """
*{box-sizing:border-box;margin:0}@page{size:1456px 816px;margin:0}body{font:13px/1.34 'Inter','Segoe UI',Helvetica,Arial,sans-serif;color:#17212b;background:#fff}
.sl{width:1456px;height:816px;position:relative;overflow:hidden;page-break-after:always;background:#fff}
.hd{background:#0f2a30;color:#fff;padding:20px 46px 14px;border-bottom:5px solid #19b394}.hd h1{font-size:34px;letter-spacing:-.4px}.hd p{color:#a9c4c9;margin-top:4px;font-size:14.5px}
.bd{padding:12px 46px}.ft{position:absolute;bottom:12px;left:46px;right:46px;color:#7a8b90;font-size:11.5px;display:flex;justify-content:space-between}
table{border-collapse:collapse;width:100%}th{background:#0f2a30;color:#fff;text-align:left;font-weight:600;padding:6px 8px;font-size:12px}td{padding:3px 8px;border-bottom:1px solid #e3ebed;vertical-align:top}tr:nth-child(even) td{background:#f5f9f9}
.s{color:#5f7378;font-size:11px}.t{font-weight:700;font-size:14.5px;margin:7px 0 4px}.k{display:flex;gap:12px;margin:8px 0 6px}.k div{flex:1;border:1px solid #d5e3e5;border-radius:8px;padding:5px 10px;background:#f5f9f9}.k b{display:inline-block;font-size:25px;letter-spacing:-.5px;margin-right:8px}.k .g{background:#19b394;border-color:#19b394;color:#04201b}.k .g span{color:#04201b}
.k span{font-size:11.5px;color:#506369}.k span:first-child{margin-right:6px}.two{display:grid;grid-template-columns:1.12fr 1fr;gap:22px}.n{font-size:11.8px;color:#2a3a40}.n li{margin:2px 0 2px 16px}.bar{display:inline-block;height:9px;background:#19b394;border-radius:2px;vertical-align:middle}.red{color:#b3361f;font-weight:700}.grn{color:#0a7a62;font-weight:700}
"""

CALL = {"C01": "Keep; add Rs 22k only in stretch", "C02": "Cut to half", "C03": "Cut to half", "C04": "Double", "C05": "Double", "C06": "Double", "C07": "Raise to 1.75x (double in stretch)"}
SHORT = {"C01": "peers who hear about it from ambassadors", "C02": "students who see paid social", "C03": "followers of creator content", "C04": "college clubs and groups", "C05": "friends invited by interested students", "C06": "people searching for event information", "C07": "student interest and community groups"}
rows = ""
for c in IDS:
    s = ST[c]; comp = M.COMP[c]
    rows += f"<tr><td><b>{s['name']}</b> <span class=s>&middot; {SHORT[c]}</span></td><td>{s['ident']}</td><td>{s['att']}</td><td>Rs {s['cpa']:.0f}</td><td>{s['att']/s['conf']*100:.0f}%</td><td>{comp*100:.0f}%</td><td>{s['spend']/1000:.0f} &rarr; {base_P[c]/1000:g} / {str_P[c]/1000:g}</td><td>{CALL[c]}</td></tr>"
gain = {1: (cb[0], cs[0]), 2: (cb[3], cs[3]), 3: (cb[1], cs[1]), 4: (cb[4], cs[4]), 5: (cb[2], cs[2])}
cost = {2: 10, 3: 6, 4: 6, 5: 4}
grade = {2: 1.0, 3: 0.7, 4: 0.7, 5: 0.4}
score = {i: gain[i][0] * grade[i] / (cost[i] / 10) for i in cost}
json.dump(dict(base=V["vb"], stretch=V["vs"], gains=gain, sens=sens, ident_base=ib, ident_stretch=is_), open(f"{B}/data/deck_numbers.json", "w"), indent=1, default=float)

S1 = f"""<section class=sl><div class=hd><h1>How high can I aim? About {n(round(rs['visitors'],-1))} visitors, with {n(round(rb['visitors'],-1))} as the base case</h1><p>Challenge A: Attendee Growth &nbsp;|&nbsp; CampusFest, Mumbai &nbsp;|&nbsp; Jainendrajeet Gupta</p></div><div class=bd>
<p class=n>I picked Mumbai because the cheapest channels in 2025 all work through campus and peer networks (Referrals Rs 69 per attendee, College Partnerships Rs 81, Community Groups Rs 97, Ambassadors Rs 108), and a dense city should help them grow. The dataset has no city field, so this is my judgement and not something the data shows.</p>
<div class=k><div><span>2025 actual</span><b>{n(vis25)}</b><span>unique visitors, against a goal of 2,200 (93%)</span></div><div><span>Base case 2026</span><b>{n(rb['visitors'])}</b><span>up {n(rb['visitors']-vis25)} (+{(rb['visitors']/vis25-1)*100:.0f}%), Rs 3.0L, Rs {cpa_b:.0f} per attendee</span></div><div class=g><span>Stretch 2026</span><b>{n(rs['visitors'])}</b><span>up {n(rs['visitors']-vis25)} (+{(rs['visitors']/vis25-1)*100:.0f}%), Rs 3.26L, Rs {cpa_s:.0f} per attendee</span></div></div>
<div class=two><div><div class=t>The funnel (campaign-attributed, walk-ins added at the end)</div><table><tr><th>Stage</th><th>2025 actual</th><th>Base</th><th>Stretch</th><th>How I got there</th></tr>
<tr><td>Identified people</td><td>3,500</td><td>{n(ib)}</td><td>{n(is_)}</td><td>2025 count scaled by each channel's spend change</td></tr>
<tr><td>Registered</td><td>2,800</td><td>{n(rb['reg'])}</td><td>{n(rs['reg'])}</td><td>plus follow-up of abandoned sign-ups</td></tr>
<tr><td>Confirmed</td><td>2,500</td><td>{n(rb['conf'])}</td><td>{n(rs['conf'])}</td><td>2025 confirm rate; stretch adds people won back</td></tr>
<tr><td>Attended (verified)</td><td>{n(att25)}</td><td>{n(rb['att'])}</td><td>{n(rs['att'])}</td><td>2025 show-up plus the two show-up fixes</td></tr>
<tr><td>Walk-ins</td><td>125</td><td>125</td><td>125</td><td>no campaign in the data, so held flat</td></tr>
<tr><td><b>Unique visitors</b></td><td><b>{n(vis25)}</b></td><td><b>{n(rb['visitors'])}</b></td><td><b>{n(rs['visitors'])}</b></td><td>if extra spend works 40% to 80% as well as average: base {n(sens['base'][0])} to {n(sens['base'][2])}, stretch {n(sens['str'][0])} to {n(sens['str'][2])}</td></tr></table>
<p class=s style="margin-top:4px">Reach, clicks and sessions are platform counts, not unique people, so I only use them for diagnosis. In 2025 they were {k(tot.reported_reach)}k reach, {k(tot.clicks)}k clicks, {k(tot.landing_page_sessions)}k landing sessions and {k(tot.registration_starts)}k registration starts.</p></div>
<div><div class=t>Why I believe it</div><ul class=n>
<li>Paid Social and Creators took 55% of the spend and brought 27% of the attendees. They cost Rs 274 and Rs 337 per attendee, and only 59% to 60% of their confirmed people showed up, against 81% to 92% elsewhere.</li>
<li>1,140 of the 2,500 confirmed people never opened the brochure and showed up at 70.6%, against 82.4% for those who did. People who registered 43 or more days ahead showed up at 72.7%, against 79.9% for 15 to 28 days ahead.</li>
<li>275 people started registering and stopped. Paid Social and Creators finish 87% and 83% of their starts, and the middle channel finishes 94%.</li>
<li>300 registrations never got confirmed: 183 cancelled, 88 waitlisted and 29 still only interested.</li></ul>
<div class=t>What I had to assume</div><ul class=n>
<li>Each extra rupee in a channel works 60% as well as that channel's 2025 average. The data has no spend tests, so I show the range above, and no channel goes past double its 2025 spend.</li>
<li>The base case closes half of each gap above and the stretch case closes all of it. The stretch case also wins back 20% of the 300 unconfirmed people. These gaps are patterns and not proven causes, which is why slide 3 tests them.</li>
<li>The data has no venue capacity. The 88 waitlisted people suggest there may be a limit, so I have not planned past one.</li></ul></div></div>
<div class=t>Audiences and spend plan</div><p class=s style="margin-bottom:3px">2025 columns come from the workbook, spend is in Rs thousand (2025, then base and stretch), and audience size is the people identified because the workbook has no population counts.</p>
<table><tr><th>Audience (campaign)</th><th>Identified</th><th>Attended</th><th>Rs per attendee</th><th>Show-up</th><th>Start to registered</th><th>Spend plan</th><th>What I would do</th></tr>{rows}</table></div><div class=ft><span>Growth APM assignment | CampusFest Mumbai | Jainendrajeet Gupta</span><span>slide 1 of 3</span></div></section>"""

ideas = [
 (1, "Move budget to cheaper channels", "Cut Paid Social and Creators to half (Rs 76k) and move it to Referrals, Organic Search, College Partnerships and Community Groups, cheapest first and never past double. The stretch case adds Rs 26k for Community Groups and Ambassadors.", "No extra cost in the base case. Arjun and Nisha make the cuts in week 1, then Dev and Meera add money in 25% steps over weeks 2 to 6.", "Add to a channel in 25% steps and watch what each new attendee costs. Track cost per attendee by channel and opt-outs.", "pays for the rest"),
 (2, "Brochure at confirmation", "Send the brochure, the schedule and a link to ask a question when someone confirms. 1,140 of 2,500 confirmed people never opened the brochure and showed up at 70.6%, against 82.4% for the rest. The 175 people who asked a question showed up at 85.7%.", "Rs 10k for design and messages. Arjun, live by week 3.", "Split about 2,900 confirmed people 50/50 and compare show-up on the day. Track how many open it (54% now) and show-up against the control group.", f"{score[2]:.0f}"),
 (3, "Follow up on abandoned sign-ups", "275 people started registering and stopped, 100 from Paid Social and 70 from Creators. Reach out within 24 hours and aim to lift their completion from 87% and 83% toward the 94% median.", "Rs 6k. Nisha, live by week 2.", "Compare the share who finish with the 2025 weekly rate. Track finish rate by channel and opt-outs.", f"{score[3]:.0f}"),
 (4, "Reminder for early registrants", "982 confirmed people registered 43 or more days ahead and showed up at 72.7%. Remind them 14 days and 3 days before the event and include the brochure. The gain leaves out the 52% who also skipped the brochure, so it is not counted twice.", "Rs 6k. Dev, starting 4 weeks before the event.", "Compare their show-up with the 79.9% of people who registered 15 to 28 days ahead.", f"{score[4]:.0f}"),
 (5, "Win back cancelled and waitlisted people", "300 registrations never got confirmed: 183 cancelled, 88 waitlisted and 29 interested. A personal message costs almost nothing. This is stretch only, because the data has no win-back rate and the waitlist suggests the venue may be near its limit.", "Rs 4k. Meera, from week 4 and only once the venue confirms its capacity.", "Track how many of the 300 come back and whether they show up.", "stretch only"),
]
idrows = "".join(f"<tr><td>{i}</td><td><b>{name}.</b> {txt}</td><td>+{gain[i][0]} / +{gain[i][1]}</td><td>{bud}</td><td>{test}</td><td>{sc}</td></tr>" for i, name, txt, bud, test, sc in ideas)
S2 = f"""<section class=sl><div class=hd><h1>Where I would put my money: five ideas, ranked</h1><p>Ranked by visitors added per Rs 10k of new budget, weighted by how solid the 2025 evidence is. Gains are added one idea at a time and sum to +{n(rb['visitors']-vis25)} (base) and +{n(rs['visitors']-vis25)} (stretch).</p></div><div class=bd>
<table><tr><th>#</th><th style="width:38%">The idea and why it should work</th><th>Visitors gained, base / stretch</th><th>Budget, owner and timing</th><th>How I would test it</th><th>Score</th></tr>{idrows}</table>
<p class=n style="margin-top:6px">Evidence weight: 1.0 when the pattern shows across 2,000 or more people (ideas 1 and 2), 0.7 for a group of 275 to 982 people (ideas 3 and 4), 0.4 when only the size of the group is known (idea 5). Ideas 2 to 5 cost Rs 26k in total, the gap between 2025 spend (Rs 2.74L) and the approved Rs 3.0L. The stretch case needs another Rs 26k, Rs 3.26L in all.</p>
<div class=t>What I would not do</div><ul class=n>
<li>Spend more on paid social or creators. They cost Rs 274 and Rs 337 per attendee, and 12% and 9% of their people opted out, against 3% to 4% in the other channels.</li>
<li>Send more nurture emails. The 209 confirmed people who clicked one showed up at 77.0%, the same as everyone else, and only half of the 1,400 people we emailed ever registered.</li>
<li>Buy more reach. About {tot.reported_reach/1000:.0f}k views in 2025 turned into 1,925 attributed attendees.</li>
<li>Run a day 2 campaign. 725 of the 1,430 day 1 visitors came back, but the target counts each person once, so a second visit adds nothing.</li></ul>
<p class=n>I would start with idea 1 because it pays for the rest and can be undone. Ideas 3 and 2 can run side by side from weeks 2 and 3. Idea 4 follows idea 2 because they share the brochure, and idea 5 waits for the venue's answer.</p></div><div class=ft><span>Growth APM assignment | CampusFest Mumbai | Jainendrajeet Gupta</span><span>slide 2 of 3</span></div></section>"""

S3 = f"""<section class=sl><div class=hd><h1>How I will know what is working, and change course in time</h1><p>I would review these every Monday and decide within 48 hours. Wherever the 2025 data has a number to compare against, I used it.</p></div><div class=bd>
<table><tr><th>Idea</th><th>What I watch, and the main risk</th><th>Early sign (weeks 1 to 3)</th><th>Scale when</th><th>Change when</th><th>Stop when</th><th>Then I</th></tr>
<tr><td><b>1 Move budget</b></td><td>The cost of each new attendee in the channels I add to. Risk: the extra money works worse than I assumed.</td><td>After the first 25% step, cost per attendee is no worse than the 2025 average divided by 0.6 (College Rs 134, Referrals Rs 115).</td><td>New attendees cost Rs 140 or less: add the next 25%.</td><td>Between Rs 140 and Rs 274: hold the spend and test another audience.</td><td>Over Rs 274, which is what Paid Social cost us.</td><td>Move the money back to the best channel and never go past double.</td></tr>
<tr><td><b>2 Brochure</b></td><td>Show-up of people who got it, against the control group. Risk: the 11.7 point gap in 2025 is a pattern and may not be a cause.</td><td>The share who open it rises from 54% to at least 75% by week 3.</td><td>Show-up is 4 points or more above the control group.</td><td>1 to 4 points: change the message and keep testing.</td><td>No gain on event day, with about 1,450 people in each group.</td><td>Roll it out to everyone, or drop it and save the cost.</td></tr>
<tr><td><b>3 Abandoned sign-ups</b></td><td>The share of Paid Social and Creator starts that finish. Risk: follow-ups annoy people.</td><td>Weekly finish rate against 87% and 83% in 2025.</td><td>At least 91% by week 5, which is half the gap to the 94% median.</td><td>87% to 91%: tighten the 24-hour window.</td><td>Still 87% or lower after 3 weeks, or opt-outs above 8%.</td><td>Extend it to all channels, or end it.</td></tr>
<tr><td><b>4 Early reminder</b></td><td>Show-up of people who registered 43 or more days ahead. Risk: hard to separate from the brochure.</td><td>How many respond to the reminder. There is no 2025 number, so I set the baseline in week 1.</td><td>At least 78%, up from 72.7%.</td><td>74% to 78%: add one more reminder.</td><td>Below 74% on event day.</td><td>Fold it into the brochure if that already explains the gain.</td></tr>
<tr><td><b>5 Win back</b></td><td>How many of the 300 come back. Risk: no room at the venue, and no 2025 rate to compare with.</td><td>The venue confirms capacity in writing before I contact anyone.</td><td>At least 20% come back and there is room.</td><td>10% to 20%: focus on the 88 waitlisted.</td><td>Under 10% after 2 weeks, or the venue is full.</td><td>Release the stretch budget only if it works.</td></tr></table>
<div class=t>How the dashboard and the AI analyst fit in (working product: campusfest-growth-center-raj24wc-6209.vercel.app)</div><ul class=n>
<li>The Growth Center reads the full 2025 workbook from Supabase: 3,685 people, 11,650 engagement records and 3,370 check-ins. It marks each campaign Scale, Hold or Fix against the blended cost per attendee and names its weakest funnel step.</li>
<li>When someone adds spend, a check-in or a status change, the funnel, the targets, the campaign calls, the plan and the analyst's answers all update. Experiment readings, actions and owners are saved in the database, and each reading shows Scale, Change or Stop.</li>
<li>The AI analyst looks up live data, shows its arithmetic, keeps facts and assumptions apart, proposes tasks only after a click to confirm, and says so when the data cannot answer, for example ticket revenue, demographics or venue capacity.</li>
<li>One caution: 2025 attribution records where a person first came from, which does not prove the channel caused the visit. I would not move money on a scale decision without a control group or a week-over-week check on cost.</li></ul></div><div class=ft><span>Growth APM assignment | CampusFest Mumbai | Jainendrajeet Gupta</span><span>slide 3 of 3</span></div></section>"""
open(f"{B}/deck/deck.html", "w").write(f"<!doctype html><html><head><meta charset=utf-8><title>Growth Strategy | Jainendrajeet Gupta</title><style>{CSS}</style></head><body>{S1}{S2}{S3}</body></html>")
print("deck.html written", V, cb, cs, sens)
