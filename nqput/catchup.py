"""When to make the catch-up trade: right away, after an up period, or after a winning trade.

Every period a put is sold. After a loss the recovery rule sizes a trade so that, if it expires out of the
money, it repays the whole cumulated loss plus the normal premium. Three timings for that catch-up trade:

* always ......... the very next trade (the rule used in sections 4 and 9)
* after_up ....... only when NQ closed higher at this roll than at the previous roll; after a down quarter
                   (or month) the put is still sold, at base size, and the catch-up waits
* after_win ...... only when the previous trade made money; after a losing trade the next one is base size

Run on quarterly puts (three roll calendars) and monthly puts, ATM and OTM strikes, with no hedge, the
-5% hedge kept to expiry (trigger 5% below the strike, or 5% below the entry price for OTM puts) and the
delta cap, on $100k of notional, from 2008 and 1990. Fixed size is the reference.
"""
from __future__ import annotations

from dataclasses import replace

import pandas as pd

from .analysis import CALENDARS, FIXED, H5_LATCH, NAKED, NO_HEDGE, RECOVER, Context, recovery_campaigns, run_reinvest
from .backtest import Hedge, MarketParams, Structure
from .ideas import MONTHLY, _entry_trigger
from .volmodel import VolParams

TIMINGS = [("fixed", "Fixed size"), ("always", "Catch up at the next trade"),
           ("after_up", "Catch up after an up period"), ("after_win", "Catch up after a winning trade"),
           ("skip", "Sell only after an up period, catch up then"),
           ("skip_fixed", "Sell only after an up period, fixed size")]


def _sizing(tid: str):
    """Sizing for a timing id. 'skip' sells nothing after a down period (NQ lower than at the previous roll) and
    sizes the next sale to win back the whole loss; 'skip_fixed' skips the same periods at base size."""
    if tid == "fixed":
        return FIXED
    if tid == "skip":
        return replace(RECOVER, up_filter=True)
    if tid == "skip_fixed":
        return replace(FIXED, up_filter=True)
    return replace(RECOVER, recover_when=tid)


def _reinvest(units, tid: str, base: float) -> dict:
    recover = tid not in ("fixed", "skip_fixed")
    when = tid if tid in ("after_up", "after_win") else "always"
    return run_reinvest(units, recover, base, 1.0, True, up_filter=tid in ("skip", "skip_fixed"), recover_when=when)
CAP = Hedge("Delta cap (hedge delta above entry)", "cap", every=1)
STRIKES = [0.0, 0.025, 0.05, 0.10]


def _hedges(otm: float) -> list[tuple[str, Hedge]]:
    out = [("none", NO_HEDGE), ("h5", H5_LATCH)]
    if otm > 0:
        out.append(("h5_entry", _entry_trigger(otm)))
    out.append(("cap", CAP))
    return out


HEDGE_LABEL = {"none": "no hedge", "h5": "-5% hedge to expiry", "h5_entry": "-5% hedge from entry price",
               "cap": "delta cap"}


def catchup_study(df: pd.DataFrame, vp: VolParams, mp: MarketParams, base: float = 100_000.0,
                  starts=("2008-01-01", "1990-01-01")) -> pd.DataFrame:
    big = replace(mp, capital=1e12, base_notional=base)
    acct = replace(mp, capital=base, base_notional=base)
    rows = []
    for cadence, cals in (("quarterly", CALENDARS), ("monthly", MONTHLY)):
        for cname, (months, cstart) in cals.items():
            ctx = Context(df, vp, big, months, cstart)
            ctx_acct = Context(df, vp, acct, months, cstart)
            for otm in STRIKES:
                st = Structure(f"{otm:.1%} OTM put" if otm else "ATM put", short_moneyness=otm)
                for hid, hd in _hedges(otm):
                    for tid, tlabel in TIMINGS:
                        sz = _sizing(tid)
                        for st_ in starts:
                            out = recovery_campaigns(df, vp, mp, st_, base, sizing=sz, structure=st, hedge=hd, ctx=ctx)
                            sm = out["summary"]
                            units = [u for u in ctx_acct.units(st, hd) if u.cycle.entry >= pd.Timestamp(st_)]
                            rr = _reinvest(units, tid, base)
                            yrs = (pd.Timestamp(sm["last_expiry"]) - pd.Timestamp(sm["first_roll"])).days / 365.25
                            rows.append({
                                "cadence": cadence, "calendar": cname, "otm": otm, "hedge": hid, "timing": tid,
                                "timing_label": tlabel, "start_year": int(st_[:4]),
                                "pnl_per_year": sm["total_pnl"] / yrs, "worst_day": sm["worst_cum_loss_mtm"],
                                "max_drawdown": sm["max_drawdown"], "calmar": sm["calmar"],
                                "max_size_x": sm["max_size_x"], "capital_needed": sm["capital_needed"],
                                "reinv_cagr": rr["cagr"], "reinv_max_dd_pct": rr["max_dd_pct"],
                                "reinv_calmar": rr["calmar"], "reinv_ruined": rr["ruined"],
                            })
    return pd.DataFrame(rows)


def catchup_summary(t: pd.DataFrame) -> pd.DataFrame:
    """One row per cadence x strike x hedge x timing, over all its tests (6 quarterly, 2 monthly)."""
    rows = []
    for key, g in t.groupby(["cadence", "otm", "hedge", "timing"], sort=False):
        cad, otm, hid, tid = key
        main = g[g.calendar.isin(["Mar/Jun/Sep/Dec", "Monthly"])]
        m08 = main[main.start_year == 2008].iloc[0]
        rows.append({
            "cadence": cad, "otm": otm, "hedge": hid, "timing": tid, "timing_label": g.timing_label.iloc[0],
            "tests": len(g), "pnl_per_year_2008": m08.pnl_per_year, "calmar_2008": m08.calmar,
            "calmar_median": g.calmar.median(), "calmar_worst": g.calmar.min(),
            "calmar_median_2008": g[g.start_year == 2008].calmar.median(),
            "calmar_median_1990": g[g.start_year == 1990].calmar.median(),
            "worst_day": g.worst_day.min(), "max_size_x": g.max_size_x.max(), "capital_needed": g.capital_needed.max(),
            "reinv_cagr_median": g.reinv_cagr.median(), "reinv_dd_worst": min(g.reinv_max_dd_pct.max(), 1.0),
            "wiped": int((g.reinv_ruined.fillna("").astype(str) != "").sum()),
        })
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- robustness of the main candidates
CANDIDATES = [
    # id, label, cadence, otm, hedge, timing
    ("q_fixed", "ATM quarterly, fixed size", "quarterly", 0.0, H5_LATCH, "fixed"),
    ("q_always", "ATM quarterly, catch up at the next trade", "quarterly", 0.0, H5_LATCH, "always"),
    ("q_after_up", "ATM quarterly, catch up after an up quarter", "quarterly", 0.0, H5_LATCH, "after_up"),
    ("q25_after_up", "2.5% OTM quarterly, catch up after an up quarter", "quarterly", 0.025, H5_LATCH, "after_up"),
    ("q5e_after_up", "5% OTM quarterly, hedge from entry, catch up after an up quarter", "quarterly", 0.05,
     _entry_trigger(0.05), "after_up"),
    ("m_fixed", "ATM monthly, fixed size", "monthly", 0.0, H5_LATCH, "fixed"),
    ("m_always", "ATM monthly, catch up at the next trade", "monthly", 0.0, H5_LATCH, "always"),
    ("m_after_up", "ATM monthly, catch up after an up month", "monthly", 0.0, H5_LATCH, "after_up"),
    ("q_skip", "ATM quarterly, sell only after an up quarter, catch up then", "quarterly", 0.0, H5_LATCH, "skip"),
    ("q_skip_fixed", "ATM quarterly, sell only after an up quarter, fixed size", "quarterly", 0.0, H5_LATCH,
     "skip_fixed"),
    ("q25_skip", "2.5% OTM quarterly, sell only after an up quarter, catch up then", "quarterly", 0.025, H5_LATCH,
     "skip"),
    ("m_skip", "ATM monthly, sell only after an up month, catch up then", "monthly", 0.0, H5_LATCH, "skip"),
    ("q_skip_cap", "ATM quarterly, sell only after an up quarter, catch up then, delta cap", "quarterly", 0.0, CAP,
     "skip"),
]


def _candidate_runs(df, vp, mp, starts, base=100_000.0) -> pd.DataFrame:
    big = replace(mp, capital=1e12, base_notional=base)
    ctxs = {c: Context(df, vp, big, m, s) for c, (m, s) in {**CALENDARS, **MONTHLY}.items()}
    rows = []
    for cid, label, cad, otm, hd, tid in CANDIDATES:
        st = Structure(f"{otm:.1%} OTM put" if otm else "ATM put", short_moneyness=otm)
        sz = _sizing(tid)
        for c in (CALENDARS if cad == "quarterly" else MONTHLY):
            for y in starts:
                sm = recovery_campaigns(df, vp, mp, f"{y}-01-01", base, sizing=sz, structure=st, hedge=hd,
                                        ctx=ctxs[c])["summary"]
                rows.append({"id": cid, "label": label, "calendar": c, "start_year": y, "calmar": sm["calmar"],
                             "worst_day": sm["worst_cum_loss_mtm"], "max_size_x": sm["max_size_x"],
                             "pnl_per_year": sm["total_pnl_per_year"], "capital_needed": sm["capital_needed"]})
    return pd.DataFrame(rows)


def _agg(r: pd.DataFrame) -> pd.DataFrame:
    return (r.groupby(["id", "label"], sort=False)
            .agg(tests=("calmar", "size"), calmar_median=("calmar", "median"), calmar_worst=("calmar", "min"),
                 worst_day=("worst_day", "min"), max_size_x=("max_size_x", "max"),
                 pnl_per_year_median=("pnl_per_year", "median"), capital_needed=("capital_needed", "max"))
            .reset_index())


def candidate_robustness(df: pd.DataFrame, vp: VolParams, mp: MarketParams) -> dict:
    """Every second start year 1990-2020 on every calendar; then implied vol -10% / +10% and double costs
    (from 2008 and 1990). Also head-to-head wins of 'after an up period' against fixed size and 'next trade'."""
    r = _candidate_runs(df, vp, mp, range(1990, 2021, 2))
    p = r.pivot_table(index=["calendar", "start_year"], columns="id", values="calmar")
    wins = {"q_skip_vs_after_up": int((p.q_skip > p.q_after_up).sum()), "q_skip_vs_fixed": int((p.q_skip > p.q_fixed).sum()),
            "m_skip_vs_after_up": int((p.m_skip > p.m_after_up).sum()), "m_skip_vs_fixed": int((p.m_skip > p.m_fixed).sum()),
            "q_skip_cap_vs_after_up": int((p.q_skip_cap > p.q_after_up).sum()),
            "q_after_up_vs_fixed": int((p.q_after_up > p.q_fixed).sum()),
            "q_after_up_vs_always": int((p.q_after_up > p.q_always).sum()), "q_tests": int(p.q_fixed.notna().sum()),
            "m_after_up_vs_fixed": int((p.m_after_up > p.m_fixed).sum()), "m_tests": int(p.m_fixed.notna().sum())}
    sens = []
    for label, v, m in [("Base case", vp, mp), ("Implied vol -10%", replace(vp, iv_scale=0.9), mp),
                        ("Implied vol +10%", replace(vp, iv_scale=1.1), mp),
                        ("Double trading costs", vp, replace(mp, opt_slip_vol=2 * mp.opt_slip_vol,
                                                             opt_comm_pts=2 * mp.opt_comm_pts,
                                                             fut_cost_bp=2 * mp.fut_cost_bp))]:
        sens.append(_agg(_candidate_runs(df, v, m, (2008, 1990))).assign(scenario=label))
    return {"start_years": r, "by_start_year": _agg(r), "wins": wins, "sensitivity": pd.concat(sens, ignore_index=True)}


def crash_episode(df: pd.DataFrame, vp: VolParams, mp: MarketParams, calendar: str = "Feb/May/Aug/Nov",
                  start: str = "1990-01-01", frm: str = "2000-02-01", to: str = "2003-05-31") -> pd.DataFrame:
    """Size and cumulated loss, quarter by quarter through the dot-com bust: catch up at once vs after an up quarter."""
    big = replace(mp, capital=1e12, base_notional=100_000.0)
    ctx = Context(df, vp, big, *CALENDARS[calendar])
    up = {c.entry.date(): c.prev_up for c in ctx.cycles}
    parts = []
    for tid in ("always", "after_up"):
        led = recovery_campaigns(df, vp, mp, start, 100_000.0, sizing=replace(RECOVER, recover_when=tid),
                                 structure=NAKED, hedge=H5_LATCH, ctx=ctx)["ledger"].set_index("entry")
        parts.append(led[["size_x", "pnl_usd", "cum_loss_usd", "worst_cum_loss_in_quarter_usd"]].add_suffix(f"_{tid}"))
    x = parts[0].join(parts[1])
    x.insert(0, "ndx_up_last_quarter", [up.get(d) for d in x.index])
    x = x[(x.index >= pd.Timestamp(frm).date()) & (x.index <= pd.Timestamp(to).date())]
    return x.reset_index()


def skip_episode(df: pd.DataFrame, vp: VolParams, mp: MarketParams, calendar: str = "Jan/Apr/Jul/Oct",
                 start: str = "1990-01-01", frm: str = "2000-01-01", to: str = "2003-07-31") -> pd.DataFrame:
    """'Sell only after an up quarter, catch up then' with the -5% hedge through 2000-03: the worst case found."""
    big = replace(mp, capital=1e12, base_notional=100_000.0)
    ctx = Context(df, vp, big, *CALENDARS[calendar])
    up = {c.entry.date(): c.prev_up for c in ctx.cycles}
    led = recovery_campaigns(df, vp, mp, start, 100_000.0, sizing=_sizing("skip"), structure=NAKED, hedge=H5_LATCH,
                             ctx=ctx)["ledger"]
    led.insert(1, "ndx_up_last_quarter", [up.get(d) for d in led.entry])
    led = led[(led.entry >= pd.Timestamp(frm).date()) & (led.entry <= pd.Timestamp(to).date())]
    return led[["entry", "ndx_up_last_quarter", "size_x", "pnl_usd", "hedge_pnl_usd", "cum_loss_usd",
                "worst_cum_loss_in_quarter_usd"]].reset_index(drop=True)
