/* Shared analytics + 2026 plan model (browser and serverless). Inputs are Supabase view rows; nothing is hardcoded from the workbook.
   One unsourced parameter: m (share of a channel's average efficiency kept by each added rupee). */
(function (root, factory) { if (typeof module === 'object' && module.exports) module.exports = factory(); else root.CFModel = factory(); })(this, function () {
  const sum = (a, f) => a.reduce((x, r) => x + f(r), 0), div = (a, b) => (b ? a / b : 0);

  // Per-campaign diagnosis from cf_v_funnel rows. Rule: Scale = cost/attendee <= 0.85x blended and show-up >= 80%; Fix = > 1.5x blended; else Hold.
  function diagnose(rows) {
    const T = { spend: sum(rows, r => +r.spend), identified: sum(rows, r => r.identified), started: sum(rows, r => r.started), registered: sum(rows, r => r.registered), confirmed: sum(rows, r => r.confirmed), attended: sum(rows, r => r.attended), opted_out: sum(rows, r => r.opted_out) };
    T.cpa = div(T.spend, T.attended); T.idreg = div(T.registered, T.identified); T.regconf = div(T.confirmed, T.registered); T.show = div(T.attended, T.confirmed);
    const R = rows.map(r => {
      const o = { ...r, spend: +r.spend };
      o.cpa = div(o.spend, o.attended); o.idreg = div(o.registered, o.identified); o.startreg = div(o.registered, o.started); o.regconf = div(o.confirmed, o.registered); o.show = div(o.attended, o.confirmed); o.opt = div(o.opted_out, o.identified);
      o.spendShare = div(o.spend, T.spend); o.attShare = div(o.attended, T.attended); o.ratio = div(o.cpa, T.cpa);
      o.verdict = o.attended === 0 ? 'nodata' : (o.ratio <= 0.85 && o.show >= 0.8 ? 'scale' : (o.ratio > 1.5 ? 'fix' : 'hold'));
      const steps = [['identified to registered', div(o.idreg, T.idreg)], ['registered to confirmed', div(o.regconf, T.regconf)], ['confirmed to attended', div(o.show, T.show)]].sort((a, b) => a[1] - b[1])[0];
      o.weakest = steps[1] < 0.9 ? `${steps[0]} (${Math.round(steps[1] * 100)}% of blended rate)` : 'none vs blended';
      return o;
    });
    return { R, T };
  }

  // Cohort facts from cf_v_show_cohorts + status pool + overview.
  function facts(cohorts, pool, overview) {
    const conf = sum(cohorts, r => r.confirmed), att = sum(cohorts, r => r.attended);
    const rate = a => div(sum(a, r => r.attended), sum(a, r => r.confirmed));
    const nb = cohorts.filter(r => !r.brochure), br = cohorts.filter(r => r.brochure), early = cohorts.filter(r => r.lead_bucket === '43+'), mid = cohorts.filter(r => r.lead_bucket === '15-28');
    const p = s => (pool.find(x => x.status === s) || { n: 0 }).n;
    return { walkins: overview.walk_ins, confirmed: conf, show_all: div(att, conf), show_brochure: rate(br), show_no_brochure: rate(nb), show_early: rate(early), show_mid: rate(mid),
      p_nb: div(sum(nb, r => r.confirmed), conf), p_early: div(sum(early, r => r.confirmed), conf), overlap: div(sum(early.filter(r => !r.brochure), r => r.confirmed), sum(early, r => r.confirmed)),
      pool: p('cancelled') + p('waitlisted') + p('interested'), pool_parts: { cancelled: p('cancelled'), waitlisted: p('waitlisted'), interested: p('interested') } };
  }

  // 2026 projection. rows = cf_v_funnel rows; P = {campaign_id: planned spend}; o = {m, g (gap closed), rec (second-chance recovery), ideas}.
  function run(rows, F, P, o) {
    const { m = 0.6, g = 0.5, rec = 0, ideas = [1, 2, 3, 4, 5] } = o || {}; const has = k => ideas.includes(k);
    const act = rows.filter(r => r.started > 0 && r.registered > 0 && r.attended > 0);
    const comp = Object.fromEntries(act.map(r => [r.campaign_id, Math.min(1, r.registered / r.started)]));
    const sorted = Object.values(comp).sort((a, b) => a - b), med = sorted[Math.floor(sorted.length / 2)] || 0;
    const gapNB = F.show_brochure - F.show_no_brochure, gapEarly = F.show_mid - F.show_early;
    let regT = 0, regBase = 0, identT = 0, per = {};
    for (const r of act) {
      const sp = +r.spend, plan = P[r.campaign_id] ?? sp;
      const f = has(1) && sp > 0 ? 1 + m * (plan - sp) / sp : 1;
      const comp2 = has(2) ? comp[r.campaign_id] + g * Math.max(0, med - comp[r.campaign_id]) : comp[r.campaign_id];
      const reg = r.registered * Math.max(0, f) * comp2 / comp[r.campaign_id], conf = reg * r.confirmed / r.registered;
      per[r.campaign_id] = { name: r.campaign_name, factor: f, reg, conf, show: r.attended / r.confirmed, ident: r.identified * Math.max(0, f), plan, spend2025: sp, att2025: r.attended };
      regT += reg; regBase += r.registered; identT += per[r.campaign_id].ident;
    }
    const extra = has(3) ? F.pool * div(regT, regBase) * rec : 0;
    let attBase = sum(Object.values(per), p => p.conf * p.show) + extra * F.show_all, conf = sum(Object.values(per), p => p.conf) + extra;
    let dpts = 0; if (has(4)) dpts += g * gapNB * F.p_nb; if (has(5)) dpts += g * gapEarly * F.p_early * (gapEarly < gapNB ? 1 - F.overlap : 1);
    const att = attBase + conf * dpts;
    for (const k in per) per[k].att = per[k].conf * (per[k].show + dpts);
    return { attended: att, confirmed: conf, registered: regT, identified: identT, visitors: att + F.walkins, per, dpts, extra, spend: sum(Object.values(per), p => p.plan) };
  }

  // Sequential contribution of each idea (added in order 1..5) so the contributions sum exactly to the total.
  function contributions(rows, F, P, o) {
    let prev = sum(rows, r => r.attended) + F.walkins, out = [];
    for (let k = 1; k <= 5; k++) { const v = run(rows, F, P, { ...o, ideas: [1, 2, 3, 4, 5].slice(0, k) }).visitors; out.push(v - prev); prev = v; }
    return out;
  }

  // Experiment verdict from a reading and thresholds.
  function verdict(e) {
    if (e.reading === null || e.reading === undefined || e.reading === '' || isNaN(+e.reading)) return 'no reading';
    const x = +e.reading, hi = e.higher_is_better;
    if (hi ? x >= +e.scale_at : x <= +e.scale_at) return 'scale';
    if (hi ? x <= +e.stop_at : x >= +e.stop_at) return 'stop';
    return 'change';
  }
  return { diagnose, facts, run, contributions, verdict };
});
