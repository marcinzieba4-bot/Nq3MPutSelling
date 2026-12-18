"""The same strategy on the S&P 500 (ES / SPX options) instead of the Nasdaq-100, and maximum size caps on both.

The engine is unchanged; only its inputs change:

* underlying = S&P 500 index; the ES future is SPX * exp((r - q) * T) with q the trailing 12-month dividend yield
  from the S&P 500 total-return index (3.5% before 1989),
* implied vol from VIX (VXO before 1990) instead of VXN, with the same ATM fit (ATM 30d ~ 0.98 x VIX - 2.3 vol
  pts, about 0.89 x VIX) and the same skew. No free SPX ATM vol index exists to refit it on, so the implied
  vol -10% test matters more here,
* commission $2.50 per ES option (0.05 index points); slippage 0.5 vol pt and 1 bp per futures side as for NQ.

Sizes stay per $100k of notional, so dollars compare directly with the NDX tables.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import catchup, mix
from .analysis import CALENDARS, H5_LATCH, NAKED, Context, recovery_campaigns
from .backtest import MarketParams
from .catchup import MONTHLY, _sizing
from .data import spx_frame
from .volmodel import VolParams

SPX_VP = VolParams(vol_index="vix")
SPX_MP = MarketParams(opt_comm_pts=0.05)
BASE = 100_000.0


def spx_inputs(df: pd.DataFrame) -> tuple[pd.DataFrame, VolParams, MarketParams]:
    return spx_frame(df), replace(SPX_VP), replace(SPX_MP)


# ----------------------------------------------------------------------------- one period, NDX vs SPX
def period_stats(inputs: dict, start: str = "1990-01-01") -> pd.DataFrame:
    """Per period (quarterly Mar/Jun/Sep/Dec, monthly) for the ATM put with the -5% hedge at fixed size."""
    rows = []
    for idx, (d, vp, mp) in inputs.items():
        big = replace(mp, capital=1e12, base_notional=BASE)
        for cad, (months, cs) in (("quarterly", CALENDARS["Mar/Jun/Sep/Dec"]), ("monthly", MONTHLY["Monthly"])):
            us = [u for u in Context(d, vp, big, months, cs).units(NAKED, H5_LATCH)
                  if u.cycle.entry >= pd.Timestamp(start) and not u.cycle.open]
            t = pd.DataFrame([{"iv": u.info["iv1"], "prem": u.premium_frac, "pnl": u.ret.sum(),
                               "itm": u.cycle.S[-1] < u.info["K1"], "hedged": u.info["hedge_days"] > 0,
                               "hedge_pnl": u.info["hedge_pnl"] / u.cycle.F0,
                               "move": u.cycle.S[-1] / u.cycle.S[0] - 1} for u in us])
            per_year = 4 if cad == "quarterly" else 12
            rows.append({"index": idx, "cadence": cad, "periods": len(t), "iv_at_entry": t.iv.mean(),
                         "premium_pct": t.prem.mean(), "pnl_per_period_pct": t.pnl.mean(),
                         "pnl_per_year_usd": t.pnl.mean() * per_year * BASE, "share_itm": t.itm.mean(),
                         "share_hedged": t.hedged.mean(), "hedge_pnl_when_used_pct": t.hedge_pnl[t.hedged].mean(),
                         "worst_period_pct": t.pnl.min(), "move_sd_pct": t.move.std(),
                         "pnl_per_move_sd": t.pnl.mean() / t.move.std()})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- mixes and NDX + SPX together
SPX_MIXES = [
    ("fixed+m1", "Fixed size quarterly + monthly version 1 (1/2 each)", {"fixed": 0.5, "m1": 0.5}),
    ("ladder+m1", "Version 1 ladder (1/6 each calendar) + monthly version 1 (1/2)",
     {"v1": 1 / 6, "v1_jan": 1 / 6, "v1_feb": 1 / 6, "m1": 0.5}),
]
_NDX_BEST = {"v1": 1 / 6, "v1_jan": 1 / 6, "v1_feb": 1 / 6, "m2": 0.5}
CROSS = [
    ("fixed", "NDX fixed size + SPX fixed size", {"fixed": 0.5}, {"fixed": 0.5}),
    ("v1", "NDX version 1 + SPX version 1", {"v1": 0.5}, {"v1": 0.5}),
    ("m1", "NDX monthly version 1 + SPX monthly version 1", {"m1": 0.5}, {"m1": 0.5}),
    ("ndx_v1+spx_m1", "NDX version 1 + SPX monthly version 1", {"v1": 0.5}, {"m1": 0.5}),
    ("ndx_best+spx_m1", "NDX best mix (version 1 ladder + monthly version 2) + SPX monthly version 1",
     {k: v / 2 for k, v in _NDX_BEST.items()}, {"m1": 0.5}),
]


def spx_books(sdf, vp, mp) -> dict:
    out = {}
    for st in ("1990-01-01", "2008-01-01"):
        b = mix.strategy_books(sdf, vp, mp, st)
        out[st[:4]] = {"books": b, "recovery": mix.recovery_table(b), "mixes": mix.mix_table(b, mix.MIXES + SPX_MIXES),
                       "corr": mix.correlations(b)}
    return out


def cross_index(ndx_books: dict, spx_books_: dict) -> dict:
    """Same versions on NDX and SPX: monthly P&L correlation, and books of both run side by side (1/2 each)."""
    N, S = ndx_books["pnl"], spx_books_["pnl"]
    idx = N.index.intersection(S.index)
    N, S = N.loc[idx] - N.loc[idx].iloc[0], S.loc[idx] - S.loc[idx].iloc[0]
    mN, mS = N.resample("ME").last().diff().dropna(), S.resample("ME").last().diff().dropna()
    corr = pd.Series({c: mN[c].corr(mS[c]) for c in N.columns})
    rows = []
    for mid, label, wn, ws in CROSS:
        pn, ps = sum(w * N[s] for s, w in wn.items()), sum(w * S[s] for s, w in ws.items())
        st, a, b = mix._recovery_stats(pn + ps), mix._recovery_stats(2 * pn), mix._recovery_stats(2 * ps)
        rows.append({"id": mid, "label": label, **st, "ndx_part_calmar": a["calmar"], "spx_part_calmar": b["calmar"],
                     "part_corr": (2 * pn).resample("ME").last().diff().corr((2 * ps).resample("ME").last().diff()),
                     "dd_ratio": st["max_drawdown"] / (0.5 * a["max_drawdown"] + 0.5 * b["max_drawdown"])})
    return {"corr": corr, "mixes": pd.DataFrame(rows)}


# ----------------------------------------------------------------------------- maximum size caps
CAPS = [1.0, 3.0, 5.0, 8.0, None]
CAP_STRATS = [
    ("q_after_up", "Version 1: quarterly, catch up after an up quarter", "quarterly", "after_up"),
    ("m_after_up", "Monthly version 1: catch up after an up month", "monthly", "after_up"),
    ("m_skip", "Monthly version 2: sell only after an up month", "monthly", "skip"),
]


def cap_study(inputs: dict) -> pd.DataFrame:
    """The catch-up versions with a maximum size (1x = fixed size, None = no cap), -5% hedge, on every calendar and
    every second start year 1990-2020, and with implied vol 10% lower (starts 2008 and 1990)."""
    rows = []
    for idx, (d, vp, mp) in inputs.items():
        big = replace(mp, capital=1e12, base_notional=BASE)
        for scen, v, starts in (("Base case", vp, range(1990, 2021, 2)),
                                ("Implied vol -10%", replace(vp, iv_scale=0.9), (2008, 1990))):
            ctxs = {c: Context(d, v, big, m, s) for c, (m, s) in {**CALENDARS, **MONTHLY}.items()}
            for sid, label, cad, tid in CAP_STRATS:
                for cap in CAPS:
                    sz = replace(_sizing(tid), max_mult=cap if cap else np.inf)
                    for cal in (CALENDARS if cad == "quarterly" else MONTHLY):
                        for y in starts:
                            sm = recovery_campaigns(d, v, mp, f"{y}-01-01", BASE, sizing=sz, structure=NAKED,
                                                    hedge=H5_LATCH, ctx=ctxs[cal])["summary"]
                            rows.append({"index": idx, "scenario": scen, "id": sid, "label": label,
                                         "cap": cap if cap else np.inf, "calendar": cal, "start_year": y,
                                         "calmar": sm["calmar"], "worst_day": sm["worst_cum_loss_mtm"],
                                         "max_size_x": sm["max_size_x"], "pnl_per_year": sm["total_pnl_per_year"],
                                         "capital_needed": sm["capital_needed"]})
    return pd.DataFrame(rows)


def cap_summary(t: pd.DataFrame) -> pd.DataFrame:
    return (t.groupby(["index", "scenario", "id", "label", "cap"], sort=False)
            .agg(tests=("calmar", "size"), calmar_median=("calmar", "median"), calmar_worst=("calmar", "min"),
                 worst_day=("worst_day", "min"), max_size_x=("max_size_x", "max"),
                 pnl_per_year_median=("pnl_per_year", "median"), capital_needed=("capital_needed", "max"))
            .reset_index())


def v1_episode(sdf, vp, mp, frm: str = "1999-12-01", to: str = "2003-09-30") -> pd.DataFrame:
    """SPX version 1 on Mar/Jun/Sep/Dec from 1990 through the 2000-03 bear market: the worst case found."""
    big = replace(mp, capital=1e12, base_notional=BASE)
    ctx = Context(sdf, vp, big, *CALENDARS["Mar/Jun/Sep/Dec"])
    up = {c.entry.date(): c.prev_up for c in ctx.cycles}
    led = recovery_campaigns(sdf, vp, mp, "1990-01-01", BASE, sizing=_sizing("after_up"), structure=NAKED,
                             hedge=H5_LATCH, ctx=ctx)["ledger"]
    led.insert(1, "spx_up_last_quarter", [up.get(x) for x in led.entry])
    led = led[(led.entry >= pd.Timestamp(frm).date()) & (led.entry <= pd.Timestamp(to).date())]
    return led[["entry", "spx_up_last_quarter", "size_x", "premium_usd", "pnl_usd", "hedge_pnl_usd", "cum_loss_usd",
                "worst_cum_loss_in_quarter_usd"]].reset_index(drop=True)


# ----------------------------------------------------------------------------- all of it
def run(df: pd.DataFrame, vp: VolParams, mp: MarketParams, ndx_mix: dict, res_dir=None) -> dict:
    """`ndx_mix` = mix.run(...) on NDX (its books are reused for the NDX + SPX mixes)."""
    sdf, svp, smp = spx_inputs(df)
    inputs = {"NDX": (df, vp, mp), "SPX": (sdf, svp, smp)}
    out = {"periods": period_stats(inputs), "robust": catchup.candidate_robustness(sdf, svp, smp),
           "mix": spx_books(sdf, svp, smp), "episode": v1_episode(sdf, svp, smp)}
    out["cross"] = {y: cross_index(ndx_mix[y]["books"], out["mix"][y]["books"]) for y in ("1990", "2008")}
    out["caps_all"] = cap_study(inputs)
    out["caps"] = cap_summary(out["caps_all"])
    if res_dir is not None:
        from pathlib import Path
        r = Path(res_dir)
        R = mix._round
        R(out["periods"]).to_csv(r / "spx_vs_ndx_periods.csv", index=False)
        R(out["robust"]["start_years"]).to_csv(r / "spx_start_years.csv", index=False)
        R(pd.concat([out["robust"]["by_start_year"].assign(scenario="Every 2nd start year 1990-2020"),
                     out["robust"]["sensitivity"]])).to_csv(r / "spx_robustness.csv", index=False)
        R(pd.concat([o["recovery"].assign(start_year=int(y)) for y, o in out["mix"].items()])).to_csv(
            r / "spx_recovery.csv", index=False)
        R(pd.concat([o["mixes"].assign(start_year=int(y)) for y, o in out["mix"].items()])).to_csv(
            r / "spx_combinations.csv", index=False)
        pd.concat([o["corr"]["monthly_pnl"].assign(start_year=int(y)) for y, o in out["mix"].items()]).round(3).to_csv(
            r / "spx_correlation.csv")
        R(pd.concat([o["mixes"].assign(start_year=int(y)) for y, o in out["cross"].items()])).to_csv(
            r / "ndx_spx_together.csv", index=False)
        out["episode"].round(0).to_csv(r / "spx_v1_2000_03.csv", index=False)
        R(out["caps_all"]).to_csv(r / "size_caps_by_test.csv", index=False)
        R(out["caps"]).to_csv(r / "size_caps.csv", index=False)
    return out


# ----------------------------------------------------------------------------- hedge trigger: 2-3% instead of 5%?
TRIGGERS = [None, 0.0, 0.02, 0.03, 0.04, 0.05, 0.07]   # None = no hedge; 0 = hedge as soon as below the strike
TRIG_STRATS = [
    # id, label, cadence, timing, max size
    ("q_fixed", "Quarterly, fixed size", "quarterly", "fixed", None),
    ("q_after_up", "Version 1: quarterly, catch up after an up quarter", "quarterly", "after_up", None),
    ("q_after_up_cap3", "Version 1 capped at 3x", "quarterly", "after_up", 3.0),
    ("m_fixed", "Monthly, fixed size", "monthly", "fixed", None),
    ("m_after_up", "Monthly version 1: catch up after an up month", "monthly", "after_up", None),
]


def trigger_hedge(t):
    from .backtest import Hedge
    from .analysis import NO_HEDGE
    if t is None:
        return NO_HEDGE
    return Hedge(f"hedge from -{100 * t:g}% to expiry", "itm_latch", itm_trigger=t)


def trigger_study(inputs: dict) -> pd.DataFrame:
    """Delta hedge switched on when the future is t% below the strike and kept to expiry, for every t in TRIGGERS,
    on every calendar and every second start year 1990-2020, and with implied vol 10% lower (starts 2008, 1990)."""
    rows = []
    for idx, (d, vp, mp) in inputs.items():
        big = replace(mp, capital=1e12, base_notional=BASE)
        for scen, v, starts in (("Base case", vp, range(1990, 2021, 2)),
                                ("Implied vol -10%", replace(vp, iv_scale=0.9), (2008, 1990))):
            ctxs = {c: Context(d, v, big, m, s) for c, (m, s) in {**CALENDARS, **MONTHLY}.items()}
            for t in TRIGGERS:
                hd = trigger_hedge(t)
                for sid, label, cad, tid, cap in TRIG_STRATS:
                    sz = replace(_sizing(tid), max_mult=cap if cap else np.inf)
                    for cal in (CALENDARS if cad == "quarterly" else MONTHLY):
                        for y in starts:
                            sm = recovery_campaigns(d, v, mp, f"{y}-01-01", BASE, sizing=sz, structure=NAKED,
                                                    hedge=hd, ctx=ctxs[cal])["summary"]
                            rows.append({"index": idx, "scenario": scen, "trigger": np.nan if t is None else t,
                                         "id": sid, "label": label, "calendar": cal, "start_year": y,
                                         "calmar": sm["calmar"], "worst_day": sm["worst_cum_loss_mtm"],
                                         "max_size_x": sm["max_size_x"], "pnl_per_year": sm["total_pnl_per_year"],
                                         "capital_needed": sm["capital_needed"]})
    return pd.DataFrame(rows)


def trigger_summary(t: pd.DataFrame) -> pd.DataFrame:
    return (t.assign(trigger=t.trigger.fillna(-1.0))
            .groupby(["index", "scenario", "id", "label", "trigger"], sort=False)
            .agg(tests=("calmar", "size"), calmar_median=("calmar", "median"), calmar_worst=("calmar", "min"),
                 worst_day=("worst_day", "min"), max_size_x=("max_size_x", "max"),
                 pnl_per_year_median=("pnl_per_year", "median"), capital_needed=("capital_needed", "max"))
            .reset_index())


def trigger_periods(inputs: dict, start: str = "1990-01-01") -> pd.DataFrame:
    """Fixed size, one period at a time: how often each trigger hedges, and what the hedge earns or costs."""
    rows = []
    for idx, (d, vp, mp) in inputs.items():
        big = replace(mp, capital=1e12, base_notional=BASE)
        for cad, (months, cs) in (("quarterly", CALENDARS["Mar/Jun/Sep/Dec"]), ("monthly", MONTHLY["Monthly"])):
            ctx = Context(d, vp, big, months, cs)
            for t in TRIGGERS:
                us = [u for u in ctx.units(NAKED, trigger_hedge(t))
                      if u.cycle.entry >= pd.Timestamp(start) and not u.cycle.open]
                x = pd.DataFrame([{"pnl": u.ret.sum(), "hedged": u.info["hedge_days"] > 0,
                                   "hedge_pnl": (u.info["hedge_pnl"] - u.info["hedge_cost"]) / u.cycle.F0,
                                   "itm": u.cycle.S[-1] < u.info["K1"]} for u in us])
                h = x[x.hedged]
                per_year = 4 if cad == "quarterly" else 12
                rows.append({"index": idx, "cadence": cad, "trigger": np.nan if t is None else t,
                             "pnl_per_year_usd": x.pnl.mean() * per_year * BASE, "share_hedged": x.hedged.mean(),
                             "hedge_pnl_per_year_usd": x.hedge_pnl.sum() / len(x) * per_year * BASE,
                             "share_hedges_that_lost": (h.hedge_pnl < 0).mean() if len(h) else np.nan,
                             "share_hedged_ending_otm": (~h.itm).mean() if len(h) else np.nan,
                             "worst_period_pct": x.pnl.min(), "pnl_sd_pct": x.pnl.std()})
    return pd.DataFrame(rows)


def run_triggers(df: pd.DataFrame, vp: VolParams, mp: MarketParams, res_dir=None) -> dict:
    sdf, svp, smp = spx_inputs(df)
    inputs = {"NDX": (df, vp, mp), "SPX": (sdf, svp, smp)}
    out = {"periods": trigger_periods(inputs), "all": trigger_study(inputs)}
    out["summary"] = trigger_summary(out["all"])
    if res_dir is not None:
        from pathlib import Path
        r = Path(res_dir)
        mix._round(out["periods"]).to_csv(r / "hedge_trigger_periods.csv", index=False)
        mix._round(out["summary"]).to_csv(r / "hedge_trigger.csv", index=False)
        mix._round(out["all"]).to_csv(r / "hedge_trigger_by_test.csv", index=False)
    return out
