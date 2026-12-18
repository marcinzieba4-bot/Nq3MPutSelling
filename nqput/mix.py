"""Recovery times of the catch-up versions, and whether running several of them together diversifies.

Each strategy is one book of $100k base notional with its own loss ledger (its catch-up rule only sees its own
losses), not reinvested, daily marked P&L. Combinations add books scaled so the total base is still $100k, so
their dollars compare directly with one strategy. All with the ATM put and the -5% hedge kept to expiry unless
the name says otherwise.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from .analysis import CALENDARS, H5_LATCH, NAKED, Context, recovery_campaigns
from .backtest import MarketParams
from .catchup import CAP, MONTHLY, _sizing
from .combo import drawdown_episodes
from .volmodel import VolParams

# id, label, calendar, hedge, timing
STRATS = [
    ("fixed", "Fixed size, quarterly", "Mar/Jun/Sep/Dec", H5_LATCH, "fixed"),
    ("v1", "Version 1: quarterly, catch up after an up quarter", "Mar/Jun/Sep/Dec", H5_LATCH, "after_up"),
    ("v1_jan", "Version 1 on Jan/Apr/Jul/Oct", "Jan/Apr/Jul/Oct", H5_LATCH, "after_up"),
    ("v1_feb", "Version 1 on Feb/May/Aug/Nov", "Feb/May/Aug/Nov", H5_LATCH, "after_up"),
    ("v2", "Version 2: quarterly, sell only after an up quarter", "Mar/Jun/Sep/Dec", H5_LATCH, "skip"),
    ("v2_cap", "Version 2 with the delta cap", "Mar/Jun/Sep/Dec", CAP, "skip"),
    ("m1", "Monthly version 1: catch up after an up month", "Monthly", H5_LATCH, "after_up"),
    ("m2", "Monthly version 2: sell only after an up month", "Monthly", H5_LATCH, "skip"),
]

# id, label, {strategy: weight}; weights sum to 1 so the total base stays $100k
MIXES = [
    ("ladder", "Version 1 on all three quarterly calendars (1/3 each)", {"v1": 1 / 3, "v1_jan": 1 / 3, "v1_feb": 1 / 3}),
    ("v1+m1", "Version 1 + monthly version 1 (1/2 each)", {"v1": 0.5, "m1": 0.5}),
    ("v1+m2", "Version 1 + monthly version 2 (1/2 each)", {"v1": 0.5, "m2": 0.5}),
    ("v1+v2cap", "Version 1 + version 2 with delta cap (1/2 each)", {"v1": 0.5, "v2_cap": 0.5}),
    ("m1+m2", "Monthly version 1 + monthly version 2 (1/2 each)", {"m1": 0.5, "m2": 0.5}),
    ("ladder+m2", "Version 1 ladder (1/6 each calendar) + monthly version 2 (1/2)",
     {"v1": 1 / 6, "v1_jan": 1 / 6, "v1_feb": 1 / 6, "m2": 0.5}),
]


def strategy_books(df: pd.DataFrame, vp: VolParams, mp: MarketParams, start: str = "1990-01-01",
                   base: float = 100_000.0) -> dict:
    """Daily cumulative P&L ($) and the loss campaigns of every strategy, cut at the last expiry all have settled."""
    big = replace(mp, capital=1e12, base_notional=base)
    ctxs = {c: Context(df, vp, big, m, s) for c, (m, s) in {**CALENDARS, **MONTHLY}.items()}
    pnl, camps, ends = {}, {}, []
    for sid, _, cal, hd, tid in STRATS:
        out = recovery_campaigns(df, vp, mp, start, base, sizing=_sizing(tid), structure=NAKED, hedge=hd, ctx=ctxs[cal])
        run = out["run"]
        pnl[sid] = run.daily - big.capital
        camps[sid] = out["campaigns"]
        ends.append(run.cycles.loc[~run.cycles.open, "expiry"].max())
    end = min(ends)
    F = pd.DataFrame(pnl).ffill().fillna(0.0)
    F = F[F.index <= end]
    first = max(s.index[0] for s in pnl.values())
    F = F[F.index >= first]
    F = F - F.iloc[0]                       # every book starts at $0 on the common first day
    return {"pnl": F, "campaigns": camps}


def _recovery_stats(p: pd.Series, big: float = 10_000.0) -> dict:
    ep = drawdown_episodes(p)
    yrs = (p.index[-1] - p.index[0]).days / 365.25
    dd = float((np.maximum.accumulate(np.maximum(p.to_numpy(), 0)) - p.to_numpy()).max())
    deep = ep[ep.depth > big]
    top = ep.sort_values("days_below_high", ascending=False)
    worst = ep.loc[ep.depth.idxmax()]
    return {
        "profit_per_year": float(p.iloc[-1]) / yrs, "max_drawdown": dd, "calmar": float(p.iloc[-1]) / yrs / dd,
        "longest_years": top.days_below_high.iloc[0] / 365.25,
        "longest_from": top.old_high_date.iloc[0], "longest_to": top.back_at_high.iloc[0],
        "second_longest_years": top.days_below_high.iloc[1] / 365.25 if len(top) > 1 else 0.0,
        "worst_dd_recovery_years": worst.days_recovering / 365.25, "worst_dd_low": worst.low_date,
        "deep_drawdowns": len(deep),
        "deep_median_months": deep.days_below_high.median() / 30.44 if len(deep) else 0.0,
        "deep_over_1y": int((deep.days_below_high > 365).sum()),
        "share_days_below_high": float((p < np.maximum.accumulate(np.maximum(p, 0)) - 1.0).mean()),
    }


def recovery_table(books: dict, labels: dict | None = None) -> pd.DataFrame:
    labels = labels or {s[0]: s[1] for s in STRATS}
    rows = []
    for sid in books["pnl"].columns:
        c = books["campaigns"][sid]
        done = c[c.won_back.astype(str).str[:2] == "20"] if len(c) else c
        rows.append({"id": sid, "label": labels[sid], **_recovery_stats(books["pnl"][sid]),
                     "longest_campaign_periods": int(done.quarters.max()) if len(done) else 0})
    return pd.DataFrame(rows)


def mix_table(books: dict, mixes=None) -> pd.DataFrame:
    F = books["pnl"]
    rows = []
    for mid, label, wts in (mixes or MIXES):
        p = sum(w * F[s] for s, w in wts.items())
        parts = [_recovery_stats(F[s]) for s in wts]
        st = _recovery_stats(p)
        rows.append({"id": mid, "label": label, **st,
                     "avg_component_calmar": float(np.mean([x["calmar"] for x in parts])),
                     "best_component_calmar": float(max(x["calmar"] for x in parts)),
                     # combined worst drawdown / weighted sum of the components' worst drawdowns (1 = no help)
                     "dd_ratio": st["max_drawdown"] / sum(w * x["max_drawdown"] for (s, w), x in zip(wts.items(), parts))})
    return pd.DataFrame(rows)


def correlations(books: dict) -> dict:
    """Monthly P&L correlation, and correlation of the daily drawdown (distance below the own P&L high)."""
    F = books["pnl"]
    monthly = F.resample("ME").last().diff().dropna()
    under = pd.DataFrame({c: np.maximum.accumulate(np.maximum(F[c], 0)) - F[c] for c in F.columns})
    return {"monthly_pnl": monthly.corr(), "drawdown": under.corr()}


def run(df: pd.DataFrame, vp: VolParams, mp: MarketParams, res_dir=None) -> dict:
    """Both start years; writes the result tables when `res_dir` is given."""
    out = {}
    for st in ("1990-01-01", "2008-01-01"):
        b = strategy_books(df, vp, mp, st)
        out[st[:4]] = {"books": b, "recovery": recovery_table(b), "mixes": mix_table(b), "corr": correlations(b)}
    if res_dir is not None:
        from pathlib import Path
        res_dir = Path(res_dir)
        _round(pd.concat([o["recovery"].assign(start_year=int(y)) for y, o in out.items()])).to_csv(
            res_dir / "mix_recovery.csv", index=False)
        _round(pd.concat([o["mixes"].assign(start_year=int(y)) for y, o in out.items()])).to_csv(
            res_dir / "mix_combinations.csv", index=False)
        pd.concat([o["corr"]["monthly_pnl"].assign(start_year=int(y)) for y, o in out.items()]).round(3).to_csv(
            res_dir / "mix_correlation.csv")
        F = out["1990"]["books"]["pnl"]
        F[F.index.weekday == 4].round(0).to_csv(res_dir / "mix_weekly_pnl.csv")
    return out


def _round(t: pd.DataFrame, nd: int = 4) -> pd.DataFrame:
    num = t.select_dtypes("number").columns
    return t.assign(**{c: t[c].round(nd) for c in num})
