#!/usr/bin/env python3
"""Run the full NQ 3-month ATM put-selling study.

    python run_backtest.py            # use cached data in data/raw (downloads if missing)
    python run_backtest.py --refresh  # re-download all market data first

Outputs: results/*.csv|json (tables), reports/figures/*.png, reports/REPORT.md
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import pandas as pd

from nqput import analysis as A
from nqput import combo
from nqput import catchup, ideas, mix, spx
from nqput.backtest import MarketParams
from nqput.data import download_all, load_market_data
from nqput.volmodel import VolParams

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
RES = ROOT / "results"
PYRAMID = ROOT / "data" / "external" / "nqpyramidingup"   # inputs copied from the pyramid study


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download market data")
    ap.add_argument("--no-report", action="store_true", help="skip charts and markdown report")
    args = ap.parse_args()
    t0 = time.time()
    RES.mkdir(exist_ok=True)

    print("1/9 data")
    download_all(RAW, refresh=args.refresh)
    df = load_market_data(RAW)

    print("2/9 vol model + cycles")
    vp, mp = VolParams(), MarketParams()
    ctx = A.Context(df, vp, mp)
    (RES / "vol_model_fit.json").write_text(json.dumps(ctx.diag, indent=2, default=str))
    # model output only (raw vendor series are not redistributed); weekly to keep the file small
    ivs = ctx.vol[["vxn_src", "ts_ratio", "atm1m", "atm3m"]].rename(columns={"vxn_src": "iv_source"})
    ivs = ivs[ivs.index >= "1986-01-01"]
    ivs[ivs.index.weekday == 4].round(4).to_csv(RES / "implied_vol_weekly_model.csv")

    print("3/9 premium history")
    pt = A.premium_table(ctx)
    pt.to_csv(RES / "premiums_quarterly.csv", index=False)
    A.premium_by_year(pt).to_csv(RES / "premiums_by_year.csv")

    print("4/9 strategy grid")
    grid, runs = A.strategy_grid(ctx)
    grid.round(4).to_csv(RES / "strategy_grid.csv", index=False)
    grid01, _ = A.strategy_grid(ctx, start="2001-03-01")
    grid01.round(4).to_csv(RES / "strategy_grid_2001plus.csv", index=False)
    keep = {
        (A.NAKED.name, A.NO_HEDGE.name, A.FIXED.name), (A.NAKED.name, A.NO_HEDGE.name, A.RECOVER.name),
        (A.STRUCTURES[2].name, A.NO_HEDGE.name, A.RECOVER.name),
    }
    for key, res in runs.items():
        if key in keep:
            slug = "__".join(k.replace(" ", "_").replace("/", "").replace("%", "pct") for k in key)
            res.cycles.to_csv(RES / f"cycles__{slug}.csv", index=False)
    key_eq = {" | ".join(k): r.daily for k, r in runs.items()
              if k[1] == A.NO_HEDGE.name and k[2] in (A.FIXED.name, A.RECOVER.name)
              or (k[0] == A.NAKED.name and k[2] == A.FIXED.name)}
    eq = pd.DataFrame(key_eq)
    eq[eq.index.weekday == 4].round(0).to_csv(RES / "equity_weekly_key_strategies.csv")

    print("5/9 recovery sizing by start year")
    pairs = [(A.NAKED, A.NO_HEDGE, A.FIXED), (A.NAKED, A.NO_HEDGE, A.RECOVER),
             (A.STRUCTURES[2], A.NO_HEDGE, A.FIXED), (A.STRUCTURES[2], A.NO_HEDGE, A.RECOVER),
             (A.STRUCTURES[4], A.NO_HEDGE, A.RECOVER),
             (A.NAKED, A.NO_HEDGE, A.SIZINGS[2]), (A.NAKED, A.NO_HEDGE, A.SIZINGS[6])]
    sy = A.start_year_table(ctx, pairs, range(1987, 2025))
    sy.round(3).to_csv(RES / "start_year_robustness.csv", index=False)

    print("6/9 sensitivity + ladder")
    sens = A.sensitivity(df, vp, mp)
    sens.round(4).to_csv(RES / "sensitivity.csv", index=False)
    lad = A.ladder_table(df, vp, mp)
    lad.round(4).to_csv(RES / "cycle_offsets_ladder.csv", index=False)
    cal, cal_runs = A.calendar_table(df, vp, mp)
    cal.round(4).to_csv(RES / "calendar_robustness.csv", index=False)
    pao = A.premium_after_outcome(pt)
    pao.round(3).to_csv(RES / "premium_after_outcome.csv")

    print("7/9 live snapshot")
    snap = A.live_snapshot(ctx)
    (RES / "live_snapshot.json").write_text(json.dumps(snap, indent=2, default=float))

    print("8/9 start 2008, recover every loss in one quarter ($100k base, USD)")
    camp = A.recovery_campaigns(df, vp, mp)
    camp_fx = A.recovery_campaigns(df, vp, mp, sizing=A.FIXED)
    camp["fixed_summary"] = camp_fx["summary"]
    camp["calendars"] = A.campaigns_by_calendar(df, vp, mp)
    camp["by_year"] = A.campaign_by_year(camp["ledger"])
    camp["ledger"].to_csv(RES / "recovery_2008_ledger.csv", index=False)
    camp["campaigns"].to_csv(RES / "recovery_2008_campaigns.csv", index=False)
    camp["by_year"].to_csv(RES / "recovery_2008_by_year.csv")
    camp["calendars"].to_csv(RES / "recovery_2008_calendars.csv", index=False)
    (RES / "recovery_2008_summary.json").write_text(json.dumps(
        {"recover": camp["summary"], "fixed": camp_fx["summary"]}, indent=2, default=float))
    # same rule with a 10% OTM long put and with delta hedges that start after a 2.5% / 5% fall
    cv = A.campaign_variants(df, vp, mp)
    cv["table"].round(2).to_csv(RES / "recovery_2008_variants.csv", index=False)
    pd.concat([v["recover"]["ledger"].assign(variant=k) for k, v in cv["variants"].items()]).to_csv(
        RES / "recovery_2008_variant_ledgers.csv", index=False)
    pd.concat([v["recover"]["campaigns"].assign(variant=k) for k, v in cv["variants"].items()]).to_csv(
        RES / "recovery_2008_variant_campaigns.csv", index=False)
    cv["robust"] = A.campaign_variant_robustness(df, vp, mp)
    cv["robust"].round(2).to_csv(RES / "recovery_variants_robustness.csv", index=False)
    camp["variants"] = cv
    # inside the -5% hedge kept to expiry: rebound effect, P&L breakdown, recovery vs fixed at equal risk
    h5 = A.hedge_rebound_analysis(df, vp, mp, A.H5_LATCH)
    h5["quarters"].to_csv(RES / "h5_hedge_quarters.csv", index=False)
    h5["summary"].to_csv(RES / "h5_hedge_cases.csv", index=False)
    h5_rec = cv["variants"]["naked_h5_latch"]["recover"]["ledger"]
    h5_fix = cv["variants"]["naked_h5_latch"]["fixed"]["ledger"]
    h5["breakdown_recover"] = A.pnl_breakdown(h5_rec)
    h5["breakdown_fixed"] = A.pnl_breakdown(h5_fix)
    h5["breakdown_recover"].to_csv(RES / "h5_pnl_breakdown_recover.csv")
    h5["breakdown_fixed"].to_csv(RES / "h5_pnl_breakdown_fixed.csv")
    h5["equal_risk"] = A.equal_risk_comparison(df, vp, mp)
    h5["equal_risk"].round(2).to_csv(RES / "h5_equal_risk.csv", index=False)
    h5["calmar"] = A.calmar_by_test(df, vp, mp)
    h5["calmar"].round(4).to_csv(RES / "calmar_by_test.csv", index=False)
    rs = A.reinvest_study(df, vp, mp)
    rs.round(4).to_csv(RES / "reinvest_study.csv", index=False)
    h5["reinvest"] = rs
    imp = A.improvement_study(df, vp, mp)
    imp.round(4).to_csv(RES / "improvement_study.csv", index=False)
    h5["improve"] = A.improvement_summary(imp)
    h5["improve"].round(4).to_csv(RES / "improvement_summary.csv", index=False)
    # only after an up quarter, monthly puts, OTM puts (all with the -5% hedge)
    it = ideas.idea_study(df, vp, mp)
    it.round(4).to_csv(RES / "ideas_study.csv", index=False)
    h5["ideas"] = {"table": it, "summary": ideas.idea_summary(it), "updown": ideas.after_up_down(df, vp, mp)}
    h5["ideas"]["summary"].round(4).to_csv(RES / "ideas_summary.csv", index=False)
    h5["ideas"]["updown"].round(4).to_csv(RES / "ideas_after_up_down.csv", index=False)
    # when to make the catch-up trade: at once, after an up period, after a winning trade
    ct = catchup.catchup_study(df, vp, mp)
    cu = {"table": ct, "summary": catchup.catchup_summary(ct), "robust": catchup.candidate_robustness(df, vp, mp),
          "episode": catchup.crash_episode(df, vp, mp), "skip_episode": catchup.skip_episode(df, vp, mp)}
    ct.round(4).to_csv(RES / "catchup_study.csv", index=False)
    cu["summary"].round(4).to_csv(RES / "catchup_summary.csv", index=False)
    cu["robust"]["start_years"].round(4).to_csv(RES / "catchup_start_years.csv", index=False)
    pd.concat([cu["robust"]["by_start_year"].assign(scenario="Every 2nd start year 1990-2020"),
               cu["robust"]["sensitivity"]]).round(4).to_csv(RES / "catchup_robustness.csv", index=False)
    cu["episode"].to_csv(RES / "catchup_crash_2000_03.csv", index=False)
    cu["skip_episode"].to_csv(RES / "catchup_skip_2000_03.csv", index=False)
    h5["catchup"] = cu
    # recovery times of the versions, and running several together
    h5["mix"] = mix.run(df, vp, mp, RES)
    # the same strategy on the S&P 500 (ES options), and a maximum size for the catch-up trade
    h5["spx"] = spx.run(df, vp, mp, h5["mix"], RES)
    # hedge trigger: -0/2/3/4/5/7% below the strike, on both indexes
    h5["trigger"] = spx.run_triggers(df, vp, mp, RES)
    camp["h5"] = h5

    if (PYRAMID / "equity_daily.csv").exists():
        print("9/9 combined with the NQ pyramid strategy")
        eq, trades = combo.load_pyramid(PYRAMID)
        v = cv["variants"]["naked_h5_latch"]
        cb = combo.run(eq, trades, {"rec": v["recover"]["run"], "fix": v["fixed"]["run"]}, df.ndx)
        pd.concat([cb["mix"].assign(put_margin=combo.PUT_MARGIN), cb["mix_margin6"].assign(put_margin=0.06)]).round(4).to_csv(
            RES / "combo_pyramid_mix.csv", index=False)
        cb["standalone"].round(4).to_csv(RES / "combo_pyramid_standalone.csv", index=False)
        cb["states"].round(4).to_csv(RES / "combo_pyramid_market_state.csv")
        cb["overlap"].round(4).to_csv(RES / "combo_pyramid_overlap.csv", index=False)
        cb["by_year"].round(4).to_csv(RES / "combo_pyramid_by_year.csv")
        # daily P&L and notional of both strategies per $100k unit (the put legs are this study's output)
        fr = cb["frame"].round(2)
        fr["ndx_off_high"] = cb["frame"].ndx_off_high.round(4)
        fr.to_csv(RES / "combo_pyramid_daily.csv")
        pd.concat([e.assign(series=combo.MIXES[k][0]) for k, e in cb["episodes"].items()]).round(
            {"old_high": 2, "depth": 2}).to_csv(
            RES / "combo_pyramid_drawdowns.csv", index=False)
        cb["underwater"].round(4).to_csv(RES / "combo_pyramid_underwater.csv", index=False)
        cb["reference"] = combo.pyramid_reference(PYRAMID)
        camp["combo"] = cb

    if not args.no_report:
        from nqput import report
        report.build(ROOT, df, ctx, runs, grid, grid01, pt, sy, sens, lad, cal, cal_runs, pao, snap, camp)
    print(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
