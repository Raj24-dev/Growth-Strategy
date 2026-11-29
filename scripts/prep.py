"""Export the CampusFest 2025 attendee workbook to compact JSON (cleaned per the workbook's own Read me)
and compute the 2026 plan model. Usage: python3 -I prep.py <xlsx> <outdir>"""
import sys, json, math
import pandas as pd

xlsx, out = sys.argv[1], sys.argv[2]
x = pd.ExcelFile(xlsx)
g = lambda s: x.parse(s).drop_duplicates()          # rule: dedupe exact repeats from import retries
iso = lambda s: s.dt.strftime("%Y-%m-%dT%H:%M:%S")

camp = x.parse("Campaigns"); tg = x.parse("Targets")
dm = g("Daily Marketing"); ppl = g("People"); ie = g("Interest and Engagement")
reg = g("Registrations"); rh = g("Registration History"); ci = g("Check-ins")

def dump(name, df, cols):
    rows = []
    for r in df[cols].itertuples(index=False):
        rows.append([None if (isinstance(v, float) and math.isnan(v)) or v is pd.NaT else (v.item() if hasattr(v, "item") else v) for v in r])
    json.dump({"cols": cols, "rows": rows}, open(f"{out}/{name}.json", "w"), separators=(",", ":"))
    print(name, len(rows))

campd = camp.assign(planned_start_at=iso(camp.planned_start_at), planned_end_at=iso(camp.planned_end_at))
dump("campaigns", campd, ["campaign_id", "campaign_name", "channel", "target_audience", "objective", "owner_name", "planned_start_at", "planned_end_at"])
dump("targets", tg.assign(effective_at=iso(tg.effective_at)), ["effective_at", "identified_external_people_goal", "registration_goal", "unique_external_visitors_goal", "marketing_budget_inr", "target_version"])
dump("daily_marketing", dm.assign(activity_date=iso(dm.activity_date)), ["activity_id", "campaign_id", "activity_date", "impressions", "clicks", "reported_reach", "landing_page_sessions", "registration_starts", "marketing_spend_inr"])
dump("people", ppl.assign(first_seen_at=iso(ppl.first_seen_at)), ["person_id", "person_type", "first_touch_source", "first_campaign_id", "first_seen_at"])
dump("interactions", ie.assign(occurred_at=iso(ie.occurred_at)), ["interaction_id", "person_id", "campaign_id", "event_type", "occurred_at"])
dump("registrations", reg.assign(registered_at=iso(reg.registered_at)), ["registration_id", "person_id", "campaign_id", "registered_at"])
dump("registration_history", rh.assign(effective_at=iso(rh.effective_at)), ["history_id", "registration_id", "status", "effective_at"])
dump("checkins", ci.assign(occurred_at=iso(ci.occurred_at)), ["event_id", "person_id", "registration_id", "campaign_id", "result", "verification", "source", "occurred_at"])

# ---------- analysis for the 2026 plan (all inputs from the workbook) ----------
ext = ppl[ppl.person_type == "external"]
latest = rh.sort_values("effective_at").groupby("registration_id").tail(1)
regx = reg[reg.person_id.isin(ext.person_id)].merge(latest[["registration_id", "status"]], on="registration_id")
adm = ci[(ci.result == "admitted") & (ci.verification == "verified") & ci.person_id.isin(ext.person_id)]
att = set(adm.person_id)
regx["att"] = regx.person_id.isin(att)
names = camp.set_index("campaign_id").campaign_name.to_dict()
ident = ext[ext.first_touch_source == "campaign"].groupby("first_campaign_id").person_id.nunique()
conf = regx[regx.status == "confirmed"]
spend = dm.groupby("campaign_id").marketing_spend_inr.sum()
st = pd.DataFrame({"name": pd.Series(names), "spend": spend, "ident": ident,
                   "reg": regx.groupby("campaign_id").person_id.nunique(),
                   "conf": conf.groupby("campaign_id").person_id.nunique(),
                   "att": adm[adm.campaign_id.notna()].groupby("campaign_id").person_id.nunique()})
st["cpa"] = st.spend / st.att
walk = int(adm[adm.campaign_id.isna()].person_id.nunique())

sig = ie.pivot_table(index="person_id", columns="event_type", values="interaction_id", aggfunc="count", fill_value=0)
cf = conf.merge(sig, left_on="person_id", right_index=True, how="left").fillna(0)
cf["brochure"] = cf.brochure_download > 0
cf["lead"] = (pd.Timestamp("2025-04-12 10:00") - cf.registered_at).dt.days
cf["early"] = cf.lead >= 43
reg_pool = {"cancelled": int((latest.merge(regx[["registration_id"]]).status == "cancelled").sum())}
pool = regx.status.value_counts().to_dict()
starters = set(ie[ie.event_type == "registration_start"].person_id)
idn = ext[ext.first_touch_source == "campaign"][["person_id", "first_campaign_id"]]
idn = idn.assign(started=idn.person_id.isin(starters), registered=idn.person_id.isin(regx.person_id))
start_stats = idn.groupby("first_campaign_id").apply(lambda d: pd.Series({"started": int(d.started.sum()), "started_registered": int((d.started & d.registered).sum())}), include_groups=False)

sh_b, sh_nb = cf[cf.brochure].att.mean(), cf[~cf.brochure].att.mean()
sh_early, sh_mid = cf[cf.early].att.mean(), cf[(cf.lead >= 15) & (cf.lead <= 28)].att.mean()
p_nb, p_early = (~cf.brochure).mean(), cf.early.mean()
ov = float(((~cf.brochure) & cf.early).sum() / cf.early.sum())   # share of early registrants who are also non-downloaders
facts = dict(
    walkins=walk, total_visitors=int(len(att & set(ext.person_id))),
    confirmed=int(len(conf)), show_all=float(cf.att.mean()),
    show_brochure=float(sh_b), show_no_brochure=float(sh_nb), n_no_brochure=int((~cf.brochure).sum()),
    show_early=float(sh_early), show_mid=float(sh_mid), n_early=int(cf.early.sum()),
    p_nb=float(p_nb), p_early=float(p_early), overlap_early_in_nb=ov,
    pool=pool, abandoned_starts=int(idn.started.sum() - (idn.started & idn.registered).sum()),
    never_started=int((~idn.started).sum()), identified=int(len(idn)),
    day1=int(adm[adm.occurred_at.dt.date == pd.Timestamp("2025-04-12").date()].person_id.nunique()),
    day2=int(adm[adm.occurred_at.dt.date == pd.Timestamp("2025-04-13").date()].person_id.nunique()),
    both_days=int((adm.assign(d=adm.occurred_at.dt.date).groupby("person_id").d.nunique() > 1).sum()),
    optout_people=int(ie[ie.event_type == "opted_out"].person_id.nunique()),
)
json.dump({"facts": facts, "stats": st.reset_index().rename(columns={"index": "id"}).to_dict("records"),
           "start_stats": start_stats.reset_index().to_dict("records")}, open(f"{out}/analysis.json", "w"), indent=1, default=float)
print(json.dumps(facts, indent=1, default=float)); print(st.round(1)); print(start_stats)
