"""Three more ideas for the -5% hedged put: sell only after an up quarter, monthly puts, OTM puts.

Every variant keeps the delta hedge that switches on when NQ closes 5% below the put's strike and stays
on until expiry (H5_LATCH). Each is run with the recovery rule and at fixed size, on $100k of notional at
a time (one put open at a time, so monthly and quarterly carry the same notional), from 2008 and from 1990.
Quarterly variants run on all three roll calendars; monthly puts roll every month, so they have no
calendar choice.
"""
from __future__ import annotations

from dataclasses import replace

import pandas as pd

from .analysis import CALENDARS, FIXED, H5_LATCH, NAKED, RECOVER, Context, recovery_campaigns, run_reinvest
from .backtest import Hedge, MarketParams, Sizing, Structure
from .volmodel import VolParams

MONTHLY = {"Monthly": (tuple(range(1, 13)), "1986-01-01")}


def _entry_trigger(otm: float, fall: float = 0.05) -> Hedge:
    """Hedge once NQ is `fall` below the ENTRY price (not the strike): the same trigger level as the ATM put."""
    return Hedge(f"hedge from {fall:.0%} below entry", "itm_latch", itm_trigger=1 - (1 - fall) / (1 - otm))


# id, label, cadence, structure, hedge, up_filter
IDEAS = [
    ("base", "ATM, quarterly (baseline)", "quarterly", NAKED, H5_LATCH, False),
    ("up_only", "ATM, quarterly, only if NQ rose last quarter", "quarterly", NAKED, H5_LATCH, True),
    ("otm25", "2.5% OTM, quarterly", "quarterly", Structure("2.5% OTM put", short_moneyness=0.025), H5_LATCH, False),
    ("otm5", "5% OTM, quarterly", "quarterly", Structure("5% OTM put", short_moneyness=0.05), H5_LATCH, False),
    ("otm10", "10% OTM, quarterly", "quarterly", Structure("10% OTM put", short_moneyness=0.10), H5_LATCH, False),
    ("otm5_e", "5% OTM, quarterly, hedge from 5% below entry", "quarterly",
     Structure("5% OTM put", short_moneyness=0.05), _entry_trigger(0.05), False),
    ("otm5_up", "5% OTM, quarterly, only if NQ rose last quarter", "quarterly",
     Structure("5% OTM put", short_moneyness=0.05), H5_LATCH, True),
    ("m_atm", "ATM, monthly", "monthly", NAKED, H5_LATCH, False),
    ("m_up", "ATM, monthly, only if NQ rose last month", "monthly", NAKED, H5_LATCH, True),
    ("m_otm25", "2.5% OTM, monthly", "monthly", Structure("2.5% OTM put", short_moneyness=0.025), H5_LATCH, False),
    ("m_otm5", "5% OTM, monthly", "monthly", Structure("5% OTM put", short_moneyness=0.05), H5_LATCH, False),
]

STARTS = ("2008-01-01", "1990-01-01")


def idea_study(df: pd.DataFrame, vp: VolParams, mp: MarketParams, base: float = 100_000.0,
               starts=STARTS) -> pd.DataFrame:
    """One row per idea x sizing x calendar x start: dollar results on $100k (not reinvested) and the
    account-level CAGR / drawdown when $100k is traded at 1x and reinvested after each new high."""
    big = replace(mp, capital=1e12, base_notional=base)
    acct = replace(mp, capital=base, base_notional=base)
    rows = []
    for cadence, cals in (("quarterly", CALENDARS), ("monthly", MONTHLY)):
        for cname, (months, cstart) in cals.items():
            ctx = Context(df, vp, big, months, cstart)
            ctx_acct = Context(df, vp, acct, months, cstart)
            for vid, label, cad, st, hd, up in IDEAS:
                if cad != cadence:
                    continue
                for st_ in starts:
                    for sz in (RECOVER, FIXED):
                        s = replace(sz, up_filter=up)
                        out = recovery_campaigns(df, vp, mp, st_, base, sizing=s, structure=st, hedge=hd, ctx=ctx)
                        sm, led = out["summary"], out["ledger"]
                        settled = led[led.status == "settled"]
                        traded = settled[settled.size_x > 0]
                        units = [u for u in ctx_acct.units(st, hd) if u.cycle.entry >= pd.Timestamp(st_)]
                        rr = run_reinvest(units, sz is RECOVER, base, 1.0, True, up_filter=up)
                        yrs = (pd.Timestamp(sm["last_expiry"]) - pd.Timestamp(sm["first_roll"])).days / 365.25
                        rows.append({
                            "idea": vid, "label": label, "cadence": cadence, "calendar": cname,
                            "start_year": int(st_[:4]), "sizing": "Recovery rule" if sz is RECOVER else "Fixed size",
                            "trades": len(traded), "skipped": len(settled) - len(traded),
                            "win_rate": float((traded.pnl_usd > 0).mean()),
                            "premium_per_year": float(traded.premium_usd.sum()) / yrs,
                            "pnl_per_year": sm["total_pnl"] / yrs,
                            "worst_trade": float(settled.pnl_usd.min()),
                            "worst_day": sm["worst_cum_loss_mtm"], "max_drawdown": sm["max_drawdown"],
                            "calmar": sm["calmar"], "max_size_x": sm["max_size_x"],
                            "capital_needed": sm["capital_needed"],
                            "reinv_cagr": rr["cagr"], "reinv_max_dd_pct": rr["max_dd_pct"], "reinv_calmar": rr["calmar"],
                            "reinv_ruined": rr["ruined"],
                        })
    return pd.DataFrame(rows)


def idea_summary(t: pd.DataFrame) -> pd.DataFrame:
    """Per idea and sizing, from 2008 and from 1990: the Mar/Jun/Sep/Dec (or monthly) result and the worst
    calendar."""
    rows = []
    for (vid, sizing), g in t.groupby(["idea", "sizing"], sort=False):
        r = {"idea": vid, "label": g.label.iloc[0], "sizing": sizing}
        for y in (2008, 1990):
            h = g[g.start_year == y]
            main = h[h.calendar.isin(["Mar/Jun/Sep/Dec", "Monthly"])].iloc[0]
            r.update({
                f"pnl_per_year_{y}": main.pnl_per_year, f"worst_day_{y}": main.worst_day,
                f"calmar_{y}": main.calmar, f"calmar_min_{y}": h.calmar.min(), f"calmar_median_{y}": h.calmar.median(),
                f"worst_day_any_cal_{y}": h.worst_day.min(), f"max_size_{y}": h.max_size_x.max(),
                f"win_rate_{y}": main.win_rate, f"reinv_cagr_{y}": main.reinv_cagr,
                f"reinv_dd_worst_{y}": h.reinv_max_dd_pct.max(),
                f"wiped_{y}": int((h.reinv_ruined.fillna("").astype(str) != "").sum()),
            })
        rows.append(r)
    return pd.DataFrame(rows)


def after_up_down(df: pd.DataFrame, vp: VolParams, mp: MarketParams, base: float = 100_000.0,
                  start: str = "1990-01-01") -> pd.DataFrame:
    """Average hedged ATM put result per $base at fixed size, split by whether NDX rose since the previous roll."""
    big = replace(mp, capital=1e12, base_notional=base)
    rows = []
    for cadence, cals in (("quarterly", CALENDARS), ("monthly", MONTHLY)):
        for cname, (months, cstart) in cals.items():
            for u in Context(df, vp, big, months, cstart).units(NAKED, H5_LATCH):
                c = u.cycle
                if c.entry >= pd.Timestamp(start) and not c.open:
                    rows.append({"cadence": cadence, "prev_up": c.prev_up, "pnl": u.ret.sum() * base,
                                 "premium": u.premium_frac * base, "loss": u.ret.sum() < 0})
    r = pd.DataFrame(rows)
    return (r.groupby(["cadence", "prev_up"])
            .agg(trades=("pnl", "size"), avg_pnl=("pnl", "mean"), avg_premium=("premium", "mean"),
                 loss_share=("loss", "mean"), total_pnl=("pnl", "sum")).reset_index())
