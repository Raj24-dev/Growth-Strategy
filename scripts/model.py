"""2026 plan model. Every input comes from the CampusFest 2025 workbook (analysis.json) except ONE assumption: m,
the share of a channel's average efficiency kept by each added/removed rupee (default 0.6). Usage: python3 -I model.py <analysis.json>"""
import json, sys
A = json.load(open(sys.argv[1])); F = A["facts"]
ST = {r["id"]: r for r in A["stats"]}
SS = {r["first_campaign_id"]: r for r in A["start_stats"]}
IDS = ["C01", "C02", "C03", "C04", "C05", "C06", "C07"]
COMP = {c: SS[c]["started_registered"] / SS[c]["started"] for c in IDS}      # started -> registered
MED = sorted(COMP.values())[3]                                                # cross-channel median (94.3%)
GAP_NB = F["show_brochure"] - F["show_no_brochure"]                           # 11.75 pts
GAP_EARLY = F["show_mid"] - F["show_early"]                                   # 7.23 pts

def alloc(total_k):
    """Rule: Paid Social and Creators cut to 50% of 2025; freed money + any headroom fills channels in order of lowest 2025
    cost per attendee, each capped at +100% of its 2025 spend."""
    S = {c: ST[c]["spend"] for c in IDS}; P = dict(S)
    P["C02"] = S["C02"] * 0.5; P["C03"] = S["C03"] * 0.5
    left = total_k - sum(P.values())
    for c in sorted([c for c in IDS if c not in ("C02", "C03")], key=lambda c: ST[c]["cpa"]):
        add = min(left, S[c]); P[c] += add; left -= add
    return P

def run(P, m=0.6, g=0.5, rec=0.0, ideas=(1, 2, 3, 4, 5)):
    out = {"att": 0.0, "conf": 0.0, "reg": 0.0}
    per = {}
    for c in IDS:
        s = ST[c]; r = 1 + m * (P[c] - s["spend"]) / s["spend"] if 1 in ideas else 1.0
        comp2 = COMP[c] + g * max(0, MED - COMP[c]) if 2 in ideas else COMP[c]
        reg = s["reg"] * r * comp2 / COMP[c]
        conf = reg * s["conf"] / s["reg"]
        per[c] = dict(r=r, reg=reg, conf=conf, show=s["att"] / s["conf"])
        out["reg"] += reg
    pool = (F["pool"]["cancelled"] + F["pool"]["waitlisted"] + F["pool"]["interested"]) * out["reg"] / sum(ST[c]["reg"] for c in IDS)
    extra_conf = pool * rec if 3 in ideas else 0.0
    tot_conf = sum(p["conf"] for p in per.values())
    att_base = sum(p["conf"] * p["show"] for p in per.values()) + extra_conf * (F["confirmed"] and 1) * F["show_all"]
    tot_conf += extra_conf
    dpts = 0.0
    if 4 in ideas: dpts += g * GAP_NB * F["p_nb"]
    if 5 in ideas: dpts += g * GAP_EARLY * F["p_early"] * (1 - F["overlap_early_in_nb"]) if GAP_EARLY * 1 < GAP_NB else g * GAP_EARLY * F["p_early"]
    att = att_base + tot_conf * dpts
    return dict(att=att, conf=tot_conf, reg=out["reg"], visitors=att + F["walkins"], per=per, dpts=dpts, extra_conf=extra_conf)

if __name__ == "__main__":
    base_P, str_P = alloc(274000), alloc(300000)
    print("alloc base", {k: round(v) for k, v in base_P.items()}, sum(base_P.values()))
    print("alloc stretch", {k: round(v) for k, v in str_P.items()}, sum(str_P.values()))
    print("2025 attributed", sum(ST[c]["att"] for c in IDS), "visitors", sum(ST[c]["att"] for c in IDS) + F["walkins"])
    for label, P, g, rec in (("BASE", base_P, 0.5, 0.0), ("STRETCH", str_P, 1.0, 0.20)):
        prev = sum(ST[c]["att"] for c in IDS) + F["walkins"]; print("=====", label)
        for k in range(0, 6):
            res = run(P, g=g, rec=rec, ideas=tuple(range(1, k + 1)))
            print(f" ideas 1..{k}: visitors {res['visitors']:.0f}  (+{res['visitors'] - prev:.0f})  conf {res['conf']:.0f} reg {res['reg']:.0f}")
            prev = res["visitors"]
        res = run(P, g=g, rec=rec)
        print(" per-channel attended:", {c: round(res["per"][c]["conf"] * res["per"][c]["show"]) for c in IDS}, " dpts", round(res["dpts"], 4))
    print("sensitivity (visitors)  m=0.4 / 0.6 / 0.8")
    for label, P, g, rec in (("base", base_P, 0.5, 0.0), ("stretch", str_P, 1.0, 0.20)):
        print(" ", label, [round(run(P, m=m, g=g, rec=rec)["visitors"]) for m in (0.4, 0.6, 0.8)], " swap-only:", [round(run(P, m=m, g=g, rec=rec, ideas=(1,))["visitors"]) for m in (0.4, 0.6, 0.8)])
    print("COMP", {k: round(v, 3) for k, v in COMP.items()}, "median", round(MED, 3), "GAP_NB", round(GAP_NB, 4), "GAP_EARLY", round(GAP_EARLY, 4))
