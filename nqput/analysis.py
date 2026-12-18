"""Strategy grid, premium history, robustness and sensitivity analyses."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from .backtest import (NQ_MULT, Cycle, Hedge, MarketParams, RunResult, Sizing, Structure, UnitCycle,
                       _wait_to_recover, build_cycles, metrics, run_sizing, unit_cycle)
from .black76 import put_delta, put_price
from .volmodel import VolParams, atm_vol_for_tau, build_vol_inputs, strike_vol

NAKED = Structure("Naked ATM put")
STRUCTURES = [
    NAKED,
    Structure("Put spread ATM/-5%", long_otm=0.05),
    Structure("Put spread ATM/-10%", long_otm=0.10),
    Structure("Put spread ATM/-15%", long_otm=0.15),
    Structure("Put spread ATM/-20%", long_otm=0.20),
]
BENCH = Structure("Long NQ futures 1x", kind="long_futures")

NO_HEDGE = Hedge("No hedge")
HEDGES = [
    NO_HEDGE,
    Hedge("Delta hedge daily", "full", every=1),
    Hedge("Delta hedge weekly", "full", every=5),
    Hedge("50% delta hedge daily", "full", every=1, ratio=0.5),
    Hedge("Delta cap (hedge delta above entry)", "cap", every=1),
    Hedge("Stop hedge (hedge while ITM)", "itm", every=1),
]

FIXED = Sizing("Fixed 1x")
RECOVER = Sizing("Recover until whole", "recover")
SIZINGS = [
    FIXED,
    RECOVER,
    Sizing("Recover once", "recover_once"),
    Sizing("Recover, max 3x", "recover", max_mult=3.0),
    Sizing("Recover over 4 quarters", "recover", recover_quarters=4),
    Sizing("Fixed + 200d trend filter", trend_filter=True),
    Sizing("Recover + 200d trend filter", "recover", trend_filter=True),
]


class Context:
    """Holds data, vol inputs and cycles for one parameter set."""

    def __init__(self, df: pd.DataFrame, vp: VolParams | None = None, mp: MarketParams | None = None,
                 months=(3, 6, 9, 12), start="1986-03-01"):
        self.df = df
        self.vp = vp or VolParams()
        self.mp = mp or MarketParams()
        self.vol, self.diag = build_vol_inputs(df, self.vp)
        self.cycles = build_cycles(df, self.vol, months, start, self.mp)
        self._units: dict[tuple[str, str], list[UnitCycle]] = {}

    def units(self, st: Structure, hd: Hedge) -> list[UnitCycle]:
        key = (st.name, hd.name)
        if key not in self._units:
            self._units[key] = [unit_cycle(c, st, hd, self.mp, self.vp) for c in self.cycles]
        return self._units[key]

    def run(self, st: Structure, hd: Hedge, sz: Sizing, start: str | None = None) -> RunResult:
        us = self.units(st, hd)
        if start is not None:
            us = [u for u in us if u.cycle.entry >= pd.Timestamp(start)]
        name = f"{st.name} | {hd.name} | {sz.name}"
        return run_sizing(us, sz, self.mp, name)


def _fmt_metrics(m: dict, st: Structure, hd: Hedge, sz: Sizing) -> dict:
    return {"structure": st.name, "hedge": hd.name, "sizing": sz.name, **m}


def strategy_grid(ctx: Context, structures=STRUCTURES, hedges=HEDGES, sizings=SIZINGS,
                  start: str | None = None) -> tuple[pd.DataFrame, dict]:
    rows, runs = [], {}
    for st in structures:
        for hd in hedges:
            for sz in sizings:
                res = ctx.run(st, hd, sz, start)
                runs[(st.name, hd.name, sz.name)] = res
                rows.append(_fmt_metrics(metrics(res, ctx.mp), st, hd, sz))
    for sz in [FIXED]:
        res = ctx.run(BENCH, NO_HEDGE, sz, start)
        runs[(BENCH.name, NO_HEDGE.name, sz.name)] = res
        rows.append(_fmt_metrics(metrics(res, ctx.mp), BENCH, NO_HEDGE, sz))
    return pd.DataFrame(rows), runs


# ----------------------------------------------------------------------------- premiums
def premium_table(ctx: Context) -> pd.DataFrame:
    """One row per quarterly roll: the estimated 3M ATM put premium and its outcome."""
    naked = ctx.units(NAKED, NO_HEDGE)
    ps10 = ctx.units(STRUCTURES[2], NO_HEDGE)
    ps20 = ctx.units(STRUCTURES[4], NO_HEDGE)
    rows = []
    for u, u10, u20 in zip(naked, ps10, ps20):
        c, i = u.cycle, u.info
        F0, K = i["F0"], i["K1"]
        prem = i["prem1_mid"]
        payoff = max(K - c.S[-1], 0.0) if not c.open else np.nan
        rows.append({
            "entry": c.entry.date(), "expiry": c.expiry.date(), "days": (c.expiry - c.entry).days,
            "status": "open" if c.open else "settled", "iv_source": c.src,
            "ndx_entry": round(c.S[0], 2), "futures_entry": round(F0, 2), "strike_atm": round(K, 2),
            "atm_iv_3m_pct": round(100 * i["iv1"], 2),
            "put_premium_pts": round(prem, 2), "put_premium_pct": round(100 * prem / F0, 3),
            "put_premium_usd_per_NQ": round(prem * NQ_MULT, 0),
            "otm10_iv_pct": round(100 * u10.info["iv2"], 2),
            "otm10_put_pts": round(u10.info["prem2_mid"], 2),
            "spread10_net_credit_pct": round(100 * u10.credit / F0, 3),
            "otm20_put_pts": round(u20.info["prem2_mid"], 2),
            "spread20_net_credit_pct": round(100 * u20.credit / F0, 3),
            "ndx_at_expiry": round(c.S[-1], 2) if not c.open else np.nan,
            "ndx_move_pct": round(100 * (c.S[-1] / c.S[0] - 1), 2),
            "expired_itm": bool(c.S[-1] < K) if not c.open else None,
            "payoff_pts": round(payoff, 2),
            "naked_pnl_pct_notional": round(100 * u.ret.sum(), 3),
            "spread10_pnl_pct_notional": round(100 * u10.ret.sum(), 3),
            "spread20_pnl_pct_notional": round(100 * u20.ret.sum(), 3),
        })
    return pd.DataFrame(rows)


def premium_by_year(pt: pd.DataFrame) -> pd.DataFrame:
    """Aggregate by EXPIRY year: the 4 quarterly puts expiring Mar/Jun/Sep/Dec of that year
    (sold Dec of the prior year .. Sep), i.e. roughly one calendar year of selling."""
    x = pt[pt.status == "settled"].copy()
    x["year"] = pd.to_datetime(x.expiry).dt.year
    g = x.groupby("year")
    out = pd.DataFrame({
        "rolls": g.size(),
        "avg_atm_iv_3m_pct": g.atm_iv_3m_pct.mean(),
        "avg_premium_pct": g.put_premium_pct.mean(),
        "avg_premium_usd_per_NQ": g.put_premium_usd_per_NQ.mean(),
        "premium_collected_pct": g.put_premium_pct.sum(),
        "expired_itm": g.expired_itm.sum().astype(int),
        "naked_pnl_pct": g.naked_pnl_pct_notional.sum(),
        "spread10_pnl_pct": g.spread10_pnl_pct_notional.sum(),
        "ndx_move_pct": g.ndx_move_pct.apply(lambda s: 100 * (np.prod(1 + s / 100) - 1)),
    })
    return out.round(2)


# ----------------------------------------------------------------------------- robustness
def start_year_table(ctx: Context, pairs, years) -> pd.DataFrame:
    rows = []
    for y in years:
        start = f"{y}-01-01"
        for st, hd, sz in pairs:
            res = ctx.run(st, hd, sz, start)
            m = metrics(res, ctx.mp)
            rows.append({"start_year": y, "strategy": f"{st.name} | {hd.name} | {sz.name}",
                         "ann_return_pct": m["ann_return_pct"], "max_dd_pct_capital": m["max_dd_pct_capital"],
                         "worst_quarter_pct": m["worst_quarter_pct"], "max_mult": m["max_mult"],
                         "ruined": m["ruined"], "final_equity": m["final_equity"]})
    return pd.DataFrame(rows)


def sensitivity(df: pd.DataFrame, base_vp: VolParams, base_mp: MarketParams) -> pd.DataFrame:
    """Re-run key strategies under alternative assumptions."""
    combos = [
        (NAKED, NO_HEDGE, FIXED), (NAKED, NO_HEDGE, RECOVER),
        (STRUCTURES[2], NO_HEDGE, FIXED), (STRUCTURES[2], NO_HEDGE, RECOVER),
        (NAKED, HEDGES[1], FIXED),
    ]
    scenarios = [
        ("Base case", {}, {}, (3, 6, 9, 12), "1986-03-01"),
        ("Implied vol -10%", {"iv_scale": 0.9}, {}, (3, 6, 9, 12), "1986-03-01"),
        ("Implied vol +10%", {"iv_scale": 1.1}, {}, (3, 6, 9, 12), "1986-03-01"),
        ("Flatter skew (alpha 0.15)", {"skew_alpha": 0.15}, {}, (3, 6, 9, 12), "1986-03-01"),
        ("Steeper skew (alpha 0.30)", {"skew_alpha": 0.30}, {}, (3, 6, 9, 12), "1986-03-01"),
        ("Zero trading costs", {}, {"opt_slip_vol": 0.0, "opt_comm_pts": 0.0, "fut_cost_bp": 0.0},
         (3, 6, 9, 12), "1986-03-01"),
        ("Double trading costs", {}, {"opt_slip_vol": 0.01, "opt_comm_pts": 0.25, "fut_cost_bp": 2.0},
         (3, 6, 9, 12), "1986-03-01"),
        ("Cycle Jan/Apr/Jul/Oct", {}, {}, (1, 4, 7, 10), "1986-01-01"),
        ("Cycle Feb/May/Aug/Nov", {}, {}, (2, 5, 8, 11), "1986-01-01"),
        ("Only 2001+ (actual VXN)", {}, {}, (3, 6, 9, 12), "2001-03-01"),
        ("Only 2009+ (post-GFC)", {}, {}, (3, 6, 9, 12), "2009-03-01"),
    ]
    rows = []
    for name, vkw, mkw, months, start in scenarios:
        vp = replace(base_vp, **vkw)
        mp = replace(base_mp, **mkw)
        ctx = Context(df, vp, mp, months, start)
        for st, hd, sz in combos:
            m = metrics(ctx.run(st, hd, sz), mp)
            rows.append({"scenario": name, "strategy": f"{st.name} | {hd.name} | {sz.name}",
                         **{k: m[k] for k in ["start", "quarters", "ann_return_pct", "ann_vol_pct", "sharpe",
                                              "max_dd_pct_capital", "worst_quarter_pct", "max_mult", "ruined"]}})
    return pd.DataFrame(rows)


def ladder_table(df: pd.DataFrame, vp: VolParams, mp: MarketParams) -> pd.DataFrame:
    """Fixed-size results for each monthly offset of the 3-month cycle and for a 1/3-each ladder."""
    fams = {"Mar/Jun/Sep/Dec": (3, 6, 9, 12), "Jan/Apr/Jul/Oct": (1, 4, 7, 10), "Feb/May/Aug/Nov": (2, 5, 8, 11)}
    rows, eqs = [], {}
    for st in [NAKED, STRUCTURES[2]]:
        daily = []
        for fname, months in fams.items():
            ctx = Context(df, vp, mp, months, "1990-01-01")
            res = ctx.run(st, NO_HEDGE, FIXED)
            m = metrics(res, mp)
            rows.append({"structure": st.name, "cycle": fname, **{k: m[k] for k in [
                "start", "ann_return_pct", "ann_vol_pct", "sharpe", "max_dd_pct_capital", "worst_quarter_pct"]}})
            daily.append(res.daily.diff().fillna(res.daily.iloc[0] - mp.capital))
        lad = pd.concat(daily, axis=1).fillna(0).sum(axis=1) / 3.0
        lad = lad[lad.index >= max(d.index[0] for d in daily)]
        eq = mp.capital + lad.cumsum()
        yrs = (eq.index[-1] - eq.index[0]).days / 365.25
        ann = (eq.iloc[-1] - mp.capital) / mp.capital / yrs
        vol = (eq.diff().dropna() / mp.capital).std() * np.sqrt(252)
        dd = ((eq.cummax() - eq) / mp.capital).max()
        rows.append({"structure": st.name, "cycle": "Ladder: 1/3 in each cycle", "start": eq.index[0].date(),
                     "ann_return_pct": 100 * ann, "ann_vol_pct": 100 * vol, "sharpe": ann / vol,
                     "max_dd_pct_capital": 100 * dd, "worst_quarter_pct": np.nan})
        eqs[st.name] = eq
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- live snapshot
def live_snapshot(ctx: Context) -> dict:
    """Status of the open position and indicative premium for a new 3M ATM put now."""
    df, vol, vp, mp = ctx.df, ctx.vol, ctx.vp, ctx.mp
    last = df.index[-1]
    S, r = float(df.ndx.iloc[-1]), float(df.rf.iloc[-1])
    a1, a3 = float(vol.atm1m.iloc[-1]), float(vol.atm3m.iloc[-1])
    out = {"as_of": str(last.date()), "ndx": S, "vxn": float(df.vxn.iloc[-1]), "atm_iv_1m": a1, "atm_iv_3m": a3,
           "ts_ratio": float(vol.ts_ratio.iloc[-1])}
    open_c = [c for c in ctx.cycles if c.open]
    if open_c:
        c = open_c[0]
        u = ctx.units(NAKED, NO_HEDGE)[-1]
        K = u.info["K1"]
        tau = (c.expiry - last).days / 365.0
        F = S * np.exp((r - mp.div_yield) * tau)
        sig = float(strike_vol(np.array([c.atm[-1]]), np.array([F]), K, np.array([tau]), vp)[0])
        out["open_position"] = {
            "entry": str(c.entry.date()), "expiry": str(c.expiry.date()), "strike": K,
            "premium_pts": u.info["prem1_mid"], "premium_usd_per_NQ": u.info["prem1_mid"] * NQ_MULT,
            "futures_now": F, "days_left": int(round(tau * 365)), "iv_now": sig,
            "put_value_now_pts": float(put_price(F, K, tau, r, sig)),
            "pnl_to_date_pts": float(u.ret.sum() * u.cycle.F0),
            "delta_now": float(-put_delta(F, K, tau, r, sig)),
            "intrinsic_pts": max(K - F, 0.0),
        }
    quotes = []
    for label, days in [("3-month (91d) ATM put", 91), ("Dec-2026 quarterly (to 2026-12-18)", (pd.Timestamp("2026-12-18") - last).days),
                        ("Mar-2027 quarterly (to 2027-03-19)", (pd.Timestamp("2027-03-19") - last).days)]:
        tau = days / 365.0
        F = S * np.exp((r - mp.div_yield) * tau)
        atm = float(atm_vol_for_tau(np.array([a1]), np.array([a3]), np.array([float(days)]))[0])
        p = float(put_price(F, F, tau, r, atm * vp.iv_scale))
        k10 = F * 0.9
        s10 = float(strike_vol(np.array([atm]), np.array([F]), k10, np.array([tau]), vp)[0])
        p10 = float(put_price(F, k10, tau, r, s10))
        quotes.append({"contract": label, "days": days, "futures": F, "atm_iv": atm, "atm_put_pts": p,
                       "atm_put_pct": p / F, "atm_put_usd_per_NQ": p * NQ_MULT,
                       "otm10_put_pts": p10, "spread10_credit_pts": p - p10, "otm10_iv": s10})
    out["indicative_quotes"] = quotes
    return out


CALENDARS = {"Mar/Jun/Sep/Dec": ((3, 6, 9, 12), "1986-03-01"),
             "Jan/Apr/Jul/Oct": ((1, 4, 7, 10), "1986-01-01"),
             "Feb/May/Aug/Nov": ((2, 5, 8, 11), "1986-01-01")}


def calendar_table(df: pd.DataFrame, vp: VolParams, mp: MarketParams):
    """Every sizing rule and hedge on all three 3-month roll calendars (timing-luck check)."""
    rows, runs = [], {}
    for cal, (months, start) in CALENDARS.items():
        ctx = Context(df, vp, mp, months, start)
        combos = [(st, NO_HEDGE, sz) for st in [NAKED, STRUCTURES[2]] for sz in SIZINGS]
        combos += [(NAKED, hd, FIXED) for hd in HEDGES[1:]]
        combos += [(BENCH, NO_HEDGE, FIXED)]
        for st, hd, sz in combos:
            res = ctx.run(st, hd, sz)
            runs[(cal, st.name, hd.name, sz.name)] = res
            m = metrics(res, mp)
            rows.append({"calendar": cal, "structure": st.name, "hedge": hd.name, "sizing": sz.name,
                         **{k: m[k] for k in ["start", "ann_return_pct", "ann_vol_pct", "sharpe",
                                              "max_dd_pct_capital", "worst_quarter_pct", "max_mult", "ruined"]}})
    return pd.DataFrame(rows), runs


def premium_after_outcome(pt: pd.DataFrame) -> pd.DataFrame:
    """Is the next premium richer after a losing quarter? (natural 'recovery' without upsizing)"""
    x = pt.copy()
    x["prev_loss"] = x.naked_pnl_pct_notional.shift(1) < 0
    x = x.iloc[1:]
    g = x.groupby("prev_loss")
    return pd.DataFrame({"rolls": g.size(), "avg_premium_pct": g.put_premium_pct.mean(),
                         "avg_atm_iv_pct": g.atm_iv_3m_pct.mean(),
                         "next_q_naked_pnl_pct": g.naked_pnl_pct_notional.mean(),
                         "next_q_win_rate_pct": g.naked_pnl_pct_notional.apply(lambda s: 100 * (s > 0).mean())}
                        ).rename(index={False: "after a winning quarter", True: "after a losing quarter"})


def vrp_stats(ctx: Context) -> dict:
    """Implied 3M ATM vol at entry vs realized vol over the following quarter (settled cycles)."""
    rows = []
    for c in ctx.cycles:
        if c.open:
            continue
        lr = np.diff(np.log(c.S))
        rv = np.sqrt((lr ** 2).sum() / c.tau[0])
        rows.append({"year": c.entry.year, "iv": c.atm[0], "rv": rv})
    x = pd.DataFrame(rows)
    x["gap"] = 100 * (x.iv - x.rv)
    dec = x.groupby(x.year // 10 * 10).gap.mean()
    return {"mean_gap": float(x.gap.mean()), "median_gap": float(x.gap.median()),
            "share_iv_above": float((x.gap > 0).mean()), "by_decade": {int(k): float(v) for k, v in dec.items()}}


# ----------------------------------------------------------------------------- USD ledger (drawdown-limited)
DD50_RECOVER = Sizing("Recover, 50% drawdown limit", "recover", dd_limit=0.5, dd_stress=0.45)
DD50_FIXED = Sizing("Fixed, 50% drawdown limit", "fixed", dd_limit=0.5, dd_stress=0.45)


def usd_ledger(ctx: Context, st: Structure, sz: Sizing, start: str) -> tuple[pd.DataFrame, dict]:
    """Quarter-by-quarter dollar ledger: premium kept when the put expires worthless, losses when it
    finishes in the money, and the cumulated loss still to win back (equity high minus equity)."""
    res = ctx.run(st, NO_HEDGE, sz, start)
    c = res.cycles.copy()
    rows, hwm = [], ctx.mp.capital
    for _, r in c.iterrows():
        pnl = r.pnl_usd
        if r.open:
            outcome = "open (marked to market)"
        elif r.S_T >= r.K1:
            outcome = "expired worthless"
        elif pnl >= 0:
            outcome = "in the money, still a profit"
        else:
            outcome = "in the money, loss"
        if not r.open:
            hwm = max(hwm, r.equity)
        rows.append({
            "entry": r.entry.date(), "expiry": r.expiry.date(), "status": "open" if r.open else "settled",
            "nq_contracts": round(r.nq_contracts, 2), "size_x": round(r.mult, 2),
            "limit_applied": "yes" if r.dd_capped else "",
            "premium_usd": round(r.premium_usd), "outcome": outcome,
            "profit_usd": round(pnl) if pnl >= 0 else None,
            "loss_usd": round(pnl) if pnl < 0 else None,
            "cum_loss_usd": round(min(0.0, r.equity - hwm)), "account_usd": round(r.equity),
        })
    led = pd.DataFrame(rows)
    s = led[led.status == "settled"]
    eq = res.daily
    mtm_dd = eq.cummax() - eq
    worst_i = s.cum_loss_usd.idxmin()
    summary = {
        "start_capital": ctx.mp.capital, "base_notional": ctx.mp.base_notional,
        "first_roll": str(s.entry.iloc[0]), "last_expiry": str(s.expiry.iloc[-1]), "quarters": len(s),
        "final_account": float(s.account_usd.iloc[-1]),
        "net_profit": float(s.account_usd.iloc[-1] - ctx.mp.capital),
        "profit_worthless": float(s.loc[s.outcome == "expired worthless", "profit_usd"].sum()),
        "n_worthless": int((s.outcome == "expired worthless").sum()),
        "profit_itm_small": float(s.loc[s.outcome == "in the money, still a profit", "profit_usd"].sum()),
        "n_itm_small": int((s.outcome == "in the money, still a profit").sum()),
        "losses": float(s.loss_usd.sum()), "n_losses": int(s.loss_usd.notna().sum()),
        "avg_profit_worthless": float(s.loc[s.outcome == "expired worthless", "profit_usd"].mean()),
        "worst_quarter_loss": float(s.loss_usd.min()),
        "deepest_cum_loss": float(s.cum_loss_usd.min()), "deepest_cum_loss_at": str(s.expiry[worst_i]),
        "deepest_mtm_loss": float(-mtm_dd.max()), "deepest_mtm_loss_on": str(mtm_dd.idxmax().date()),
        "deepest_mtm_dd_pct": float(100 * ((eq.cummax() - eq) / eq.cummax()).max()),
        "deepest_mtm_dd_on": str(((eq.cummax() - eq) / eq.cummax()).idxmax().date()),
        "max_size_x": float(s.size_x.max()), "quarters_limited": int((s.limit_applied == "yes").sum()),
    }
    # longest stretch below the equity high, in quarters
    run = best = 0
    for v in s.cum_loss_usd:
        run = run + 1 if v < 0 else 0
        best = max(best, run)
    summary["longest_underwater_q"] = best
    return led, summary


def ledger_by_year(led: pd.DataFrame) -> pd.DataFrame:
    """Dollar ledger summed by expiry year (settled quarters only)."""
    x = led[led.status == "settled"].copy()
    x["year"] = pd.to_datetime(x.expiry).dt.year
    g = x.groupby("year")
    out = pd.DataFrame({
        "quarters": g.size(),
        "expired_worthless": g.outcome.apply(lambda s: int((s == "expired worthless").sum())),
        "profit_worthless_usd": g.apply(lambda d: d.loc[d.outcome == "expired worthless", "profit_usd"].sum(),
                                        include_groups=False),
        "profit_itm_usd": g.apply(lambda d: d.loc[d.outcome == "in the money, still a profit", "profit_usd"].sum(),
                                  include_groups=False),
        "losses_usd": g.loss_usd.sum(),
        "worst_cum_loss_usd": g.cum_loss_usd.min(),
        "account_end_usd": g.account_usd.last(),
    })
    return out.round(0)


def usd_scenario(df: pd.DataFrame, vp: VolParams, mp: MarketParams, start: str = "2008-01-01") -> dict:
    """Start in 2008 with a 50% drawdown limit: ledgers and summaries (plus checks on other calendars)."""
    ctx = Context(df, vp, mp)
    led, sm = usd_ledger(ctx, NAKED, DD50_RECOVER, start)
    led_fx, sm_fx = usd_ledger(ctx, NAKED, DD50_FIXED, start)
    _, sm_nolim = usd_ledger(ctx, NAKED, RECOVER, start)
    cal_rows = []
    for cname, (months, cstart) in CALENDARS.items():
        cctx = ctx if months == (3, 6, 9, 12) else Context(df, vp, mp, months, cstart)
        for sz in [DD50_RECOVER, DD50_FIXED, RECOVER]:
            _, s2 = usd_ledger(cctx, NAKED, sz, start)
            cal_rows.append({"calendar": cname, "sizing": sz.name, "first_roll": s2["first_roll"],
                             "final_account": s2["final_account"], "deepest_cum_loss": s2["deepest_cum_loss"],
                             "deepest_mtm_dd_pct": s2["deepest_mtm_dd_pct"], "deepest_mtm_dd_on": s2["deepest_mtm_dd_on"],
                             "max_size_x": s2["max_size_x"]})
    return {"ledger": led, "summary": sm, "ledger_fixed": led_fx, "summary_fixed": sm_fx,
            "summary_no_limit": sm_nolim, "calendars": pd.DataFrame(cal_rows), "by_year": ledger_by_year(led),
            "by_year_fixed": ledger_by_year(led_fx)}


# ----------------------------------------------------------------------------- recovery campaigns ($ base, no limit)
def recovery_campaigns(df: pd.DataFrame, vp: VolParams, mp: MarketParams, start: str = "2008-01-01",
                       base: float = 100_000.0, months=(3, 6, 9, 12), cycle_start: str = "1986-03-01",
                       sizing: Sizing = RECOVER, structure: Structure = NAKED, hedge: Hedge = NO_HEDGE,
                       ctx: Context | None = None) -> dict:
    """The recovery rule with no capital or drawdown limit, from `start`, on a fixed base notional.

    Every quarter sells ATM puts on `base` of NQ notional. After a loss the next sale is sized so that,
    if it expires out of the money, its premium repays the whole cumulated loss plus the normal
    quarter's premium. Profits are not reinvested. Capital is treated as unlimited, so nothing caps the
    size: the worst cumulated loss is the capital the rule needs.
    """
    big = replace(mp, capital=1e12, base_notional=base)
    if ctx is None:
        ctx = Context(df, vp, big, months, cycle_start)
    res = ctx.run(structure, hedge, sizing, start)
    units = {u.cycle.entry: u for u in ctx.units(structure, hedge)}
    spread = structure.long_otm is not None
    C0 = big.capital
    eq = res.daily - C0                       # cumulative P&L in USD, daily marks
    rows, hwm = [], 0.0
    for _, r in res.cycles.iterrows():
        u = units[r.entry]
        pnl = r.pnl_usd
        cum = r.equity - C0
        days = eq[(eq.index >= r.entry) & (eq.index <= min(r.expiry, eq.index[-1]))]
        worst_mtm = min(0.0, float(days.min()) - hwm)
        if r.open:
            outcome = "open (marked to market)"
        elif r.S_T >= r.K1:
            outcome = "expired OTM"
        elif pnl >= 0:
            outcome = "ITM, still a profit"
        else:
            outcome = "ITM, loss"
        # capital to carry this quarter: a spread's max loss is its margin; a naked put needs ~10% of
        # notional on top of its marked-to-market loss
        margin = r.mult * base * u.margin_frac
        deficit_before = r.deficit_before
        need = deficit_before + margin if spread else -worst_mtm + margin
        hedge_pnl_usd = r.mult * base * u.info.get("hedge_pnl", 0.0) / u.cycle.F0
        if not r.open:
            hwm = max(hwm, cum)
        rows.append({
            "entry": r.entry.date(), "expiry": r.expiry.date(), "status": "open" if r.open else "settled",
            "normal_pnl_if_otm_usd": round(base * u.premium_frac),
            "size_x": round(r.mult, 2), "notional_usd": round(r.notional),
            "premium_usd": round(r.premium_usd), "outcome": outcome, "pnl_usd": round(pnl),
            "cum_loss_usd": round(min(0.0, cum - hwm)), "worst_cum_loss_in_quarter_usd": round(worst_mtm),
            "total_pnl_usd": round(cum), "hedge_pnl_usd": round(hedge_pnl_usd),
            "payout_usd": round(-r.mult * base * (u.info["payoff"] if not r.open else 0.0) / u.cycle.F0),
            "hedge_cost_usd": round(-r.mult * base * u.info.get("hedge_cost", 0.0) / u.cycle.F0),
            "capital_needed_usd": round(need),
        })
    led = pd.DataFrame(rows)

    # campaigns: from a losing quarter at a high until the loss is fully won back
    camps, cur = [], None
    for i, r in led.iterrows():
        before = 0.0 if i == 0 else led.cum_loss_usd[i - 1]
        if cur is None and before == 0 and (r.pnl_usd < 0 or r.cum_loss_usd < 0):
            cur = {"started": r.entry, "quarters": 0, "losing_quarters": 0, "worst_cum_loss_usd": 0.0,
                   "worst_cum_loss_mtm_usd": 0.0, "max_size_x": 0.0, "max_notional_usd": 0.0}
        if cur is not None:
            cur["quarters"] += 1
            cur["losing_quarters"] += int(r.pnl_usd < 0)
            cur["worst_cum_loss_usd"] = min(cur["worst_cum_loss_usd"], r.cum_loss_usd)
            cur["worst_cum_loss_mtm_usd"] = min(cur["worst_cum_loss_mtm_usd"], r.worst_cum_loss_in_quarter_usd)
            cur["max_size_x"] = max(cur["max_size_x"], r.size_x)
            cur["max_notional_usd"] = max(cur["max_notional_usd"], r.notional_usd)
            if r.status == "open":
                cur["won_back"] = "still open"
                camps.append(cur)
                cur = None
            elif r.cum_loss_usd == 0:
                cur["won_back"] = str(r.expiry)
                cur["recovery_quarter_pnl_usd"] = r.pnl_usd
                camps.append(cur)
                cur = None
    if cur is not None:
        cur["won_back"] = "not yet"
        camps.append(cur)
    camp = pd.DataFrame(camps)

    s = led[led.status == "settled"]
    otm = s[s.outcome == "expired OTM"]
    normal = otm[otm.size_x <= 1.0001]
    i_worst = s.cum_loss_usd.idxmin()
    i_mtm = led.worst_cum_loss_in_quarter_usd.idxmin()
    summary = {
        "base_notional": base, "first_roll": str(s.entry.iloc[0]), "last_expiry": str(s.expiry.iloc[-1]),
        "quarters": len(s), "n_otm": len(otm), "n_itm_profit": int((s.outcome == "ITM, still a profit").sum()),
        "n_losses": int((s.pnl_usd < 0).sum()),
        "base_premium_avg": float(s.normal_pnl_if_otm_usd.mean()), "base_premium_min": float(s.normal_pnl_if_otm_usd.min()),
        "base_premium_max": float(s.normal_pnl_if_otm_usd.max()),
        "base_premium_min_at": str(s.entry[s.normal_pnl_if_otm_usd.idxmin()]),
        "base_premium_max_at": str(s.entry[s.normal_pnl_if_otm_usd.idxmax()]),
        "normal_otm_pnl_avg": float(normal.pnl_usd.mean()), "normal_otm_pnl_min": float(normal.pnl_usd.min()),
        "normal_otm_pnl_max": float(normal.pnl_usd.max()), "n_normal_otm": len(normal),
        "otm_pnl_total": float(otm.pnl_usd.sum()), "loss_total": float(s.loc[s.pnl_usd < 0, "pnl_usd"].sum()),
        "total_pnl": float(s.total_pnl_usd.iloc[-1]),
        "total_pnl_per_year": float(s.total_pnl_usd.iloc[-1]) / ((pd.Timestamp(s.expiry.iloc[-1]) - pd.Timestamp(s.entry.iloc[0])).days / 365.25),
        "worst_cum_loss": float(s.cum_loss_usd.min()), "worst_cum_loss_at": str(s.expiry[i_worst]),
        "worst_cum_loss_mtm": float(led.worst_cum_loss_in_quarter_usd.min()),
        "worst_cum_loss_mtm_quarter": f"{led.entry[i_mtm]} to {led.expiry[i_mtm]}",
        "worst_quarter_loss": float(s.pnl_usd.min()),
        "max_size_x": float(s.size_x.max()), "max_notional": float(s.notional_usd.max()),
        "campaigns": len(camp), "capital_needed": float(led.capital_needed_usd.max()),
        "capital_needed_at": str(led.entry[led.capital_needed_usd.idxmax()]),
        "hedge_pnl_total": float(s.hedge_pnl_usd.sum()),
        "max_campaign_quarters": int(camp.loc[camp.won_back.astype(str).str[:2] == "20", "quarters"].fillna(0).max()
                                     if (camp.won_back.astype(str).str[:2] == "20").any() else 0)
        if len(camp) else 0,
    }
    # Calmar ratio: average annual P&L / largest peak-to-trough drawdown of the daily marked P&L (settled period).
    # Profits are not reinvested, so both are in dollars and the ratio does not depend on the account size.
    eqs = eq[eq.index <= res.cycles.loc[~res.cycles.open, "expiry"].max()]
    yrs = (eqs.index[-1] - eqs.index[0]).days / 365.25
    max_dd = float((eqs.cummax().clip(lower=0) - eqs).max())
    summary["max_drawdown"] = max_dd
    summary["calmar"] = float(eqs.iloc[-1]) / yrs / max_dd if max_dd > 0 else float("nan")
    return {"ledger": led, "campaigns": camp, "summary": summary, "run": res}


def campaigns_by_calendar(df: pd.DataFrame, vp: VolParams, mp: MarketParams, start: str = "2008-01-01",
                          base: float = 100_000.0) -> pd.DataFrame:
    rows = []
    for cname, (months, cstart) in CALENDARS.items():
        out = recovery_campaigns(df, vp, mp, start, base, months, cstart)
        sm = out["summary"]
        rows.append({"calendar": cname, "first_roll": sm["first_roll"], "total_pnl": sm["total_pnl"],
                     "worst_cum_loss": sm["worst_cum_loss"], "worst_cum_loss_mtm": sm["worst_cum_loss_mtm"],
                     "max_size_x": sm["max_size_x"], "max_notional": sm["max_notional"]})
    return pd.DataFrame(rows)


def campaign_by_year(led: pd.DataFrame) -> pd.DataFrame:
    """Recovery-rule ledger summed by expiry year (settled quarters)."""
    x = led[led.status == "settled"].copy()
    x["year"] = pd.to_datetime(x.expiry).dt.year
    g = x.groupby("year")
    return pd.DataFrame({
        "quarters": g.size(),
        "otm_quarters": g.outcome.apply(lambda v: int((v == "expired OTM").sum())),
        "avg_normal_pnl_if_otm_usd": g.normal_pnl_if_otm_usd.mean(),
        "pnl_otm_quarters_usd": g.apply(lambda d: d.loc[d.outcome == "expired OTM", "pnl_usd"].sum(), include_groups=False),
        "pnl_other_usd": g.apply(lambda d: d.loc[d.outcome != "expired OTM", "pnl_usd"].sum(), include_groups=False),
        "worst_cum_loss_usd": g.cum_loss_usd.min(),
        "worst_cum_loss_any_day_usd": g.worst_cum_loss_in_quarter_usd.min(),
        "max_notional_usd": g.notional_usd.max(),
        "total_pnl_end_usd": g.total_pnl_usd.last(),
    }).round(0)


# variants for the 2008 campaign study: (id, label, structure, hedge)
SPREAD10 = STRUCTURES[2]
CAMPAIGN_VARIANTS = [
    ("naked", "Naked ATM put", NAKED, NO_HEDGE),
    ("spread10", "ATM put + long put 10% lower", SPREAD10, NO_HEDGE),
    ("naked_h25", "Naked + delta hedge below -2.5%", NAKED, Hedge("hedge below -2.5%", "itm", itm_trigger=0.025)),
    ("naked_h5", "Naked + delta hedge below -5%", NAKED, Hedge("hedge below -5%", "itm", itm_trigger=0.05)),
    ("naked_h25_latch", "Naked + delta hedge from -2.5% to expiry", NAKED,
     Hedge("hedge from -2.5% to expiry", "itm_latch", itm_trigger=0.025)),
    ("naked_h5_latch", "Naked + delta hedge from -5% to expiry", NAKED,
     Hedge("hedge from -5% to expiry", "itm_latch", itm_trigger=0.05)),
    ("spread10_h5", "Spread -10% + delta hedge below -5%", SPREAD10, Hedge("hedge below -5%", "itm", itm_trigger=0.05)),
]


def campaign_variants(df: pd.DataFrame, vp: VolParams, mp: MarketParams, start: str = "2008-01-01",
                      base: float = 100_000.0) -> dict:
    """Recovery rule and fixed size for each structure / hedge variant, same 2008 start and $100k base."""
    big = replace(mp, capital=1e12, base_notional=base)
    ctx = Context(df, vp, big)
    out, rows = {}, []
    for vid, label, st, hd in CAMPAIGN_VARIANTS:
        rec = recovery_campaigns(df, vp, mp, start, base, sizing=RECOVER, structure=st, hedge=hd, ctx=ctx)
        fx = recovery_campaigns(df, vp, mp, start, base, sizing=FIXED, structure=st, hedge=hd, ctx=ctx)
        out[vid] = {"label": label, "recover": rec, "fixed": fx}
        a, b = rec["summary"], fx["summary"]
        rows.append({"variant": vid, "label": label,
                     "normal_pnl_if_otm": a["base_premium_avg"], "total_pnl": a["total_pnl"],
                     "total_pnl_per_year": a["total_pnl_per_year"], "worst_cum_loss": a["worst_cum_loss"],
                     "worst_cum_loss_at": a["worst_cum_loss_at"], "worst_cum_loss_mtm": a["worst_cum_loss_mtm"],
                     "worst_cum_loss_mtm_quarter": a["worst_cum_loss_mtm_quarter"], "max_size_x": a["max_size_x"],
                     "max_notional": a["max_notional"], "capital_needed": a["capital_needed"],
                     "campaigns": a["campaigns"], "max_campaign_quarters": a["max_campaign_quarters"],
                     "n_otm": a["n_otm"], "n_losses": a["n_losses"], "hedge_pnl_total": a["hedge_pnl_total"],
                     "fixed_total_pnl": b["total_pnl"], "fixed_worst_cum_loss": b["worst_cum_loss"],
                     "fixed_worst_cum_loss_mtm": b["worst_cum_loss_mtm"],
                     "max_drawdown": a["max_drawdown"], "calmar": a["calmar"],
                     "fixed_max_drawdown": b["max_drawdown"], "fixed_calmar": b["calmar"]})
    return {"variants": out, "table": pd.DataFrame(rows)}


def campaign_variant_robustness(df: pd.DataFrame, vp: VolParams, mp: MarketParams, base: float = 100_000.0,
                                starts=("2008-01-01", "1990-01-01")) -> pd.DataFrame:
    """Worst day and profit per year of every variant on all three roll calendars and two start years."""
    big = replace(mp, capital=1e12, base_notional=base)
    rows = []
    for cname, (months, cstart) in CALENDARS.items():
        ctx = Context(df, vp, big, months, cstart)
        for start in starts:
            for vid, label, st, hd in CAMPAIGN_VARIANTS:
                sm = recovery_campaigns(df, vp, mp, start, base, structure=st, hedge=hd, ctx=ctx)["summary"]
                rows.append({"variant": vid, "label": label, "calendar": cname, "start_year": int(start[:4]),
                             "first_roll": sm["first_roll"], "total_pnl_per_year": sm["total_pnl_per_year"],
                             "worst_cum_loss": sm["worst_cum_loss"], "worst_cum_loss_mtm": sm["worst_cum_loss_mtm"],
                             "max_size_x": sm["max_size_x"], "capital_needed": sm["capital_needed"]})
    return pd.DataFrame(rows)


def hedge_rebound_analysis(df: pd.DataFrame, vp: VolParams, mp: MarketParams, hedge: Hedge,
                           start: str = "2008-01-01", base: float = 100_000.0) -> dict:
    """What a trigger hedge did, quarter by quarter, per $base of notional (no sizing), versus the naked put.

    Quarters are grouped by what NQ did after falling through the trigger: stayed down, recovered part
    of the way, or rebounded above the strike (the case where a short-futures hedge hurts)."""
    big = replace(mp, capital=1e12, base_notional=base)
    ctx = Context(df, vp, big)
    rows = []
    for a, b in zip(ctx.units(NAKED, NO_HEDGE), ctx.units(NAKED, hedge)):
        c = a.cycle
        if c.entry < pd.Timestamp(start):
            continue
        K = a.info["K1"]
        trig = K * (1 - hedge.itm_trigger)
        hit = c.F < trig
        low, fT = float(c.F.min()), float(c.F[-1])
        if not hit.any():
            cls = "hedge never switched on"
        elif c.open:
            cls = "open quarter"
        elif fT >= K:
            cls = "fell through the trigger, then rebounded above the strike"
        elif fT >= trig:
            cls = "fell through the trigger, recovered part of the way"
        else:
            cls = "fell through the trigger and stayed down"
        k = base / c.F0
        rows.append({
            "entry": c.entry.date(), "expiry": c.expiry.date(), "case": cls,
            "first_hedge_day": str(c.dates[int(np.argmax(hit))].date()) if hit.any() else "",
            "low_vs_strike_pct": round(100 * (low / K - 1), 2), "expiry_vs_strike_pct": round(100 * (fT / K - 1), 2),
            "rebound_from_low_pct": round(100 * (fT / low - 1), 2),
            "max_short_futures_usd": round(b.info["hedge_max"] * c.F0 * k),
            "premium_usd": round(b.credit * k),
            "payout_usd": round(-(b.info["payoff"] if not c.open else 0.0) * k),
            "hedge_pnl_usd": round(b.info["hedge_pnl"] * k), "hedge_cost_usd": round(-b.info["hedge_cost"] * k),
            "hedged_pnl_usd": round(b.ret.sum() * base), "naked_pnl_usd": round(a.ret.sum() * base),
        })
    q = pd.DataFrame(rows)
    q["hedge_effect_usd"] = q.hedged_pnl_usd - q.naked_pnl_usd
    settled = q[q.case != "open quarter"]
    order = ["hedge never switched on", "fell through the trigger and stayed down",
             "fell through the trigger, recovered part of the way",
             "fell through the trigger, then rebounded above the strike"]
    g = settled.groupby("case")
    summary = pd.DataFrame({
        "quarters": g.size(), "naked_pnl_usd": g.naked_pnl_usd.sum(), "hedged_pnl_usd": g.hedged_pnl_usd.sum(),
        "hedge_effect_usd": g.hedge_effect_usd.sum(), "avg_effect_usd": g.hedge_effect_usd.mean().round(0),
        "worst_effect_usd": g.hedge_effect_usd.min(), "best_effect_usd": g.hedge_effect_usd.max(),
    }).reindex(order).reset_index()
    tot = {"case": "all quarters", "quarters": len(settled), "naked_pnl_usd": settled.naked_pnl_usd.sum(),
           "hedged_pnl_usd": settled.hedged_pnl_usd.sum(), "hedge_effect_usd": settled.hedge_effect_usd.sum(),
           "avg_effect_usd": round(settled.hedge_effect_usd.mean()), "worst_effect_usd": settled.hedge_effect_usd.min(),
           "best_effect_usd": settled.hedge_effect_usd.max()}
    summary = pd.concat([summary, pd.DataFrame([tot])], ignore_index=True)
    return {"quarters": q, "summary": summary}


def pnl_breakdown(led: pd.DataFrame) -> pd.DataFrame:
    """Premium kept, put payouts, hedge P&L and hedge costs by expiry year (settled quarters)."""
    x = led[led.status == "settled"].copy()
    x["year"] = pd.to_datetime(x.expiry).dt.year
    g = x.groupby("year")
    out = pd.DataFrame({
        "premium_usd": g.premium_usd.sum(), "payout_usd": g.payout_usd.sum(), "hedge_pnl_usd": g.hedge_pnl_usd.sum(),
        "hedge_cost_usd": g.hedge_cost_usd.sum(), "pnl_usd": g.pnl_usd.sum(),
        "worst_cum_loss_any_day_usd": g.worst_cum_loss_in_quarter_usd.min(), "max_size_x": g.size_x.max(),
    })
    tot = out.sum(numeric_only=True)
    tot["worst_cum_loss_any_day_usd"] = out.worst_cum_loss_any_day_usd.min()
    tot["max_size_x"] = out.max_size_x.max()
    out.loc["total"] = tot
    return out


H5_LATCH = Hedge("hedge from -5% to expiry", "itm_latch", itm_trigger=0.05)


def equal_risk_comparison(df: pd.DataFrame, vp: VolParams, mp: MarketParams, hedge: Hedge = H5_LATCH,
                          structure: Structure = NAKED, starts=("2008-01-01", "1990-01-01"),
                          base: float = 100_000.0) -> pd.DataFrame:
    """Recovery rule versus a larger FIXED size scaled to the same worst day, on every calendar and start."""
    big = replace(mp, capital=1e12, base_notional=base)
    rows = []
    for cname, (months, cstart) in CALENDARS.items():
        ctx = Context(df, vp, big, months, cstart)
        for st_ in starts:
            r = recovery_campaigns(df, vp, mp, st_, base, sizing=RECOVER, structure=structure, hedge=hedge, ctx=ctx)["summary"]
            f = recovery_campaigns(df, vp, mp, st_, base, sizing=FIXED, structure=structure, hedge=hedge, ctx=ctx)["summary"]
            k = r["worst_cum_loss_mtm"] / f["worst_cum_loss_mtm"]
            rows.append({"test": f"from {st_[:4]}, {cname}", "start_year": int(st_[:4]), "calendar": cname,
                         "recovery_pnl_per_year": r["total_pnl_per_year"], "recovery_worst_day": r["worst_cum_loss_mtm"],
                         "recovery_capital_needed": r["capital_needed"], "recovery_max_size_x": r["max_size_x"],
                         "fixed_pnl_per_year": f["total_pnl_per_year"], "fixed_worst_day": f["worst_cum_loss_mtm"],
                         "fixed_capital_needed": f["capital_needed"],
                         "fixed_multiple_same_worst_day": k, "fixed_same_risk_pnl_per_year": k * f["total_pnl_per_year"],
                         "fixed_same_risk_capital": k * f["capital_needed"]})
    return pd.DataFrame(rows)



def calmar_by_test(df: pd.DataFrame, vp: VolParams, mp: MarketParams, base: float = 100_000.0,
                   starts=("2008-01-01", "1990-01-01")) -> pd.DataFrame:
    """Calmar ratio of the naked put and the -5% hedge, recovery rule and fixed size, every calendar and start."""
    big = replace(mp, capital=1e12, base_notional=base)
    rows = []
    for cname, (months, cstart) in CALENDARS.items():
        ctx = Context(df, vp, big, months, cstart)
        for st_ in starts:
            for vname, hd in [("Naked ATM put", NO_HEDGE), ("Hedge from -5% to expiry", H5_LATCH)]:
                for sz in [RECOVER, FIXED]:
                    sm = recovery_campaigns(df, vp, mp, st_, base, sizing=sz, structure=NAKED, hedge=hd, ctx=ctx)["summary"]
                    rows.append({"variant": vname, "sizing": "Recovery rule" if sz is RECOVER else "Fixed size",
                                 "start_year": int(st_[:4]), "calendar": cname,
                                 "pnl_per_year": sm["total_pnl"] / ((pd.Timestamp(sm["last_expiry"]) - pd.Timestamp(sm["first_roll"])).days / 365.25),
                                 "max_drawdown": sm["max_drawdown"], "calmar": sm["calmar"]})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- reinvesting after successful series
def run_reinvest(units: list[UnitCycle], recover: bool, capital: float, base_frac: float, reinvest: bool,
                 up_filter: bool = False, recover_when: str = "always") -> dict:
    """Account-level simulation. Base notional = base_frac x account; with `reinvest` the base is reset to
    base_frac x equity whenever a quarter ends at a new equity high (a series fully won back), and stays
    fixed during a losing series. Margin (u.margin_frac of notional) caps the size; equity <= 0 is ruin."""
    E = hwm = capital
    base = base_frac * capital
    pieces, rows, ruined, prev_pnl = [], [], None, 0.0
    for u in units:
        c = u.cycle
        at_high = E >= hwm - 1e-6
        if reinvest and at_high:
            base = base_frac * E
        deficit = max(0.0, hwm - E)
        m = 1.0 + deficit / (base * max(u.premium_frac, 1e-4)) if recover else 1.0
        if recover and _wait_to_recover(recover_when, c, prev_pnl):
            m = 1.0
        m = max(0.0, min(m, E / (base * u.margin_frac) if E > 0 else 0.0))
        if up_filter and not c.prev_up:
            m = 0.0
        eq = E + np.cumsum(m * base * u.ret)
        if (eq <= 0).any():
            k = int(np.argmax(eq <= 0))
            eq, ruined = eq[: k + 1], c.dates[k]
        pieces.append(pd.Series(eq, index=c.dates[: len(eq)]))
        rows.append({"entry": c.entry, "expiry": c.expiry, "open": c.open, "base": base, "mult": m,
                     "notional": m * base, "equity": eq[-1]})
        prev_pnl = eq[-1] - E
        E = eq[-1]
        if not c.open:
            hwm = max(hwm, E)
        if ruined is not None:
            break
    daily = pd.concat(pieces).groupby(level=0).last()
    cyc = pd.DataFrame(rows)
    last = cyc.loc[~cyc.open, "expiry"].max() if ruined is None else ruined
    d = daily[daily.index <= last]
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    final = float(d.iloc[-1])
    cagr = (final / capital) ** (1 / yrs) - 1 if final > 0 else -1.0
    dd_pct = float(((d.cummax() - d) / d.cummax()).max())
    dd_usd = float((d.cummax() - d).max())
    return {"final_equity": final, "cagr": cagr, "max_dd_pct": dd_pct, "max_dd_usd": dd_usd,
            "calmar": cagr / dd_pct if dd_pct > 0 else np.nan,
            "simple_return": (final - capital) / capital / yrs, "dollar_calmar": (final - capital) / yrs / dd_usd,
            "max_notional": float(cyc.notional.max()), "max_mult": float(cyc.mult.max()),
            "final_base": float(cyc.base.iloc[-1]), "ruined": str(ruined.date()) if ruined is not None else "",
            "years": yrs, "daily": d, "cycles": cyc}


def reinvest_study(df: pd.DataFrame, vp: VolParams, mp: MarketParams, capital: float = 100_000.0,
                   base_fracs=(0.5, 1.0, 1.5, 2.0), starts=("2008-01-01", "1990-01-01")) -> pd.DataFrame:
    """Calmar with and without reinvesting, for the naked put and the -5% hedge, recovery rule and fixed size."""
    rows = []
    for cname, (months, cstart) in CALENDARS.items():
        ctx = Context(df, vp, replace(mp, capital=capital, base_notional=capital), months, cstart)
        for vname, hd in [("Naked ATM put", NO_HEDGE), ("Hedge from -5% to expiry", H5_LATCH)]:
            units_all = ctx.units(NAKED, hd)
            for st_ in starts:
                units = [u for u in units_all if u.cycle.entry >= pd.Timestamp(st_)]
                for recover in (True, False):
                    for bf in base_fracs:
                        for reinvest in (False, True):
                            r = run_reinvest(units, recover, capital, bf, reinvest)
                            rows.append({"variant": vname, "sizing": "Recovery rule" if recover else "Fixed size",
                                         "start_year": int(st_[:4]), "calendar": cname, "base_x_account": bf,
                                         "reinvest": reinvest, **{k: v for k, v in r.items() if k not in ("daily", "cycles")}})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- improvement ideas for the -5% hedge
def run_switch(units: list[UnitCycle], recover: bool, capital: float, base_frac: float, reinvest: bool,
               alt_units: list[UnitCycle] | None = None, dd_on: float = np.inf, dd_off: float = 0.0,
               market_dd: list[float] | None = None) -> dict:
    """Like run_reinvest, plus a regime switch: when the account is more than `dd_on` below its high at a roll,
    hold `alt_units` (e.g. long NQ futures + a protective put, 1x the base, no recovery sizing) until the
    drawdown is back within `dd_off`; then resume selling puts (recovery sizing picks up the remaining loss)."""
    E = hwm = capital
    base = base_frac * capital
    pieces, rows, ruined, mode = [], [], None, "puts"
    for i, u in enumerate(units):
        c = u.cycle
        dd = (hwm - E) / hwm if hwm > 0 else 0.0
        if market_dd is not None:      # switch on the Nasdaq-100's own drawdown instead of the account's
            dd = market_dd[i]
        if alt_units is not None:
            if mode == "puts" and dd > dd_on:
                mode = "alt"
            elif mode == "alt" and dd <= dd_off:
                mode = "puts"
        if reinvest and E >= hwm - 1e-6:
            base = base_frac * E
        if mode == "alt":
            uu, m = alt_units[i], 1.0
        else:
            uu = u
            deficit = max(0.0, hwm - E)
            m = 1.0 + deficit / (base * max(u.premium_frac, 1e-4)) if recover else 1.0
        m = max(0.0, min(m, E / (base * uu.margin_frac) if E > 0 else 0.0))
        eq = E + np.cumsum(m * base * uu.ret)
        if (eq <= 0).any():
            k = int(np.argmax(eq <= 0))
            eq, ruined = eq[: k + 1], c.dates[k]
        pieces.append(pd.Series(eq, index=c.dates[: len(eq)]))
        rows.append({"entry": c.entry, "expiry": c.expiry, "open": c.open, "mode": mode, "base": base, "mult": m,
                     "equity": eq[-1]})
        E = eq[-1]
        if not c.open:
            hwm = max(hwm, E)
        if ruined is not None:
            break
    daily = pd.concat(pieces).groupby(level=0).last()
    cyc = pd.DataFrame(rows)
    last = cyc.loc[~cyc.open, "expiry"].max() if ruined is None else ruined
    d = daily[daily.index <= last]
    yrs = (d.index[-1] - d.index[0]).days / 365.25
    final = float(d.iloc[-1])
    cagr = (final / capital) ** (1 / yrs) - 1 if final > 0 else -1.0
    dd_pct = float(((d.cummax() - d) / d.cummax()).max())
    return {"final_equity": final, "cagr": cagr, "max_dd_pct": dd_pct, "calmar": cagr / dd_pct if dd_pct > 0 else np.nan,
            "alt_quarters": int((cyc["mode"] == "alt").sum()), "max_mult": float(cyc.mult.max()),
            "ruined": str(ruined.date()) if ruined is not None else "", "cycles": cyc, "daily": d}


IMPROVEMENTS = [
    # id, label, structure, hedge, switch (alt structure, dd_on, dd_off) or None
    ("base", "-5% hedge (baseline)", NAKED, H5_LATCH, None),
    ("call5", "+ sell call 5% above", Structure("put + call 5%", short_call_otm=0.05), H5_LATCH, None),
    ("call10", "+ sell call 10% above", Structure("put + call 10%", short_call_otm=0.10), H5_LATCH, None),
    ("put15", "+ buy put 15% below", Structure("put spread -15%", long_otm=0.15), H5_LATCH, None),
    ("put20", "+ buy put 20% below", Structure("put spread -20%", long_otm=0.20), H5_LATCH, None),
    ("call10_put20", "+ sell call 10% above, buy put 20% below",
     Structure("put + call 10% + put -20%", long_otm=0.20, short_call_otm=0.10), H5_LATCH, None),
    ("switch40_put", "after a 40% drawdown: long NQ + put 10% below", NAKED, H5_LATCH,
     (Structure("long NQ + put -10%", long_otm=0.10, kind="protected_long"), 0.40, 0.20)),
    ("switch40_bare", "after a 40% drawdown: long NQ, no put", NAKED, H5_LATCH,
     (Structure("long NQ", kind="protected_long"), 0.40, 0.20)),
    ("switch25_put", "after a 25% drawdown: long NQ + put 10% below", NAKED, H5_LATCH,
     (Structure("long NQ + put -10%", long_otm=0.10, kind="protected_long"), 0.25, 0.10)),
    ("mkt40_put", "NQ 40% below its 52-week high: long NQ + put 10% below", NAKED, H5_LATCH,
     (Structure("long NQ + put -10%", long_otm=0.10, kind="protected_long"), 0.40, 0.20, "market")),
    ("mkt40_bare", "NQ 40% below its 52-week high: long NQ, no put", NAKED, H5_LATCH,
     (Structure("long NQ", kind="protected_long"), 0.40, 0.20, "market")),
    ("mkt30_put", "NQ 30% below its 52-week high: long NQ + put 10% below", NAKED, H5_LATCH,
     (Structure("long NQ + put -10%", long_otm=0.10, kind="protected_long"), 0.30, 0.15, "market")),
]


def improvement_study(df: pd.DataFrame, vp: VolParams, mp: MarketParams, capital: float = 100_000.0,
                      base_frac: float = 1.0, reinvest: bool = True, starts=("2008-01-01", "1990-01-01")) -> pd.DataFrame:
    rows = []
    for cname, (months, cstart) in CALENDARS.items():
        ctx = Context(df, vp, replace(mp, capital=capital, base_notional=capital), months, cstart)
        ndx_peak = df.ndx.rolling(252, min_periods=1).max()   # the market's drawdown from its 52-week high
        for vid, label, st, hd, sw in IMPROVEMENTS:
            main_all = ctx.units(st, hd)
            alt_all = ctx.units(sw[0], NO_HEDGE) if sw else None
            mkt_all = [1 - df.ndx.loc[u.cycle.entry] / ndx_peak.loc[u.cycle.entry] for u in main_all]
            for st_ in starts:
                keep = [i for i, u in enumerate(main_all) if u.cycle.entry >= pd.Timestamp(st_)]
                units = [main_all[i] for i in keep]
                alt = [alt_all[i] for i in keep] if sw else None
                mkt = [mkt_all[i] for i in keep] if (sw and len(sw) > 3 and sw[3] == "market") else None
                for recover in (True, False):
                    r = run_switch(units, recover, capital, base_frac, reinvest, alt,
                                   sw[1] if sw else np.inf, sw[2] if sw else 0.0, mkt)
                    rows.append({"idea": vid, "label": label, "sizing": "Recovery rule" if recover else "Fixed size",
                                 "start_year": int(st_[:4]), "calendar": cname,
                                 **{k: v for k, v in r.items() if k not in ("cycles", "daily")}})
    return pd.DataFrame(rows)



def improvement_summary(t: pd.DataFrame) -> pd.DataFrame:
    """One row per idea and sizing: medians across the six tests, worst drawdown and wipe-outs."""
    rows = []
    for (idea, sizing), g in t.groupby(["idea", "sizing"], sort=False):
        rows.append({"idea": idea, "label": g.label.iloc[0], "sizing": sizing,
                     "calmar_2008_mar": float(g[(g.start_year == 2008) & (g.calendar == "Mar/Jun/Sep/Dec")].calmar.iloc[0]),
                     "calmar_median": float(g.calmar.median()), "cagr_median": float(g.cagr.median()),
                     "worst_drawdown": float(min(g.max_dd_pct.max(), 1.0)),
                     "wiped_out_tests": int((g.ruined.fillna("").astype(str) != "").sum()), "tests": len(g)})
    return pd.DataFrame(rows)
