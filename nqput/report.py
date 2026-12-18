"""Charts (PNG) and the markdown report."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.patches  # noqa: E402
import matplotlib.ticker  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from . import analysis as A  # noqa: E402

# reference palette (light mode)
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
S = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
GAIN, LOSS, CRITICAL = "#2a78d6", "#e34948", "#d03b3b"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.labelsize": 10,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "legend.fontsize": 9, "font.size": 10, "text.color": INK, "lines.linewidth": 2.0, "text.parse_math": False,
})


def _pct(v: float, d: int = 1) -> str:
    return f"{v:.{d}f}%"


def _money(v: float, sign: bool = False) -> str:
    s = "-" if v < 0 else ("+" if sign else "")
    return f"{s}${abs(v):,.0f}"


def _end_label(ax, s: pd.Series, text: str, color: str, dy: float = 0.0):
    ax.annotate(text, (s.index[-1], s.iloc[-1]), xytext=(6, dy), textcoords="offset points",
                color=INK2, fontsize=9, va="center")
    ax.plot([s.index[-1]], [s.iloc[-1]], "o", ms=5, color=color, mec=SURFACE, mew=1.5)


def _cum_pct(res, capital: float) -> pd.Series:
    return (res.daily - capital) / capital * 100


# ----------------------------------------------------------------------------- figures
def fig_premiums(path: Path, ctx, pt: pd.DataFrame, snap: dict):
    vol = ctx.vol
    iv = (vol.atm3m * 100).dropna()
    iv = iv[iv.index >= "1986-03-01"]
    x = pt[pt.status == "settled"].copy()
    x["entry"] = pd.to_datetime(x.entry)
    x["payoff_pct"] = x.payoff_pts / x.futures_entry * 100
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.2), sharex=True, gridspec_kw={"height_ratios": [1, 1.25]})
    proxy_end = vol.index[vol.vxn_src.eq("VXN actual")][0]
    a1.axvspan(iv.index[0], proxy_end, color="#f0efec", lw=0)
    a1.text(iv.index[0] + pd.Timedelta(days=1100), iv.max() * 0.97, "VXN reconstructed (proxy)", color=MUTED,
            fontsize=8.5, va="top")
    a1.text(proxy_end + pd.Timedelta(days=200), iv.max() * 0.97, "VXN actual", color=MUTED, fontsize=8.5, va="top")
    a1.plot(iv.index, iv.values, color=S[0], lw=1.2)
    a1.plot([iv.index[-1]], [iv.iloc[-1]], "o", ms=6, color=S[0], mec=SURFACE, mew=1.5)
    a1.annotate(f"now {iv.iloc[-1]:.1f}%", (iv.index[-1], iv.iloc[-1]), xytext=(-8, 16),
                textcoords="offset points", color=INK2, fontsize=9, ha="right")
    a1.set_title("Estimated 3-month ATM implied volatility of the Nasdaq-100 (%)")
    a1.set_ylim(0, None)
    w = 60
    a2.bar(x.entry, x.put_premium_pct, width=w, color=GAIN, label="Premium collected (% of notional)")
    a2.bar(x.entry, -x.payoff_pct, width=w, color=LOSS, label="Paid out at expiry (put ITM)")
    a2.axhline(0, color=AXIS, lw=0.8)
    a2.set_title("Each quarterly roll: premium in vs payout at expiry (naked ATM put, % of notional)")
    a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2)
    a2.xaxis.set_major_locator(mdates.YearLocator(4))
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    lo = -x.payoff_pct.max()
    a2.set_ylim(lo - 7, x.put_premium_pct.max() + 2)
    for d, lab in [("2001-06-01", "dot-com bust"), ("2008-12-01", "GFC"), ("2020-03-01", "COVID"),
                   ("1987-12-01", "1987 crash"), ("2022-06-01", "2022 bear")]:
        a2.annotate(lab, (pd.Timestamp(d), lo - 5), color=MUTED, fontsize=8.5, ha="center")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_fixed(path: Path, runs: dict, mp):
    fig, ax = plt.subplots(figsize=(11, 5.2))
    items = [
        ((A.BENCH.name, A.NO_HEDGE.name, A.FIXED.name), "Long NQ futures 0.5x (same avg delta)", S[3], 0.5),
        ((A.NAKED.name, A.NO_HEDGE.name, A.FIXED.name), "Naked ATM put", S[0], 1.0),
        ((A.STRUCTURES[4].name, A.NO_HEDGE.name, A.FIXED.name), "Put spread ATM/-20%", S[1], 1.0),
        ((A.STRUCTURES[2].name, A.NO_HEDGE.name, A.FIXED.name), "Put spread ATM/-10%", S[2], 1.0),
    ]
    offs = [8, 0, 0, -8]
    for (key, lab, col, scale), dy in zip(items, offs):
        s = _cum_pct(runs[key], mp.capital) * scale
        ax.plot(s.index, s.values, color=col, label=lab, lw=1.6)
        _end_label(ax, s, f"{lab.split(' (')[0]}  {s.iloc[-1]:+.0f}%", col, dy)
    ax.axhline(0, color=AXIS, lw=0.8)
    ax.set_title("Cumulative P&L, fixed size: $1M notional sold every quarter (% of $1M capital, not reinvested)")
    ax.set_ylabel("% of starting capital")
    ax.legend(loc="upper left")
    ax.set_xlim(None, ax.get_xlim()[1] + 2600)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_recovery(path: Path, runs: dict, cal_runs: dict, mp):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.4), sharex=True, gridspec_kw={"height_ratios": [1.6, 1]})
    fixed = runs[(A.NAKED.name, A.NO_HEDGE.name, A.FIXED.name)]
    rec = runs[(A.NAKED.name, A.NO_HEDGE.name, A.RECOVER.name)]
    rec_jan = cal_runs[("Jan/Apr/Jul/Oct", A.NAKED.name, A.NO_HEDGE.name, A.RECOVER.name)]
    rec_feb = cal_runs[("Feb/May/Aug/Nov", A.NAKED.name, A.NO_HEDGE.name, A.RECOVER.name)]
    series = [(fixed, "Fixed size (Mar/Jun/Sep/Dec)", S[0]), (rec, "Recovery sizing (Mar/Jun/Sep/Dec)", S[1]),
              (rec_jan, "Recovery sizing (Jan/Apr/Jul/Oct)", S[6]), (rec_feb, "Recovery sizing (Feb/May/Aug/Nov)", S[4])]
    ruined_pts = []
    for res, lab, col in series:
        s = _cum_pct(res, mp.capital)
        a1.plot(s.index, s.values, color=col, lw=1.5, label=lab)
        if res.ruined is not None:
            a1.plot([s.index[-1]], [s.iloc[-1]], marker="X", ms=10, color=CRITICAL, mec=SURFACE, mew=1.2)
            ruined_pts.append((s.index[-1], s.iloc[-1], lab.split("(")[1].rstrip(")"), res.ruined))
    if ruined_pts:
        t, v = ruined_pts[0][0], min(p[1] for p in ruined_pts)
        names = " and ".join(p[2] for p in ruined_pts)
        a1.annotate(f"{names} calendars: account wiped out {ruined_pts[0][3]:%b %Y}", (t, v), xytext=(12, -6),
                    textcoords="offset points", fontsize=9, color=INK2)
    a1.axhline(-100, color=CRITICAL, lw=0.8)
    a1.text(pd.Timestamp("1987-01-01"), -92, "-100% = starting capital lost", color=MUTED, fontsize=8.5)
    a1.axhline(0, color=AXIS, lw=0.8)
    a1.set_title('"Increase size to cover the loss" (naked ATM put): same rule, three roll calendars')
    a1.set_ylabel("% of starting capital")
    a1.legend(loc="upper left")
    c = rec.cycles
    a2.bar(pd.to_datetime(c.entry), c.mult, width=70, color=S[1])
    a2.set_title("Position size used by the recovery rule (x base size), Mar/Jun/Sep/Dec calendar")
    a2.set_ylabel("size multiplier")
    big = c.nlargest(3, "mult")
    for _, r in big.iterrows():
        a2.annotate(f"{r.mult:.1f}x", (pd.Timestamp(r.entry), r.mult), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=8.5, color=INK2)
    a2.xaxis.set_major_locator(mdates.YearLocator(4))
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_start_year(path: Path, sy: pd.DataFrame):
    order = [
        f"{A.NAKED.name} | {A.NO_HEDGE.name} | {A.FIXED.name}",
        f"{A.STRUCTURES[2].name} | {A.NO_HEDGE.name} | {A.FIXED.name}",
        f"{A.NAKED.name} | {A.NO_HEDGE.name} | {A.SIZINGS[2].name}",
        f"{A.NAKED.name} | {A.NO_HEDGE.name} | {A.RECOVER.name}",
        f"{A.STRUCTURES[2].name} | {A.NO_HEDGE.name} | {A.RECOVER.name}",
        f"{A.STRUCTURES[4].name} | {A.NO_HEDGE.name} | {A.RECOVER.name}",
    ]
    labels = ["Naked put, fixed size", "Put spread -10%, fixed size", "Naked put, recover once",
              "Naked put, recover until whole", "Put spread -10%, recover until whole",
              "Put spread -20%, recover until whole"]
    years = sorted(sy.start_year.unique())
    M = np.full((len(order), len(years)), np.nan)
    R = np.zeros_like(M, dtype=bool)
    for i, strat in enumerate(order):
        d = sy[sy.strategy == strat].set_index("start_year")
        for j, y in enumerate(years):
            M[i, j] = min(d.loc[y, "max_dd_pct_capital"], 150)
            R[i, j] = isinstance(d.loc[y, "ruined"], str) and len(d.loc[y, "ruined"]) > 0
    cmap = LinearSegmentedColormap.from_list("seq", SEQ)
    fig, ax = plt.subplots(figsize=(12, 3.9))
    ax.grid(False)
    im = ax.imshow(np.where(R, np.nan, M), aspect="auto", cmap=cmap, vmin=0, vmax=150)
    for i in range(len(order)):
        for j in range(len(years)):
            if R[i, j]:
                ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, color=CRITICAL, lw=0))
                ax.text(j, i, "✕", ha="center", va="center", color="#ffffff", fontsize=8)
    for j in range(len(years) + 1):
        ax.axvline(j - 0.5, color=SURFACE, lw=1.2)
    for i in range(len(order) + 1):
        ax.axhline(i - 0.5, color=SURFACE, lw=2)
    ax.set_yticks(range(len(order)), labels, fontsize=9, color=INK2)
    ax.set_xticks(range(0, len(years), 2), [str(y) for y in years[::2]], fontsize=8.5)
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title("Start in year X with $1M: max drawdown as % of starting capital (darker = deeper).  "
                 "Red ✕ = account wiped out", fontsize=11)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("max drawdown, % (capped at 150)", color=INK2, fontsize=8.5)
    cb.outline.set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_hedging(path: Path, runs: dict, mp):
    fig, ax = plt.subplots(figsize=(11, 5.2))
    items = [(A.NO_HEDGE, "No hedge", S[0]), (A.HEDGES[4], "Delta cap (hedge only delta above entry)", S[2]),
             (A.HEDGES[5], "Stop hedge (fully hedged while ITM)", S[1]), (A.HEDGES[1], "Full delta hedge, daily", S[6])]
    offs = [0, 0, 6, -6]
    for (hd, lab, col), dy in zip(items, offs):
        s = _cum_pct(runs[(A.NAKED.name, hd.name, A.FIXED.name)], mp.capital)
        ax.plot(s.index, s.values, color=col, lw=1.6, label=lab)
        _end_label(ax, s, f"{lab.split(' (')[0]}  {s.iloc[-1]:+.0f}%", col, dy)
    ax.axhline(0, color=AXIS, lw=0.8)
    ax.set_title("Naked ATM put with different futures delta hedges (fixed size, % of $1M capital)")
    ax.set_ylabel("% of starting capital")
    ax.legend(loc="upper left")
    ax.set_xlim(None, ax.get_xlim()[1] + 2600)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_campaigns(path: Path, camp: dict):
    led, sm = camp["ledger"], camp["summary"]
    x = led[led.status == "settled"].copy()
    x["exp"] = pd.to_datetime(x.expiry)
    pnl = x.pnl_usd / 1e3
    fig, ax = plt.subplots(figsize=(11, 5.8))
    w = 62
    up = pnl >= 0
    ax.bar(x.exp[up], pnl[up], width=w, color=GAIN, label="P&L of the quarter (profit)")
    ax.bar(x.exp[~up], pnl[~up], width=w, color=LOSS, label="P&L of the quarter (loss, put finished in the money)")
    ax.fill_between(x.exp, x.cum_loss_usd / 1e3, 0, step="post", color=S[6], alpha=0.16, lw=0)
    ax.step(x.exp, x.cum_loss_usd / 1e3, where="post", color=S[6], lw=1.6, label="Cumulated loss to win back (at expiry)")
    # mark only quarters whose worst day was clearly deeper than both where they started and ended
    deep = x.worst_cum_loss_in_quarter_usd < (np.minimum(x.cum_loss_usd.shift(1).fillna(0), x.cum_loss_usd) - 5000)
    ax.plot(x.exp[deep], x.worst_cum_loss_in_quarter_usd[deep] / 1e3, linestyle="none", marker="v", ms=6,
            mfc=SURFACE, mec=S[6], mew=1.4, label="Worst point inside the quarter (marked to market)")
    ax.axhline(0, color=AXIS, lw=0.8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"-${abs(v):,.0f}k" if v < 0 else f"${v:,.0f}k"))
    i = x.cum_loss_usd.idxmin()
    ax.annotate(f"-${abs(x.cum_loss_usd[i]) / 1e3:,.0f}k at the {x.exp[i]:%b %Y} expiry", (x.exp[i], x.cum_loss_usd[i] / 1e3),
                xytext=(16, -2), textcoords="offset points", fontsize=9, color=INK2)
    j = x.worst_cum_loss_in_quarter_usd.idxmin()
    ax.annotate(f"-${abs(x.worst_cum_loss_in_quarter_usd[j]) / 1e3:,.0f}k inside the quarter to {x.exp[j]:%b %Y}, "
                f"holding {x.size_x[j]:.1f}x size", (x.exp[j], x.worst_cum_loss_in_quarter_usd[j] / 1e3),
                xytext=(12, -4), textcoords="offset points", fontsize=9, color=INK2)
    ax.set_title(f"$100k base notional from {pd.Timestamp(sm['first_roll']):%b %Y}, every loss won back in one quarter: "
                 "P&L per quarter and cumulated loss (USD)", fontsize=11)
    ax.set_ylabel("USD")
    ax.legend(loc="lower right", ncol=1)
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_campaign_variants(path: Path, cv: dict):
    show = [("naked", "Naked ATM put", S[0]), ("spread10", "+ long put 10% lower", S[1]),
            ("naked_h25_latch", "+ delta hedge from -2.5% to expiry", S[6]),
            ("naked_h5_latch", "+ delta hedge from -5% to expiry", S[2])]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 7.4), sharex=True, gridspec_kw={"height_ratios": [1.2, 1]})
    for vid, lab, col in show:
        run = cv["variants"][vid]["recover"]["run"]
        pnl = (run.daily - 1e12) / 1e3
        # loss to win back = P&L below the highest SETTLED total (as in the tables), marked daily
        cyc = run.cycles[~run.cycles.open]
        settled_high = pd.Series(((cyc.equity - 1e12) / 1e3).values, index=pd.to_datetime(cyc.expiry)).cummax().clip(lower=0)
        high = settled_high.reindex(pnl.index.union(settled_high.index)).ffill().reindex(pnl.index).fillna(0)
        dd = (pnl - high).clip(upper=0)
        a1.plot(pnl.index, pnl.values, color=col, lw=1.6, label=lab)
        _end_label(a1, pnl, f"${pnl.iloc[-1]:,.0f}k", col)
        a2.plot(dd.index, dd.values, color=col, lw=1.2, label=lab)
    kfmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"-${abs(v):,.0f}k" if v < 0 else f"${v:,.0f}k")
    for ax in (a1, a2):
        ax.yaxis.set_major_formatter(kfmt)
        ax.axhline(0, color=AXIS, lw=0.8)
    a1.set_title("Recovery rule from 2008 on $100k base notional: total P&L (USD)")
    a2.set_title("Cumulated loss to win back on any day, marked to market (USD)")
    a1.legend(loc="upper left")
    a2.xaxis.set_major_locator(mdates.YearLocator(2))
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a1.set_xlim(None, a1.get_xlim()[1] + 500)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_combo(path: Path, cb: dict, k: float = 2.0):
    """Margin, drawdowns and capital in use: pyramid strategy vs the -5% hedged puts (recovery rule)."""
    from . import combo as C
    F = cb["frame"]

    def dd(s):
        return s - s.cummax().clip(lower=0.0)
    wk = lambda s, how: getattr(s.resample("W-FRI"), how)() / 1e3        # weekly, keeps the extremes
    down = wk((F.ndx_off_high > 0.10).astype(float), "max") > 0
    m_pyr = wk(F.notional_pyr * C.PYR_MARGIN, "max")
    m_put = wk(F.notional_rec * C.PUT_MARGIN, "max")
    d_pyr, d_put = wk(dd(F.pyr7), "min"), wk(dd(k * F.puts_rec), "min")
    cap_daily = F.notional_pyr * C.PYR_MARGIN + k * F.notional_rec * C.PUT_MARGIN - dd(F.pyr7 + k * F.puts_rec)
    cap = wk(cap_daily, "max")
    sep = ((F.notional_pyr * C.PYR_MARGIN - dd(F.pyr7)).max() +
           (k * F.notional_rec * C.PUT_MARGIN - dd(k * F.puts_rec)).max()) / 1e3
    box = dict(boxstyle="round,pad=0.2", fc=SURFACE, ec="none", alpha=0.9)
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(11, 10.5), sharex=True, gridspec_kw={"height_ratios": [1, 1, 1]})
    for ax in (a1, a2, a3):
        ax.fill_between(down.index, 0, 1, where=down.values, transform=ax.get_xaxis_transform(), color=GRID,
                        alpha=0.7, lw=0, step="mid")
    a1.plot(m_pyr.index, m_pyr.values, color=S[0], lw=1.2, label="Pyramid + weekly calls (1 unit)")
    a1.plot(m_put.index, m_put.values, color=S[1], lw=1.6, label="Puts, -5% hedge, recovery rule (1 unit)")
    for s_, txt in ((m_pyr, "pyramid"), (m_put, "puts")):
        t = s_.idxmax()
        a1.annotate(f"{txt} peak ${s_.max():,.0f}k ({t:%b %Y})", (t, s_.max()), xytext=(-6, 4), ha="right",
                    textcoords="offset points", color=INK2, fontsize=8.5, bbox=box)
    a2.plot(d_pyr.index, d_pyr.values, color=S[0], lw=1.2, label="Pyramid + weekly calls (1 unit)")
    a2.plot(d_put.index, d_put.values, color=S[1], lw=1.6, label=f"Puts, -5% hedge, recovery rule ({k:g} units)")
    a3.plot(cap.index, cap.values, color=S[2], lw=1.2, label=f"One account: pyramid + {k:g} put units")
    a3.axhline(cap.max(), color=INK2, lw=1.0, ls="--")
    a3.axhline(sep, color=MUTED, lw=1.0, ls=":")
    x0 = cap.index[0]
    a3.annotate(f"one account needs ${cap.max():,.0f}k", (x0, cap.max()), xytext=(4, 4), textcoords="offset points",
                color=INK2, fontsize=8.5, bbox=box)
    a3.annotate(f"two separate accounts need ${sep:,.0f}k", (x0, sep), xytext=(4, 4), textcoords="offset points",
                color=INK2, fontsize=8.5, bbox=box)
    kfmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"-${abs(v):,.0f}k" if v < 0 else f"${v:,.0f}k")
    for ax in (a1, a2, a3):
        ax.yaxis.set_major_formatter(kfmt)
        ax.axhline(0, color=AXIS, lw=0.8)
    a1.set_title("Margin in use, per $100k unit (USD)")
    a2.set_title("Drawdown from each strategy's own high (USD)")
    a3.set_title(f"Capital in use (margin + drawdown) in one account: 1 pyramid unit + {k:g} put units (USD)")
    shade = matplotlib.patches.Patch(color=GRID, alpha=0.7, label="NDX more than 10% below its 52-week high")
    h, lab = a1.get_legend_handles_labels()
    a1.legend(h + [shade], lab + [shade.get_label()], loc="upper left")
    a2.legend(loc="lower left")
    a1.set_ylim(0, max(m_pyr.max(), m_put.max()) * 1.35)
    a3.set_ylim(0, sep * 1.15)
    a3.xaxis.set_major_locator(mdates.YearLocator(2))
    a3.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def fig_combo_pnl(path: Path, cb: dict, k_main: int = 2):
    """Combined P&L, the stretches below the old high, and P&L by calendar year."""
    from . import combo as C
    F = cb["frame"]
    main_key = f"1+{k_main}"
    lines = [("pyramid", S[0], 1.3), ("1+1", S[3], 1.3), (main_key, S[2], 1.8)]
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(11, 11), sharex=True, gridspec_kw={"height_ratios": [1.5, 1, 1]})
    ep = cb["episodes"][main_key]
    long_ = ep[ep.days_below_high >= 182].reset_index(drop=True)
    for i, r in long_.iterrows():
        end = r.back_at_high if not r.ongoing else F.index[-1]
        for ax in (a1, a2):
            ax.axvspan(r.old_high_date, end, color=GRID, alpha=0.55, lw=0)
        mid = r.old_high_date + (end - r.old_high_date) / 2
        d = r.days_below_high
        lab = f"{d / 365.25:.1f}y" if d >= 365 else f"{d / 30.44:.0f}m"
        a1.text(mid, 0.97 if i % 2 == 0 else 0.90, lab, transform=a1.get_xaxis_transform(), ha="center", va="top",
                fontsize=8, color=INK2)
    for key, col, lw in lines:
        s = C.mix_pnl(F, key).resample("W-FRI").last() / 1e6
        a1.plot(s.index, s.values, color=col, lw=lw, label=C.MIXES[key][0])
        _end_label(a1, s, f"${s.iloc[-1]:.2f}M", col)
    mfmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:.1f}M" if v else "$0")
    a1.yaxis.set_major_formatter(mfmt)
    h, lab = a1.get_legend_handles_labels()
    band = matplotlib.patches.Patch(color=GRID, alpha=0.55, label=f"{C.MIXES[main_key][0]}: 6+ months below its old high")
    a1.legend(h + [band], lab + [band.get_label()], loc="upper left", bbox_to_anchor=(0, 0.86))
    a1.set_title("Cumulative P&L per $100k pyramid unit (USD), never reinvested")

    def uw(key):
        x = C.mix_pnl(F, key)
        return (x - x.cummax().clip(lower=0.0)).resample("W-FRI").min() / 1e3
    u2, u0 = uw(main_key), uw("pyramid")
    a2.fill_between(u2.index, u2.values, 0, color=S[2], alpha=0.22, lw=0)
    a2.plot(u2.index, u2.values, color=S[2], lw=1.2, label=C.MIXES[main_key][0])
    a2.plot(u0.index, u0.values, color=S[0], lw=0.9, label=C.MIXES["pyramid"][0])
    kfmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"-${abs(v):,.0f}k" if v < 0 else f"${v:,.0f}k")
    a2.yaxis.set_major_formatter(kfmt)
    a2.axhline(0, color=AXIS, lw=0.8)
    a2.legend(loc="lower left")
    a2.set_title("Below the old P&L high (USD)")

    by = cb["by_year"]
    x = pd.to_datetime([f"{y}-07-01" for y in by.index])
    off = pd.Timedelta(days=80)
    a3.bar(x - off, by.pyramid_pnl / 1e3, width=150, color=S[0], label=C.MIXES["pyramid"][0])
    a3.bar(x + off, by[f"one_to_{'one' if k_main == 1 else 'two'}_rec_pnl"] / 1e3, width=150, color=S[2],
           label=C.MIXES[main_key][0])
    a3.yaxis.set_major_formatter(kfmt)
    a3.axhline(0, color=AXIS, lw=0.8)
    a3.legend(loc="upper right")
    a3.set_ylim(None, max(by.pyramid_pnl.max(), by.one_to_two_rec_pnl.max()) / 1e3 * 1.2)
    a3.set_title("P&L by calendar year (USD; 2008 from 20 Mar, 2026 to 2 Nov)")
    a3.xaxis.set_major_locator(mdates.YearLocator(2))
    a3.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a1.set_xlim(F.index[0] - pd.Timedelta(days=120), F.index[-1] + pd.Timedelta(days=430))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------------------- markdown helpers
def _md_table(df: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    cols = list(df.columns)
    out = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            f = fmt.get(c)
            if f and pd.notna(v) and v != "":
                cells.append(f(v))
            elif isinstance(v, float):
                cells.append("" if pd.isna(v) else f"{v:.2f}")
            else:
                cells.append("" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out)


def _row(grid: pd.DataFrame, st, hd, sz) -> pd.Series:
    m = grid[(grid.structure == st) & (grid.hedge == hd) & (grid.sizing == sz)]
    return m.iloc[0]


METRIC_COLS = {"ann_return_pct": "Return %/yr", "ann_vol_pct": "Vol %/yr", "sharpe": "Sharpe",
               "max_dd_pct_capital": "Max DD % cap.", "worst_quarter_pct": "Worst qtr %",
               "pct_quarters_up": "Qtrs up %", "max_mult": "Max size x", "ruined": "Wiped out"}
FMT = {"Return %/yr": lambda v: f"{v:.1f}", "Vol %/yr": lambda v: f"{v:.1f}", "Sharpe": lambda v: f"{v:.2f}",
       "Max DD % cap.": lambda v: f"{v:.0f}", "Worst qtr %": lambda v: f"{v:.1f}", "Qtrs up %": lambda v: f"{v:.0f}",
       "Max size x": lambda v: f"{v:.1f}"}


def _metric_table(rows: pd.DataFrame, label_cols: list[str], cols=None) -> str:
    cols = cols or list(METRIC_COLS)
    t = rows[label_cols + cols].rename(columns=METRIC_COLS).rename(columns={c: c.capitalize() for c in label_cols})
    if "Wiped out" in t:
        t["Wiped out"] = t["Wiped out"].fillna("").replace("", "no")
    return _md_table(t, FMT)


# ----------------------------------------------------------------------------- build
def build(root: Path, df, ctx, runs, grid, grid01, pt, sy, sens, lad, cal, cal_runs, pao, snap, camp) -> None:
    figs = root / "reports" / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    mp = ctx.mp
    fig_premiums(figs / "1_premium_history.png", ctx, pt, snap)
    fig_fixed(figs / "2_fixed_size_structures.png", runs, mp)
    fig_recovery(figs / "3_recovery_sizing.png", runs, cal_runs, mp)
    fig_start_year(figs / "4_recovery_by_start_year.png", sy)
    fig_hedging(figs / "5_delta_hedging.png", runs, mp)
    fig_campaigns(figs / "6_recovery_2008.png", camp)
    fig_campaign_variants(figs / "7_recovery_2008_variants.png", camp["variants"])
    if "combo" in camp:
        fig_combo(figs / "8_combined_with_pyramid.png", camp["combo"])
        fig_combo_pnl(figs / "9_combined_pnl_drawdowns.png", camp["combo"])
    (root / "reports" / "REPORT.md").write_text(_markdown(df, ctx, runs, grid, grid01, pt, sy, sens, lad, cal,
                                                          pao, snap, camp))


def _usd(v: float) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    return f"-${abs(v):,.0f}" if v < 0 else f"${v:,.0f}"


def _campaign_section(camp: dict) -> list[str]:
    sm, fx, led, cp, cal = camp["summary"], camp["fixed_summary"], camp["ledger"], camp["campaigns"], camp["calendars"]
    L: list[str] = []
    w = L.append
    worst = led.loc[led.worst_cum_loss_in_quarter_usd.idxmin()]
    w("## 9. From 2008: win back every loss in one quarter ($100k base, in dollars)\n")
    w(f"*Every quarter sells ATM puts on $100,000 of NQ notional, starting with the first 2008 roll ({sm['first_roll']}). "
      "After a loss the next put is sized so that, if it expires out of the money, its premium repays the whole cumulated "
      "loss plus the normal quarter's premium. A campaign starts with a loss and ends when the loss is won back; the next "
      "one starts again from $100,000. Profits are not reinvested and nothing limits the size, so the worst cumulated "
      "loss is what you must be able to carry.*\n")
    w(f"* **Normal P&L when the put expires OTM** (premium on $100k): average **{_usd(sm['base_premium_avg'])}** a quarter, "
      f"from {_usd(sm['base_premium_min'])} ({sm['base_premium_min_at']}) to {_usd(sm['base_premium_max'])} "
      f"({sm['base_premium_max_at']}).")
    w(f"* {sm['quarters']} quarters: {sm['n_otm']} expired OTM, {sm['n_itm_profit']} finished in the money but above "
      f"breakeven, {sm['n_losses']} lost money ({_usd(sm['loss_total'])} in total).")
    w(f"* **Total P&L:** {_usd(sm['total_pnl'])}, about {_usd(sm['total_pnl_per_year'])} a year, not reinvested.")
    w(f"* **Worst cumulated loss:** **{_usd(sm['worst_cum_loss'])}** at the {pd.Timestamp(sm['worst_cum_loss_at']):%b %Y} "
      f"expiry. Inside the next quarter ({sm['worst_cum_loss_mtm_quarter']}) it reached **{_usd(sm['worst_cum_loss_mtm'])}** "
      f"marked to market, while the rule held {worst.size_x:.2f}x size = {_usd(worst.notional_usd)} of notional.")
    w(f"* {sm['campaigns']} campaigns; every finished one was won back within {int(cp.loc[cp.won_back.str[:2] == '20', 'quarters'].max())} "
      "quarters.")
    w(f"* **Fixed size, no recovery** (same trades at $100k every quarter): {_usd(fx['total_pnl'])} total, worst cumulated "
      f"loss {_usd(fx['worst_cum_loss'])} ({_usd(fx['worst_cum_loss_mtm'])} on the worst day).")
    w("* **Other roll calendars from 2008:** " + "; ".join(
        f"{r.calendar}: worst {_usd(r.worst_cum_loss)} at expiry, {_usd(r.worst_cum_loss_mtm)} on the worst day, "
        f"biggest position {_usd(r.max_notional)}" for r in cal.itertuples() if r.calendar != "Mar/Jun/Sep/Dec") + ".")
    w(f"* **Capital:** holding {_usd(worst.notional_usd)} of puts needs margin of roughly {_usd(0.10 * worst.notional_usd)} "
      f"(10% of notional) on top of the {_usd(sm['worst_cum_loss_mtm'])} hole: about "
      f"{_usd(abs(sm['worst_cum_loss_mtm']) + 0.10 * worst.notional_usd)} of capital per $100k of base notional.\n")
    w("![campaigns](figures/6_recovery_2008.png)\n")
    t = cp.copy()
    t["recovery_quarter_pnl_usd"] = t.recovery_quarter_pnl_usd.map(lambda v: _usd(v) if pd.notna(v) else "")
    t = t[["started", "quarters", "losing_quarters", "worst_cum_loss_usd", "worst_cum_loss_mtm_usd", "max_size_x",
           "max_notional_usd", "won_back", "recovery_quarter_pnl_usd"]]
    t.columns = ["Campaign started", "Quarters", "Losing quarters", "Worst cumulated loss (expiry)", "Worst on any day",
                 "Biggest size (x)", "Biggest notional", "Won back at expiry", "P&L of the winning quarter"]
    w("**Campaigns** (from the first loss until it is won back):\n")
    w(_md_table(t, {"Quarters": lambda v: f"{int(v)}", "Losing quarters": lambda v: f"{int(v)}",
                    "Worst cumulated loss (expiry)": _usd, "Worst on any day": _usd,
                    "Biggest size (x)": lambda v: f"{v:.2f}", "Biggest notional": _usd}) + "\n")
    by = camp["by_year"].reset_index()
    by.columns = ["Year (expiries)", "Quarters", "OTM quarters", "Normal P&L if OTM (avg, $100k)", "P&L of OTM quarters",
                  "P&L of other quarters", "Worst cumulated loss (expiry)", "Worst on any day", "Biggest notional",
                  "Total P&L at year end"]
    fm = {c: _usd for c in by.columns[3:]}
    fm.update({c: (lambda v: f"{int(v)}") for c in by.columns[:3]})
    w("**By year:**\n")
    w(_md_table(by, fm) + "\n")
    q = led[["entry", "expiry", "normal_pnl_if_otm_usd", "size_x", "notional_usd", "premium_usd", "outcome", "pnl_usd",
             "cum_loss_usd", "worst_cum_loss_in_quarter_usd", "total_pnl_usd"]].copy()
    q.columns = ["Sold", "Expires", "Normal P&L if OTM ($100k)", "Size (x)", "Notional", "Premium", "Outcome", "P&L",
                 "Cumulated loss (expiry)", "Worst inside quarter", "Total P&L"]
    fq = {c: _usd for c in ["Normal P&L if OTM ($100k)", "Notional", "Premium", "P&L", "Cumulated loss (expiry)",
                            "Worst inside quarter", "Total P&L"]}
    fq["Size (x)"] = lambda v: f"{v:.2f}"
    w("**Every quarter:**\n")
    w(_md_table(q, fq) + "\n")
    w("CSV: [`results/recovery_2008_ledger.csv`](../results/recovery_2008_ledger.csv), "
      "[`results/recovery_2008_campaigns.csv`](../results/recovery_2008_campaigns.csv).\n")
    return L


def _variant_section(cv: dict) -> list[str]:
    t, rb = cv["table"].set_index("variant"), cv["robust"]
    L: list[str] = []
    w = L.append
    w("### 9.1 Buying the 10% OTM put, and delta hedging after a 2.5% or 5% fall\n")
    w("Same rule, same $100k base and start. Variants: the naked put; the put spread (sell the ATM put, buy the put 10% "
      "below it, same expiry); and NQ futures hedges that make the position delta-neutral (rebalanced daily) once NQ "
      "is 2.5% or 5% below the strike. *While below* removes the hedge when NQ climbs back above the trigger; "
      "*to expiry* keeps it until expiry once triggered. For the spread, the normal P&L is the net credit: the ATM "
      "premium minus the cost of the 10% OTM put.\n")
    w("*Premiums are neither fixed nor traded quotes. Each quarter's premium is priced on the sale date with Black-76 "
      "from that day's estimated implied volatility (VXN, calibrated to at-the-money levels, plus the VIX3M/VIX term "
      "structure), so it moves with the market. The 10% OTM put adds the model's skew (about +4.6 vol points at 3 months). "
      "Hedges trade NQ futures at modelled prices from daily Nasdaq-100 closes.*\n")
    tab = cv["table"][["label", "normal_pnl_if_otm", "total_pnl", "total_pnl_per_year", "worst_cum_loss",
                       "worst_cum_loss_mtm", "max_size_x", "max_notional", "capital_needed", "fixed_total_pnl",
                       "fixed_worst_cum_loss_mtm"]].copy()
    tab.columns = ["Variant (from 2008, Mar/Jun/Sep/Dec)", "Normal P&L if OTM", "Total P&L", "Per year",
                   "Worst cumulated loss (expiry)", "Worst on any day", "Biggest size (x)", "Biggest notional",
                   "Capital needed", "Fixed size: total P&L", "Fixed size: worst day"]
    fm = {c: _usd for c in tab.columns[1:]}
    fm["Biggest size (x)"] = lambda v: f"{v:.1f}"
    w(_md_table(tab, fm) + "\n")
    w("![variants](figures/7_recovery_2008_variants.png)\n")
    piv = rb.pivot_table(index="variant", columns=["start_year", "calendar"], values="worst_cum_loss_mtm", sort=False)
    order = [v for v in t.index]
    rows = []
    for v in order:
        r = {"Variant": t.loc[v, "label"]}
        for sy_, cal_ in [(2008, "Mar/Jun/Sep/Dec"), (2008, "Jan/Apr/Jul/Oct"), (2008, "Feb/May/Aug/Nov"),
                          (1990, "Mar/Jun/Sep/Dec"), (1990, "Jan/Apr/Jul/Oct"), (1990, "Feb/May/Aug/Nov")]:
            r[f"{sy_} {cal_[:3]}"] = piv.loc[v, (sy_, cal_)]
        sub = rb[rb.variant == v]
        r["Biggest size, any test"] = sub.max_size_x.max()
        rows.append(r)
    rt = pd.DataFrame(rows)
    fr = {c: _usd for c in rt.columns if c[:4] in ("2008", "1990")}
    fr["Biggest size, any test"] = lambda v: f"{v:.0f}x"
    w("**Worst cumulated loss on any day, every roll calendar, starting 2008 and 1990** (USD, $100k base):\n")
    w(_md_table(rt, fr) + "\n")
    def rng(v, year):
        x = rb[(rb.variant == v) & (rb.start_year == year)].worst_cum_loss_mtm
        return f"{_usd(x.max())} to {_usd(x.min())}"

    def per_year(v):
        return _usd(t.loc[v, "total_pnl_per_year"])

    sp = rb[rb.variant == "spread10"]
    w(f"* **The 10% OTM put does not make the recovery rule safe.** It lowers the normal P&L from "
      f"{_usd(t.loc['naked', 'normal_pnl_if_otm'])} to {_usd(t.loc['spread10', 'normal_pnl_if_otm'])} a quarter, so "
      f"winning back a loss needs a bigger multiple: up to {t.loc['spread10', 'max_size_x']:.0f}x from 2008 and "
      f"{sp.max_size_x.max():.0f}x in the tests from 1990. Worst day from 2008: {rng('spread10', 2008)} across the three "
      f"calendars (naked {rng('naked', 2008)}). What it does cap is the margin: about "
      f"{_usd(t.loc['spread10', 'capital_needed'])} of capital per $100k instead of {_usd(t.loc['naked', 'capital_needed'])}. "
      f"At fixed size it is a clean risk cut: worst day {_usd(t.loc['spread10', 'fixed_worst_cum_loss_mtm'])} vs "
      f"{_usd(t.loc['naked', 'fixed_worst_cum_loss_mtm'])}.")
    w(f"* **Hedging after the fall and keeping the hedge to expiry worked best.** From -5%: worst day {rng('naked_h5_latch', 2008)} "
      f"from 2008 and {rng('naked_h5_latch', 1990)} from 1990, for {per_year('naked_h5_latch')} a year (naked "
      f"{per_year('naked')}). From -2.5%: {rng('naked_h25_latch', 2008)} from 2008 and {rng('naked_h25_latch', 1990)} from "
      f"1990, but only {per_year('naked_h25_latch')} a year, because it hedges far more quarters and every hedge loss "
      f"raises the next recovery size (up to {rb[rb.variant == 'naked_h25_latch'].max_size_x.max():.0f}x, vs "
      f"{rb[rb.variant == 'naked_h5_latch'].max_size_x.max():.0f}x from -5%).")
    w(f"* **Hedges that switch off when NQ bounces back were unstable:** from 2008 the worst day was "
      f"{rng('naked_h25', 2008)} (below -2.5%) and {rng('naked_h5', 2008)} (below -5%), and from 1990 down to "
      f"{_usd(rb[rb.variant == 'naked_h5'].worst_cum_loss_mtm.min())}. In choppy markets (early 2009) the hedge goes on low "
      "and comes off high, and each of those losses raises the next recovery size.")
    w("* With unlimited sizing, every variant still has a worst case far above its normal quarterly income. Fixed size "
      "keeps all the holes small.\n")
    return L


def _h5_section(h5: dict) -> list[str]:
    q, cases = h5["quarters"], h5["summary"].set_index("case")
    br, bf, er = h5["breakdown_recover"], h5["breakdown_fixed"], h5["equal_risk"]
    trig = q[q.case.str.startswith("fell")]
    reb = q[q.case.str.contains("rebounded")]
    worst_reb = reb.loc[reb.hedge_effect_usd.idxmin()]
    settled = q[q.case != "open quarter"]
    L: list[str] = []
    w = L.append
    w("### 9.2 Inside \"hedge from -5% until expiry\"\n")
    w("**How it works.** Nothing happens until NQ closes 5% below the put's strike. That day the position sells NQ futures "
      "equal to the put's delta, which makes it delta-neutral. Every day until expiry the hedge is re-sized to the put's "
      "delta: if NQ keeps falling, more futures are sold (up to about one future per put when deep in the money); if NQ "
      "rises, futures are bought back. The position is never net short. At expiry the futures and the put settle "
      "together.\n")
    w(f"**Did the rebound effect happen? Yes.** Per $100k of notional at fixed size (no recovery sizing), "
      f"{len(trig)} of {len(settled)} quarters since 2008 switched the hedge on:\n")
    c = h5["summary"].copy()
    c.columns = ["What NQ did after the trigger", "Quarters", "Naked put P&L", "With the hedge", "Hedge effect",
                 "Average effect", "Worst effect", "Best effect"]
    w(_md_table(c, {k: _usd for k in c.columns[2:]} | {"Quarters": lambda v: f"{int(v)}"}) + "\n")
    w(f"* In all {len(reb)} quarters where NQ fell through -5% and then finished above the strike, the naked put would "
      f"have kept its whole premium, but the hedged version lost money: the futures sold on the way down were bought back "
      f"higher on the way up. Cost {_usd(cases.loc['fell through the trigger, then rebounded above the strike', 'hedge_effect_usd'])} "
      f"in total. The strongest rebound was {worst_reb.entry} to {worst_reb.expiry}: NQ fell {abs(worst_reb.low_vs_strike_pct):.1f}% "
      f"below the strike, then rose {worst_reb.rebound_from_low_pct:.1f}% from the low; the hedge (up to "
      f"{_usd(worst_reb.max_short_futures_usd)} of futures) lost {_usd(worst_reb.hedge_pnl_usd)}.")
    w("* The damage stays limited because the hedge shrinks as NQ rises: by the time NQ is back above the strike the "
      "put's delta is small and so is the short. The loss is the round trip (sell low, buy back high), not an open "
      "short position into a rally.")
    w(f"* When NQ kept falling, the hedge paid: {_usd(cases.loc['fell through the trigger and stayed down', 'hedge_effect_usd'])} "
      f"over {int(cases.loc['fell through the trigger and stayed down', 'quarters'])} quarters, the best "
      f"{_usd(cases.loc['fell through the trigger and stayed down', 'best_effect_usd'])} in a single quarter.")
    w(f"* Net, the hedge cost {_usd(cases.loc['all quarters', 'hedge_effect_usd'])} per $100k since 2008. That is the "
      f"price of the protection. Every hedged quarter ended between {_usd(trig.hedged_pnl_usd.min())} and "
      f"{_usd(trig.hedged_pnl_usd.max())}, so the worst quarter improved from {_usd(settled.naked_pnl_usd.min())} to "
      f"{_usd(settled.hedged_pnl_usd.min())}.\n")
    w("**Why it looks so good with the recovery rule.** The hedge turns rare big losses into frequent small ones. Small "
      "losses need only a modest size increase to win back, so the recovery rule rarely escalates. The trade-off is "
      "that about one quarter in three becomes a small loss.\n")
    t = pd.DataFrame([{"Sizing": "Recovery rule", **br.loc["total"].to_dict()},
                      {"Sizing": "Fixed size", **bf.loc["total"].to_dict()}])
    t = t[["Sizing", "premium_usd", "payout_usd", "hedge_pnl_usd", "hedge_cost_usd", "pnl_usd", "worst_cum_loss_any_day_usd",
           "max_size_x"]]
    t.columns = ["From 2008, $100k base", "Premiums kept", "Put payouts", "Hedge P&L", "Hedge trading costs", "Total P&L",
                 "Worst day", "Biggest size"]
    w("**Overall profitability** (USD, Mar/Jun/Sep/Dec calendar; premiums are net of option trading costs):\n")
    w(_md_table(t, {k: _usd for k in t.columns[1:7]} | {"Biggest size": lambda v: f"{v:.1f}x"}) + "\n")
    yb = br.drop(index="total").reset_index()
    yb.columns = ["Year", "Premiums kept", "Put payouts", "Hedge P&L", "Hedge costs", "P&L", "Worst day", "Biggest size"]
    w("By year, recovery rule:\n")
    w(_md_table(yb, {k: _usd for k in yb.columns[1:7]} | {"Year": lambda v: f"{int(v)}", "Biggest size": lambda v: f"{v:.1f}x"}) + "\n")
    e = er[["test", "recovery_pnl_per_year", "recovery_worst_day", "recovery_capital_needed", "fixed_multiple_same_worst_day",
            "fixed_same_risk_pnl_per_year", "fixed_same_risk_capital"]].copy()
    e.columns = ["Test", "Recovery rule: per year", "Worst day", "Capital needed", "Fixed size with the same worst day",
                 "Fixed: per year", "Fixed: capital needed"]
    wins = int((er.fixed_same_risk_pnl_per_year > er.recovery_pnl_per_year).sum())
    w("**Does the recovery rule add anything?** Compare it with simply trading a bigger fixed size that has the same worst "
      "day:\n")
    w(_md_table(e, {"Recovery rule: per year": _usd, "Worst day": _usd, "Capital needed": _usd,
                    "Fixed size with the same worst day": lambda v: f"{v:.2f}x", "Fixed: per year": _usd,
                    "Fixed: capital needed": _usd}) + "\n")
    w(f"At the same worst-day loss, the bigger fixed size earned more in {wins} of {len(er)} tests and always needed less "
      "capital. The value is in the hedge; the recovery sizing mostly adds calendar luck.\n")
    cm = h5["calmar"]
    piv = cm.pivot_table(index=["variant", "sizing"], columns=["start_year", "calendar"], values="calmar", sort=False)
    rows = []
    for (v, z), r in piv.iterrows():
        d = {"Variant": v, "Sizing": z}
        for sy_ in (2008, 1990):
            for cal_ in ("Mar/Jun/Sep/Dec", "Jan/Apr/Jul/Oct", "Feb/May/Aug/Nov"):
                d[f"{sy_} {cal_[:3]}"] = r[(sy_, cal_)]
        vals = [r[c] for c in piv.columns]
        d["Median"] = float(np.median(vals))
        rows.append(d)
    ct = pd.DataFrame(rows)
    main = cm[(cm.variant == "Hedge from -5% to expiry") & (cm.start_year == 2008) & (cm.calendar == "Mar/Jun/Sep/Dec")]
    w("**Calmar ratio** = average annual P&L / largest peak-to-trough drawdown of the daily marked P&L. Profits are not "
      "reinvested, so both are in dollars and the ratio does not depend on account size:\n")
    w(_md_table(ct, {c: (lambda v: f"{v:.2f}") for c in ct.columns[2:]}) + "\n")
    rec = main[main.sizing == "Recovery rule"].iloc[0]
    fx = main[main.sizing == "Fixed size"].iloc[0]
    w(f"From 2008 on the Mar/Jun/Sep/Dec calendar the hedge scores {rec.calmar:.2f} with the recovery rule "
      f"({_usd(rec.pnl_per_year)} a year over a {_usd(-rec.max_drawdown)} drawdown) and {fx.calmar:.2f} at fixed size. "
      f"That is the best of the six tests; including the dot-com bust (from 1990) it drops to "
      f"{cm[(cm.variant == 'Hedge from -5% to expiry') & (cm.start_year == 1990)].calmar.min():.2f}-"
      f"{cm[(cm.variant == 'Hedge from -5% to expiry') & (cm.start_year == 1990)].calmar.max():.2f}.\n")
    L.extend(_reinvest_section(h5["reinvest"]))
    L.extend(_improve_section(h5["improve"]))
    if "ideas" in h5:
        L.extend(_ideas_section(h5["ideas"]))
    if "catchup" in h5:
        L.extend(_catchup_section(h5["catchup"]))
    if "mix" in h5:
        L.extend(_mix_section(h5["mix"]))
    if "spx" in h5 and "catchup" in h5:
        L.extend(_spx_section(h5["spx"], h5["catchup"]))
    if "trigger" in h5:
        L.extend(_trigger_section(h5["trigger"]))
    return L


def _improve_section(im: pd.DataFrame) -> list[str]:
    L: list[str] = []
    w = L.append
    w("### 9.4 Can it be improved? Calls, extra puts, switching to stocks\n")
    w("Baseline: the -5% hedge kept to expiry, base = 1x a $100k account, reinvesting after each series is won back. "
      "Each idea was run with the recovery rule and at fixed size, on all three roll calendars from 2008 and from 1990 "
      "(six tests). Calls are sold at the stated % above the futures price, same expiry, and are not hedged; the switch "
      "ideas hold long NQ futures (1x the base, optionally with a put 10% below) instead of selling puts until the "
      "drawdown is back within half the trigger.\n")
    pct = lambda v: f"{100 * v:.0f}%"
    for sz in ("Fixed size", "Recovery rule"):
        x = im[im.sizing == sz][["label", "calmar_2008_mar", "calmar_median", "cagr_median", "worst_drawdown",
                                 "wiped_out_tests"]].copy()
        x.columns = ["Idea", "Calmar, 2008", "Calmar, median of 6", "CAGR, median of 6", "Worst drawdown",
                     "Tests wiped out"]
        w(f"**{sz}:**\n")
        w(_md_table(x, {"Calmar, 2008": lambda v: f"{v:.2f}", "Calmar, median of 6": lambda v: f"{v:.2f}",
                        "CAGR, median of 6": lambda v: f"{100 * v:.1f}%", "Worst drawdown": pct,
                        "Tests wiped out": lambda v: f"{int(v)} of 6"}) + "\n")
    b = im.set_index(["idea", "sizing"])
    w(f"* **Selling calls makes it worse.** The Nasdaq-100 rises too often and too far: in rallies such as 1999 and "
      f"2020 the short calls lose, and the recovery rule then upsizes. Median Calmar falls from "
      f"{b.loc[('base', 'Fixed size'), 'calmar_median']:.2f} to {b.loc[('call10', 'Fixed size'), 'calmar_median']:.2f} "
      f"(10% calls, fixed size), and some tests are wiped out.")
    w(f"* **A put 20% below is the only small gain, and only at fixed size:** worst drawdown "
      f"{pct(b.loc[('base', 'Fixed size'), 'worst_drawdown'])} to {pct(b.loc[('put20', 'Fixed size'), 'worst_drawdown'])}, "
      f"median Calmar {b.loc[('base', 'Fixed size'), 'calmar_median']:.2f} to {b.loc[('put20', 'Fixed size'), 'calmar_median']:.2f}, "
      f"for less growth (median CAGR {100 * b.loc[('base', 'Fixed size'), 'cagr_median']:.1f}% to "
      f"{100 * b.loc[('put20', 'Fixed size'), 'cagr_median']:.1f}%). With the recovery rule it lowers the premium, so "
      "sizes grow and the worst drawdown gets deeper.")
    w("* **Switching to stocks after a 40% account drawdown never fires at fixed size** (its worst drawdown is "
      f"{pct(b.loc[('base', 'Fixed size'), 'worst_drawdown'])}). With the recovery rule it fires only in the 1990 tests, "
      "in the middle of the dot-com crash, and the long position wiped out the account in 2001-02.")
    w("* **Switching to stocks after the market falls 40% (from its 52-week high)** buys too early in a long bear "
      "market: it helped a little after 2008-09 but wiped out two of the three 1990 tests in 2001-02, protective put "
      "or not. The -5% hedge is already delta-neutral in a crash; going long re-adds the risk it removed.")
    w("* Full results: [`results/improvement_study.csv`](../results/improvement_study.csv).\n")
    return L


def _ideas_section(ideas: dict) -> list[str]:
    t, sm, ud = ideas["table"], ideas["summary"], ideas["updown"]
    L: list[str] = []
    w = L.append
    w("### 9.5 Only after an up quarter, monthly puts, OTM puts (all with the -5% hedge)\n")
    w("Every variant keeps the delta hedge from 5% below the strike until expiry, on $100k of notional at a time, "
      "not reinvested (dollar Calmar = profit per year / worst drawdown). *Only if NQ rose*: sell only when the "
      "Nasdaq-100 closed higher at the roll than at the previous roll; otherwise stay flat until the next roll. "
      "*Monthly*: a 1-month put sold at each monthly expiry (3rd Friday), so there is one test per start year "
      "instead of three roll calendars. *OTM*: the strike is that % below the futures price; the hedge still starts "
      "5% below the strike, except in the 'hedge from 5% below entry' row, where it starts at the same NQ level as "
      "for the ATM put. 'Median of calendars' is over the three quarterly calendars (one value for monthly). The first row of each "
      "table is the baseline of section 9.2; win rates are since 1990, on Mar/Jun/Sep/Dec or monthly.\n")
    b = sm.set_index(["idea", "sizing"])
    money = lambda v: _usd(v)
    for sz in ("Fixed size", "Recovery rule"):
        x = sm[sm.sizing == sz].copy()
        x["wiped"] = x.wiped_2008 + x.wiped_1990
        x["worst_day"] = x[["worst_day_any_cal_2008", "worst_day_any_cal_1990"]].min(axis=1)
        x["max_size"] = x[["max_size_2008", "max_size_1990"]].max(axis=1)
        cols = {"label": "Variant", "win_rate_1990": "Win rate", "pnl_per_year_2008": "Profit / yr from 2008",
                "calmar_median_2008": "Calmar from 2008 (median of calendars)",
                "calmar_median_1990": "Calmar from 1990 (median of calendars)",
                "worst_day": "Worst day, any test"}
        if sz == "Recovery rule":
            cols.update({"max_size": "Biggest size", "wiped": "Reinvested account wiped out"})
        x = x[list(cols)].rename(columns=cols)
        w(f"**{sz}:**\n")
        fmt = {"Win rate": lambda v: f"{100 * v:.0f}%", "Profit / yr from 2008": money,
               "Calmar from 2008 (median of calendars)": lambda v: f"{v:.2f}",
               "Calmar from 1990 (median of calendars)": lambda v: f"{v:.2f}", "Worst day, any test": money,
               "Biggest size": lambda v: f"{v:.0f}x", "Reinvested account wiped out": lambda v: f"{int(v)} test(s)" if v else "no"}
        w(_md_table(x, fmt) + "\n")

    u = ud.set_index(["cadence", "prev_up"])
    q_dn, q_up = u.loc[("quarterly", False)], u.loc[("quarterly", True)]
    m_dn, m_up = u.loc[("monthly", False)], u.loc[("monthly", True)]
    f = t[t.sizing == "Fixed size"].set_index(["idea", "calendar", "start_year"])
    cals = ["Mar/Jun/Sep/Dec", "Jan/Apr/Jul/Oct", "Feb/May/Aug/Nov"]
    worse08 = sum(f.loc[("up_only", c, 2008), "calmar"] < f.loc[("base", c, 2008), "calmar"] for c in cals)
    worse90 = sum(f.loc[("up_only", c, 1990), "calmar"] < f.loc[("base", c, 1990), "calmar"] for c in cals)
    rec = t[(t.sizing == "Recovery rule") & (t.idea == "up_only")]
    wiped = sorted(set(rec.reinv_ruined.dropna().astype(str)) - {""})
    w(f"* **Only after an up quarter: not worth it.** On average the quarters it skips were the better ones. Since "
      f"1990, hedged ATM quarters sold after a down quarter made {money(q_dn.avg_pnl)} on average per $100k (premium "
      f"{money(q_dn.avg_premium)}), against {money(q_up.avg_pnl)} after an up quarter (premium {money(q_up.avg_premium)}): "
      f"implied vol is higher after a fall. At fixed size profit fell by about a third. Calmar was lower on "
      f"{worse08} of 3 calendars from 2008; from 1990 it was higher on {3 - worse90} of 3, because the filter sat out "
      f"part of the 2000-02 crash, and lower on the other. With the recovery rule it is "
      f"dangerous: skipped quarters leave the loss open, so it was won back later at bigger sizes; in a $100k account "
      f"margin capped those sizes, the loss was still open in January 2020, and the put sold then at 6.8x the account "
      f"wiped it out in the March 2020 crash ({', '.join(wiped)}, Jan/Apr/Jul/Oct calendar).")
    bm, bq = b.loc[("m_atm", "Fixed size")], b.loc[("base", "Fixed size")]
    q08 = t[(t.idea == "base") & (t.sizing == "Fixed size") & (t.start_year == 2008)].calmar
    qlo, qhi = q08.min(), q08.max()
    mf = t[(t.idea == "m_atm") & (t.sizing == "Fixed size") & (t.start_year == 2008)].iloc[0]
    qf = t[(t.idea == "base") & (t.sizing == "Fixed size") & (t.start_year == 2008) & (t.calendar == cals[0])].iloc[0]
    w(f"* **Monthly puts: no.** From 2008 they collected more premium ({money(mf.premium_per_year)} a year per $100k "
      f"against {money(qf.premium_per_year)} for the quarterly put) but made about the same profit "
      f"({money(mf.pnl_per_year)} against {money(qf.pnl_per_year)}): the extra premium went out again in put payouts, "
      f"because a 1-month put is hit by every sharp monthly drop. The worst day from 1990 was "
      f"{money(bm.worst_day_any_cal_1990)} against {money(bq.worst_day_any_cal_1990)} at worst for the quarterly put, "
      f"and with the recovery rule the size reached {b.loc[('m_atm', 'Recovery rule'), 'max_size_1990']:.0f}x.")
    w(f"* **Monthly with 'only if NQ rose last month' is the one place the filter works:** months sold after a down "
      f"month made {money(m_dn.avg_pnl)} on average, against {money(m_up.avg_pnl)} after an up month. It lifts monthly "
      f"puts to a Calmar of {b.loc[('m_up', 'Fixed size'), 'calmar_median_2008']:.2f} from 2008 at fixed size, within "
      f"the quarterly put's range ({qlo:.2f}-{qhi:.2f} across calendars) but below its median of "
      f"{bq.calmar_median_2008:.2f}; from 1990 it ties the quarterly median "
      f"({b.loc[('m_up', 'Fixed size'), 'calmar_median_1990']:.2f}). With the recovery rule it needs up to "
      f"{b.loc[('m_up', 'Recovery rule'), 'max_size_1990']:.0f}x size.")
    o5, o10 = b.loc[("otm5", "Fixed size")], b.loc[("otm10", "Fixed size")]
    o25 = b.loc[("otm25", "Fixed size")]
    oe_r, base_r = b.loc[("otm5_e", "Recovery rule")], b.loc[("base", "Recovery rule")]
    w(f"* **OTM puts: no.** They win more often ({100 * bq.win_rate_1990:.0f}% ATM, {100 * o5.win_rate_1990:.0f}% at 5% OTM, "
      f"{100 * o10.win_rate_1990:.0f}% at 10% OTM, since 1990) but earn less, and Calmar from 2008 fell from "
      f"{bq.calmar_median_2008:.2f} to {min(o25.calmar_median_2008, o5.calmar_median_2008, o10.calmar_median_2008):.2f}-"
      f"{max(o25.calmar_median_2008, o5.calmar_median_2008, o10.calmar_median_2008):.2f} at fixed size; from 1990 it is "
      f"about the same. With the recovery rule the smaller premium needs bigger multiples (up to "
      f"{max(b.loc[(i, 'Recovery rule'), 'max_size_1990'] for i in ('otm25', 'otm5', 'otm10')):.0f}x). Starting the hedge at "
      f"the ATM level (5% OTM, hedge from 5% below entry) shrinks the recovery rule's worst day from "
      f"{money(base_r.worst_day_any_cal_1990)} to {money(oe_r.worst_day_any_cal_1990)}, but profit from 2008 falls from "
      f"{money(base_r.pnl_per_year_2008)} to {money(oe_r.pnl_per_year_2008)} a year.")
    w("* **Nothing here beats the baseline** (ATM, quarterly, -5% hedge to expiry) at fixed size from 2008; from 1990 "
      "the filtered variants score higher on some calendars and lower on others.")
    w("* Full results: [`results/ideas_study.csv`](../results/ideas_study.csv), "
      "[`results/ideas_summary.csv`](../results/ideas_summary.csv), "
      "[`results/ideas_after_up_down.csv`](../results/ideas_after_up_down.csv).\n")
    return L


def _catchup_tldr(cu: dict) -> str:
    by = cu["robust"]["by_start_year"].set_index("id")
    lo = cu["robust"]["sensitivity"]
    lo = lo[lo.scenario == "Implied vol -10%"].set_index("id")
    qa, qf, qn = by.loc["q_after_up"], by.loc["q_fixed"], by.loc["q_always"]
    return (f"10. **Time the catch-up trade (section 9.6).** Keep selling every quarter, but make the bigger catch-up "
            f"trade only after NQ has risen for a quarter. With the -5% hedge, over {int(qa.tests)} start-year and "
            f"calendar tests: median Calmar {qa.calmar_median:.2f} against {qf.calmar_median:.2f} at fixed size and "
            f"{qn.calmar_median:.2f} catching up at once; worst day {_usd(qa.worst_day)} instead of {_usd(qn.worst_day)}, "
            f"at most {qa.max_size_x:.0f}x size. It is still a martingale: with implied vol 10% below the model it needed "
            f"up to {lo.loc['q_after_up', 'max_size_x']:.0f}x."
            + (f" Selling only after an up quarter (and catching up then) was worse: worst day "
               f"{_usd(by.loc['q_skip', 'worst_day'])}, up to {by.loc['q_skip', 'max_size_x']:.0f}x."
               if "q_skip" in by.index else ""))


def _catchup_section(cu: dict) -> list[str]:
    t, sm, rb, ep = cu["table"], cu["summary"], cu["robust"], cu["episode"]
    L: list[str] = []
    w = L.append
    money = lambda v: _usd(v)
    f2 = lambda v: f"{v:.2f}"
    w("### 9.6 When to make the catch-up trade: at once, after an up quarter, or after a win\n")
    w("A put is sold every period. After a loss the recovery rule sizes one trade so that, if it expires out of the "
      "money, it repays the whole cumulated loss plus the normal premium. Three timings for that catch-up trade: "
      "*at the next trade* (the rule used so far); *after an up period*: only when NQ closed higher at this roll "
      "than at the previous roll, otherwise the put is still sold, at base size, and the catch-up waits; *after a "
      "win*: only when the previous trade made money; *sell only after an up period*: after a down period nothing is "
      "sold, and the next sale (after an up period) is sized to win back the whole loss: put payouts minus premiums, "
      "net of the hedge's P&L and all trading costs. $100k of notional at a time, not reinvested; quarterly puts on "
      "three roll calendars and monthly puts, from 2008 and from 1990 (6 quarterly tests, 2 monthly). The reinvested "
      "columns trade 1x a $100k account and reset the base after each new high, with margin (10% of notional) "
      "capping the size.\n")
    lab = {"fixed": "Fixed size", "always": "Catch up at the next trade", "after_up": "Catch up after an up period",
           "after_win": "Catch up after a winning trade", "skip": "Sell only after an up period, catch up then",
           "skip_fixed": "Sell only after an up period, fixed size"}
    for cad, name in (("quarterly", "ATM quarterly put"), ("monthly", "ATM monthly put")):
        x = sm[(sm.cadence == cad) & (sm.otm == 0) & (sm.hedge == "h5")].copy()
        x["timing"] = x.timing.map(lab)
        x = x[["timing", "pnl_per_year_2008", "calmar_median", "calmar_worst", "worst_day", "max_size_x",
               "capital_needed", "reinv_dd_worst", "wiped"]]
        x.columns = ["Sizing", "Profit / yr from 2008", "Calmar, median", "Calmar, worst test", "Worst day",
                     "Biggest size", "Capital needed", "Reinvested: worst drawdown", "Reinvested: wiped out"]
        w(f"**{name}, -5% hedge to expiry:**\n")
        w(_md_table(x, {"Profit / yr from 2008": money, "Calmar, median": f2, "Calmar, worst test": f2,
                        "Worst day": money, "Biggest size": lambda v: f"{v:.1f}x", "Capital needed": money,
                        "Reinvested: worst drawdown": lambda v: f"{100 * v:.0f}%",
                        "Reinvested: wiped out": lambda v: f"{int(v)} test(s)" if v else "no"}) + "\n")

    hl = {"none": "no hedge", "h5": "-5% hedge to expiry", "h5_entry": "-5% hedge, from the entry price", "cap": "delta cap"}
    for tid, title in (("after_up", "Catch up after an up period (sell every period)"),
                       ("skip", "Sell only after an up period, catch up then")):
        rows = []
        for (otm, hid), g in sm[sm.timing == tid].groupby(["otm", "hedge"], sort=False):
            q = g[g.cadence == "quarterly"].iloc[0]
            m = g[g.cadence == "monthly"].iloc[0]
            rows.append({"Strike": "ATM" if otm == 0 else f"{100 * otm:g}% OTM", "Hedge": hl[hid],
                         "Quarterly: Calmar median": q.calmar_median, "Quarterly: worst test": q.calmar_worst,
                         "Quarterly: worst day": q.worst_day, "Quarterly: biggest size": q.max_size_x,
                         "Monthly: Calmar median": m.calmar_median, "Monthly: worst test": m.calmar_worst,
                         "Monthly: worst day": m.worst_day, "Monthly: biggest size": m.max_size_x,
                         "Wiped out (reinvested)": int(q.wiped + m.wiped)})
        w(f"**{title}, every strike and hedge:**\n")
        w(_md_table(pd.DataFrame(rows), {c: f2 for c in ["Quarterly: Calmar median", "Quarterly: worst test",
                                                         "Monthly: Calmar median", "Monthly: worst test"]}
                    | {"Quarterly: worst day": money, "Monthly: worst day": money,
                       "Quarterly: biggest size": lambda v: f"{v:.0f}x", "Monthly: biggest size": lambda v: f"{v:.0f}x",
                       "Wiped out (reinvested)": lambda v: f"{int(v)} test(s)" if v else "no"}) + "\n")

    by = rb["by_start_year"].set_index("id")
    se = rb["sensitivity"]
    lo = se[se.scenario == "Implied vol -10%"].set_index("id")
    hi = se[se.scenario == "Implied vol +10%"].set_index("id")
    dc = se[se.scenario == "Double trading costs"].set_index("id")
    rows = []
    for cid in by.index:
        rows.append({"Variant (-5% hedge)": by.loc[cid, "label"], "Tests": int(by.loc[cid, "tests"]),
                     "Calmar, median": by.loc[cid, "calmar_median"], "Calmar, worst": by.loc[cid, "calmar_worst"],
                     "Worst day": by.loc[cid, "worst_day"], "Biggest size": by.loc[cid, "max_size_x"],
                     "IV -10%: Calmar worst": lo.loc[cid, "calmar_worst"], "IV -10%: worst day": lo.loc[cid, "worst_day"],
                     "IV -10%: biggest size": lo.loc[cid, "max_size_x"],
                     "IV +10%: Calmar worst": hi.loc[cid, "calmar_worst"],
                     "Double costs: Calmar worst": dc.loc[cid, "calmar_worst"]})
    w("**Robustness.** Every second start year from 1990 to 2020 on every calendar (48 quarterly tests, 16 monthly); "
      "then implied vol 10% lower or higher than the model, and double trading costs (from 2008 and 1990):\n")
    w(_md_table(pd.DataFrame(rows), {"Calmar, median": f2, "Calmar, worst": f2, "Worst day": money,
                                     "Biggest size": lambda v: f"{v:.0f}x", "IV -10%: Calmar worst": f2,
                                     "IV -10%: worst day": money, "IV -10%: biggest size": lambda v: f"{v:.0f}x",
                                     "IV +10%: Calmar worst": f2, "Double costs: Calmar worst": f2}) + "\n")

    e = ep.copy()
    e = e[["entry", "ndx_up_last_quarter", "size_x_always", "cum_loss_usd_always", "worst_cum_loss_in_quarter_usd_always",
           "size_x_after_up", "cum_loss_usd_after_up", "worst_cum_loss_in_quarter_usd_after_up"]]
    e.columns = ["Sold", "NQ up last quarter", "At once: size", "At once: loss at expiry", "At once: worst day",
                 "After up: size", "After up: loss at expiry", "After up: worst day"]
    e["NQ up last quarter"] = e["NQ up last quarter"].map({True: "yes", False: "no"})
    w("**Why it helps: the 2000-03 bust** (Feb/May/Aug/Nov calendar, from 1990, ATM, -5% hedge, cumulated loss per "
      "$100k):\n")
    w(_md_table(e, {"At once: size": lambda v: f"{v:.1f}x", "After up: size": lambda v: f"{v:.1f}x",
                    "At once: loss at expiry": money, "At once: worst day": money,
                    "After up: loss at expiry": money, "After up: worst day": money}) + "\n")

    wn = rb["wins"]
    qa, qf, qn = by.loc["q_after_up"], by.loc["q_fixed"], by.loc["q_always"]
    ma, mf = by.loc["m_after_up"], by.loc["m_fixed"]
    w(f"* **Waiting for an up quarter is the first catch-up rule that beats fixed size.** ATM quarterly with the -5% "
      f"hedge, over {wn['q_tests']} start-year and calendar tests: median Calmar {qa.calmar_median:.2f} against "
      f"{qf.calmar_median:.2f} at fixed size and {qn.calmar_median:.2f} catching up at once; worst test "
      f"{qa.calmar_worst:.2f} against {qf.calmar_worst:.2f} and {qn.calmar_worst:.2f}. It beat fixed size in "
      f"{wn['q_after_up_vs_fixed']} and catching up at once in {wn['q_after_up_vs_always']} of the {wn['q_tests']} "
      f"tests. Worst day {money(qa.worst_day)} instead of {money(qn.worst_day)}, biggest size {qa.max_size_x:.0f}x "
      f"instead of {qn.max_size_x:.0f}x.")
    w("* **Why:** in a long fall, catching up at once adds size every quarter while NQ keeps falling. Waiting for an "
      "up quarter sells base size through the fall and makes the catch-up trade only after NQ has risen for a "
      f"quarter. In 2000-03 the catch-up-at-once rule grew to {e['At once: size'].max():.0f}x and "
      f"{money(e['At once: worst day'].min())}; waiting stayed at 1x after every down quarter and reached "
      f"{money(e['After up: worst day'].min())}. Both had won the loss back by May 2003.")
    w(f"* **Monthly puts work with it too:** catch up after an up month, median Calmar {ma.calmar_median:.2f} over "
      f"{wn['m_tests']} start years (fixed monthly {mf.calmar_median:.2f}, catching up at once needed "
      f"{by.loc['m_always', 'max_size_x']:.0f}x), better than fixed size in {wn['m_after_up_vs_fixed']} of "
      f"{wn['m_tests']}, but it needs up to {ma.max_size_x:.0f}x size and a worst day of {money(ma.worst_day)}.")
    qw = sm[(sm.cadence == "quarterly") & (sm.otm == 0) & (sm.hedge == "h5") & (sm.timing == "after_win")].iloc[0]
    mw = sm[(sm.cadence == "monthly") & (sm.otm == 0) & (sm.hedge == "h5") & (sm.timing == "after_win")].iloc[0]
    w(f"* **Waiting for a winning trade instead is worse:** on quarterly puts median Calmar {qw.calmar_median:.2f} "
      f"with up to {qw.max_size_x:.0f}x size; on monthly puts {mw.calmar_median:.2f}, below waiting for an up month.")
    if "skip_episode" in cu:
        sk, sc, ms = by.loc["q_skip"], by.loc["q_skip_cap"], by.loc["m_skip"]
        lsk, lsc, lms = lo.loc["q_skip"], lo.loc["q_skip_cap"], lo.loc["m_skip"]
        x = cu["skip_episode"]
        big = x.sort_values("size_x", ascending=False).head(3).sort_values("entry")
        worst_hedge = x.loc[x.hedge_pnl_usd.idxmin()]
        w(f"* **Selling only after an up quarter, and catching up then, is worse than catching up after an up quarter "
          f"while selling every quarter.** ATM quarterly, -5% hedge, {wn['q_tests']} tests: median Calmar "
          f"{sk.calmar_median:.2f} against {qa.calmar_median:.2f}, worst test {sk.calmar_worst:.2f} against "
          f"{qa.calmar_worst:.2f}, worst day {money(sk.worst_day)} against {money(qa.worst_day)}, biggest size "
          f"{sk.max_size_x:.0f}x against {qa.max_size_x:.0f}x. It did better in only {wn['q_skip_vs_after_up']} of "
          f"{wn['q_tests']} tests. Skipping does not shrink the loss, it only waits: the whole catch-up then lands on the "
          "few up quarters, which in a long bear market are short rallies. On the Jan/Apr/Jul/Oct calendar it sold "
          + ", ".join(f"{r.size_x:.0f}x in {pd.Timestamp(r.entry):%b %Y}" for r in big.itertuples())
          + f"; in {pd.Timestamp(worst_hedge.entry):%b %Y} NQ fell through the hedge trigger and bounced back, and the "
          f"hedge lost {money(-worst_hedge.hedge_pnl_usd)} at that size (table below).")
        w(f"* **With the delta cap instead of the -5% hedge, skipping is the tamest catch-up rule:** biggest size "
          f"{sc.max_size_x:.1f}x ({lsc.max_size_x:.1f}x with implied vol 10% lower), worst day {money(sc.worst_day)}, "
          f"worst test {sc.calmar_worst:.2f}; but its median Calmar ({sc.calmar_median:.2f}) is below fixed size "
          f"({qf.calmar_median:.2f}).")
        w(f"* **Monthly puts, selling only after an up month: the steadiest Calmar of all** (worst test "
          f"{ms.calmar_worst:.2f}, {lms.calmar_worst:.2f} with implied vol 10% lower) and a worst day of "
          f"{money(ms.worst_day)}, but a lower median than catching up after an up month while selling every month "
          f"({ms.calmar_median:.2f} against {ma.calmar_median:.2f}) and up to {ms.max_size_x:.0f}x size "
          f"({lms.max_size_x:.0f}x with implied vol 10% lower). Better than monthly fixed size in "
          f"{wn['m_skip_vs_fixed']} of {wn['m_tests']} start years, better than the sell-every-month version in "
          f"{wn['m_skip_vs_after_up']}.")
    w("* **The -5% hedge is still needed:** without it the same timing rule had a worst day of "
      f"{money(sm[(sm.cadence == 'quarterly') & (sm.otm == 0) & (sm.hedge == 'none') & (sm.timing == 'after_up')].worst_day.iloc[0])} "
      "and wiped out a reinvested account; the delta cap was in between.")
    w(f"* **It is still a martingale.** If true implied vol was 10% lower than the model, the ATM quarterly version "
      f"needed {lo.loc['q_after_up', 'max_size_x']:.0f}x size and had a worst day of {money(lo.loc['q_after_up', 'worst_day'])} "
      f"(fixed size {money(lo.loc['q_fixed', 'worst_day'])}). The monthly version held up best there "
      f"({lo.loc['m_after_up', 'max_size_x']:.0f}x, {money(lo.loc['m_after_up', 'worst_day'])}). Cap the size, or "
      "check live premiums against the model.")
    if "skip_episode" in cu:
        x = cu["skip_episode"].copy()
        x["ndx_up_last_quarter"] = x.ndx_up_last_quarter.map({True: "yes", False: "no"})
        x.columns = ["Sold", "NQ up last quarter", "Size", "Quarter P&L", "of which hedge", "Loss at expiry",
                     "Worst day"]
        w("**Selling only after an up quarter in 2000-03** (Jan/Apr/Jul/Oct calendar, from 1990, ATM, -5% hedge, per "
          "$100k; size 0 = skipped):\n")
        w(_md_table(x, {"Size": lambda v: f"{v:.1f}x", "Quarter P&L": money, "of which hedge": money,
                        "Loss at expiry": money, "Worst day": money}) + "\n")
    w("* Full results: [`results/catchup_summary.csv`](../results/catchup_summary.csv) (every strike, hedge and "
      "timing), [`results/catchup_study.csv`](../results/catchup_study.csv), "
      "[`results/catchup_robustness.csv`](../results/catchup_robustness.csv), "
      "[`results/catchup_crash_2000_03.csv`](../results/catchup_crash_2000_03.csv), "
      "[`results/catchup_skip_2000_03.csv`](../results/catchup_skip_2000_03.csv).\n")
    return L


def _mix_tldr(mx: dict) -> str:
    rec, m, m8 = mx["1990"]["recovery"].set_index("id"), mx["1990"]["mixes"].set_index("id"), mx["2008"]["mixes"].set_index("id")
    c = mx["1990"]["corr"]["monthly_pnl"]
    return (f"11. **Recovery times and mixing versions (section 9.7).** Since 1990 the longest stretch below an old "
            f"P&L high was {rec.loc['fixed', 'longest_years']:.1f} years at fixed size, "
            f"{rec.loc['v1', 'longest_years']:.1f} for version 1 (catch up after an up quarter) and "
            f"{rec.loc['m2', 'longest_years']:.1f} for the monthly versions. Two rules on the same puts move together "
            f"(monthly P&L correlation {c.loc['v1', 'v2']:.2f}); different roll dates diversify "
            f"({c.loc['v1', 'v1_jan']:.2f}-{c.loc['v1', 'v1_feb']:.2f}). Best mix: half version 1 spread over the three "
            f"quarterly calendars, half monthly version 2: Calmar {m.loc['ladder+m2', 'calmar']:.2f} from 1990 and "
            f"{m8.loc['ladder+m2', 'calmar']:.2f} from 2008, longest stretch below the high "
            f"{m.loc['ladder+m2', 'longest_years']:.1f} years.")


def _mix_section(mx: dict) -> list[str]:
    """mx = {"1990": {...}, "2008": {...}} from nqput.mix: recovery tables, correlations, mixes."""
    L: list[str] = []
    w = L.append
    money = lambda v: _usd(v)
    f2 = lambda v: f"{v:.2f}"
    yrs = lambda v: f"{v:.1f} yrs"
    a, b = mx["1990"], mx["2008"]
    w("### 9.7 Recovery times, and running several versions together\n")
    w("Each version is one book of $100k base notional with its own loss ledger (its catch-up only sees its own "
      "losses), not reinvested, ATM put with the -5% hedge to expiry unless noted; daily marked P&L from "
      f"{a['books']['pnl'].index[0]:%d %b %Y} (and from {b['books']['pnl'].index[0]:%d %b %Y}) to "
      f"{a['books']['pnl'].index[-1]:%d %b %Y}. *Below the old high* = total P&L under its highest level so far; "
      "the stretch ends the day P&L is back at that high. *Loss campaign* = periods from the first loss until the "
      "cumulated loss is won back.\n")
    rec = a["recovery"].set_index("id")
    rec8 = b["recovery"].set_index("id")
    rows = []
    for sid, r in rec.iterrows():
        r8 = rec8.loc[sid]
        rows.append({"Version": r.label, "Calmar 1990+ / 2008+": f"{r.calmar:.2f} / {r8.calmar:.2f}",
                     "Worst drawdown": money(r.max_drawdown),
                     "Longest below old high, 1990+": f"{r.longest_years:.1f} yrs ({r.longest_from:%b %Y} to "
                     f"{r.longest_to:%b %Y})" if pd.notna(r.longest_to) else f"{r.longest_years:.1f} yrs (open)",
                     "Longest, 2008+": yrs(r8.longest_years),
                     "Drawdowns > $10k": int(r.deep_drawdowns), "... median length": f"{r.deep_median_months:.0f} months",
                     "... over 1 year": int(r.deep_over_1y),
                     "Longest loss campaign": f"{int(r.longest_campaign_periods)} "
                     + ("months" if sid.startswith("m") else "quarters")})
    w("**Recovery times** (drawdown counts and lengths from 1990):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")
    c = a["corr"]["monthly_pnl"]
    names = {"fixed": "Fixed", "v1": "V1 Mar", "v1_jan": "V1 Jan", "v1_feb": "V1 Feb", "v2": "V2", "v2_cap": "V2 cap",
             "m1": "Monthly V1", "m2": "Monthly V2"}
    cc = c.rename(index=names, columns=names).reset_index().rename(columns={"index": ""})
    w("**Correlation of monthly P&L, from 1990** (V1 = sell every quarter, catch up after an up quarter; V2 = sell "
      "only after an up quarter; Mar/Jan/Feb = roll calendar):\n")
    w(_md_table(cc, {k: f2 for k in names.values()}) + "\n")
    m, m8 = a["mixes"].set_index("id"), b["mixes"].set_index("id")
    rows = []
    for mid, r in m.iterrows():
        r8 = m8.loc[mid]
        rows.append({"Mix (total base $100k)": r.label,
                     "Calmar 1990+": r.calmar, "Its parts, 1990+: best / average": f"{r.best_component_calmar:.2f} / "
                     f"{r.avg_component_calmar:.2f}", "Calmar 2008+": r8.calmar,
                     "Its parts, 2008+: best / average": f"{r8.best_component_calmar:.2f} / {r8.avg_component_calmar:.2f}",
                     "Worst drawdown vs its parts": f"{100 * r.dd_ratio:.0f}% / {100 * r8.dd_ratio:.0f}%",
                     "Longest below old high, 1990+ / 2008+": f"{r.longest_years:.1f} / {r8.longest_years:.1f} yrs"})
    w("**Running versions together.** *Worst drawdown vs its parts* = the mix's worst drawdown as a % of the "
      "weighted sum of its parts' worst drawdowns (100% = no diversification), from 1990 / from 2008:\n")
    w(_md_table(pd.DataFrame(rows), {"Calmar 1990+": f2, "Calmar 2008+": f2}) + "\n")
    f, v1, m1, m2 = rec.loc["fixed"], rec.loc["v1"], rec.loc["m1"], rec.loc["m2"]
    lm, lm8 = m.loc["ladder+m2"], m8.loc["ladder+m2"]
    lad, lad8 = m.loc["ladder"], m8.loc["ladder"]
    w(f"* **Catching up shortens recovery a lot.** Fixed size stayed below its March 2000 high for "
      f"{f.longest_years:.1f} years (until {f.longest_to:%b %Y}); version 1 for {v1.longest_years:.1f} years (until "
      f"{v1.longest_to:%b %Y}). Since 2008 the longest stretch on the Mar/Jun/Sep/Dec calendar was about "
      f"{rec8.loc['v1', 'longest_years']:.0f} years (2011-13), with or without catching up.")
    yrs = (f"{m1.longest_years:.1f} years for both" if f"{m1.longest_years:.1f}" == f"{m2.longest_years:.1f}"
           else f"{m1.longest_years:.1f} and {m2.longest_years:.1f} years")
    w(f"* **Monthly versions recover fastest:** longest stretch below the high {yrs} since "
      f"1990, typical drawdown over in about {m2.deep_median_months:.0f} months, only {int(m2.deep_over_1y)} longer than "
      f"a year. The price is deeper drawdowns ({money(m2.max_drawdown)} for monthly version 2) and larger sizes.")
    w(f"* **Two rules on the same puts barely diversify:** monthly P&L correlation {c.loc['v1', 'v2']:.2f} (version 1 "
      f"and 2, same calendar), {c.loc['m1', 'm2']:.2f} (the two monthly versions), {c.loc['v1', 'fixed']:.2f} (version "
      f"1 and fixed size). **Different roll dates do:** {c.loc['v1', 'v1_jan']:.2f}-{c.loc['v1', 'v1_feb']:.2f} between "
      f"version 1 on different calendars, {c.loc['v1', 'm2']:.2f} between version 1 and monthly version 2.")
    w(f"* **Spreading version 1 over the three calendars** gives up the lucky Mar/Jun/Sep/Dec result from 1990 "
      f"(Calmar {lad.calmar:.2f} against {lad.best_component_calmar:.2f}) but is better than the average calendar "
      f"({lad.avg_component_calmar:.2f}), and from 2008 it beats every single calendar ({lad8.calmar:.2f} against "
      f"{lad8.best_component_calmar:.2f}). Its worst drawdown is {100 * lad.dd_ratio:.0f}% / {100 * lad8.dd_ratio:.0f}% "
      "of the parts'.")
    w(f"* **Best mix tested: half version 1 spread over the three quarterly calendars, half monthly version 2.** Calmar "
      f"{lm.calmar:.2f} from 1990 and {lm8.calmar:.2f} from 2008, at or above its best part in both; worst drawdown "
      f"{100 * lm.dd_ratio:.0f}% / {100 * lm8.dd_ratio:.0f}% of its parts'; longest stretch below the old high "
      f"{lm.longest_years:.1f} years from 1990 (version 1 alone {v1.longest_years:.1f}).")
    w("* Files: [`results/mix_recovery.csv`](../results/mix_recovery.csv), "
      "[`results/mix_combinations.csv`](../results/mix_combinations.csv), "
      "[`results/mix_correlation.csv`](../results/mix_correlation.csv), "
      "[`results/mix_weekly_pnl.csv`](../results/mix_weekly_pnl.csv).\n")
    return L


def _reinvest_section(rs: pd.DataFrame) -> list[str]:
    L: list[str] = []
    w = L.append
    h = rs[(rs.variant == "Hedge from -5% to expiry") & (rs.base_x_account == 1.0)].copy()
    h["test"] = h.start_year.astype(str) + " " + h.calendar.str[:3]
    w("### 9.3 Reinvesting after each successful series\n")
    w("Account of $100k, base trade = puts on 1x the account. With reinvesting, every time a quarter ends at a new "
      "account high (a losing series fully won back) the base is reset to 1x the new account value; during a losing "
      "series it stays fixed. Calmar here is the standard one: compound annual growth (CAGR) divided by the largest "
      "drawdown as a % of the account's peak. (Without reinvesting this differs from the dollar Calmar above, which "
      "uses the average yearly profit on the starting account.)\n")
    rows = []
    for z in ("Recovery rule", "Fixed size"):
        for rv in (False, True):
            x = h[(h.sizing == z) & (h.reinvest == rv)].set_index("test")
            m = x.loc["2008 Mar"]
            rows.append({"Sizing": z, "Reinvest": "yes" if rv else "no",
                         "End value of $100k (2008)": m.final_equity, "CAGR (2008)": m.cagr, "Max drawdown (2008)": m.max_dd_pct,
                         "Calmar (2008)": m.calmar, "Calmar, median of 6 tests": x.calmar.median(),
                         "Worst drawdown, 6 tests": x.max_dd_pct.max()})
    t = pd.DataFrame(rows)
    pct = lambda v: f"{100 * v:.1f}%"
    w(_md_table(t, {"End value of $100k (2008)": _usd, "CAGR (2008)": pct, "Max drawdown (2008)": pct,
                    "Calmar (2008)": lambda v: f"{v:.2f}", "Calmar, median of 6 tests": lambda v: f"{v:.2f}",
                    "Worst drawdown, 6 tests": pct}) + "\n")
    rec = h[h.sizing == "Recovery rule"]
    r90 = rec[(rec.start_year == 1990)]
    w(f"* From 2008 reinvesting lifts Calmar because CAGR rises while the worst drawdown barely changes: that drawdown "
      f"came in 2008-09, before there was anything to reinvest.")
    w(f"* From 1990 the dot-com crash arrives after ten years of compounding, so the drawdown grows with the account: "
      f"with the recovery rule the worst drawdown goes from {pct(r90[~r90.reinvest].max_dd_pct.min())}-"
      f"{pct(r90[~r90.reinvest].max_dd_pct.max())} to {pct(r90[r90.reinvest].max_dd_pct.min())}-"
      f"{pct(r90[r90.reinvest].max_dd_pct.max())}, while Calmar moves only from "
      f"{r90[~r90.reinvest].calmar.min():.2f}-{r90[~r90.reinvest].calmar.max():.2f} to "
      f"{r90[r90.reinvest].calmar.min():.2f}-{r90[r90.reinvest].calmar.max():.2f}.")
    w("* At fixed size, reinvesting leaves the median Calmar unchanged; the drawdowns grow in proportion to the growth.")
    w("* Full grid (leverage 0.5x-2x, naked put too): [`results/reinvest_study.csv`](../results/reinvest_study.csv).\n")
    return L



def _combo_section(cb: dict, calmar_tests: pd.DataFrame | None = None) -> list[str]:
    from . import combo as C
    L: list[str] = []
    w = L.append
    t0, t1, yrs = cb["period"]
    sa = cb["standalone"].set_index("strategy")
    mix = cb["mix"]
    pyr = sa.loc[C.PYR_LABEL["pyr7"]]
    k_ = lambda p, q, k: mix[(mix.pyramid == C.PYR_LABEL[p]) & (mix.puts == C.PUT_LABEL[q]) & (mix.put_units == k)].iloc[0]
    best = lambda p, q: mix[(mix.pyramid == C.PYR_LABEL[p]) & (mix.puts == C.PUT_LABEL[q]) & (mix.note == "best Calmar")].iloc[0]
    m6 = cb["mix_margin6"]
    m6r = lambda k: m6[(m6.pyramid == C.PYR_LABEL["pyr7"]) & (m6.puts == C.PUT_LABEL["rec"]) & (m6.put_units == k)].iloc[0]
    pct = lambda v: f"{100 * v:.0f}%"
    w("## 10. Combined with the NQ pyramid strategy (one account)\n")
    w("The pyramid study (repo NQPyramidingUP, its chosen version: buy when NQ has recovered 70% of a 5% pullback, add "
      "a unit every +1% with a 1% stop on each, sell everything at +20%, and sell 20-delta 7-day calls against every "
      "contract) is long only while NQ rallies. After a fall it is stopped out and sits flat, so it needs little capital "
      "exactly when the puts here need the most. In one account, one strategy's spare capital can carry the other's need.\n")
    w(f"Both are measured the same way: US dollars per $100k unit, never reinvested, daily closes, {t0:%d %b %Y} to "
      f"{t1:%d %b %Y} ({yrs:.1f} years). The puts are the ATM put with the delta hedge from -5% kept to expiry (section "
      "9.2), with the recovery rule or at fixed size. **Calmar** = average profit per year / worst drawdown. **Capital in "
      f"use** = margin (pyramid: {100 * C.PYR_MARGIN:.1f}% of the NQ held, about $3k per MNQ; puts: {100 * C.PUT_MARGIN:.0f}% "
      "of the put notional) + the drawdown from the high. In one account the margins add up, but the drawdown is that of "
      "the combined P&L.\n")
    t = sa.reset_index()[["strategy", "profit_per_year", "worst_drawdown", "drawdown_trough", "calmar", "peak_capital",
                          "return_on_peak_capital"]]
    t.columns = ["Alone, per $100k unit", "Profit per year", "Worst drawdown", "Low point", "Calmar",
                 "Peak capital in use", "Profit / peak capital"]
    t["Worst drawdown"] = -t["Worst drawdown"]
    fm = {"Profit per year": _usd, "Worst drawdown": _usd, "Calmar": lambda v: f"{v:.2f}", "Peak capital in use": _usd,
          "Profit / peak capital": pct}
    w(_md_table(t, fm) + "\n")
    ref = cb.get("reference") or {}
    if ref:
        w(f"The pyramid's figures come from its daily equity curve from {t0:%d %b %Y}, so its worst drawdown here "
          f"({_usd(-pyr.worst_drawdown)}) is a little smaller than in its own intraday report ({_usd(ref['max_drawdown'])}), "
          f"and Calmar is {pyr.calmar:.2f} instead of {ref['calmar']:.2f}.\n")
    if calmar_tests is not None:
        ct = calmar_tests[(calmar_tests.variant == "Hedge from -5% to expiry") & (calmar_tests.start_year == 2008)
                          & (calmar_tests.calendar == "Mar/Jun/Sep/Dec")].set_index("sizing")
        w(f"The puts' Calmar differs slightly from section 9.2 ({ct.loc['Recovery rule', 'calmar']:.2f} / "
          f"{ct.loc['Fixed size', 'calmar']:.2f}): same worst drawdown, but this window ends on {t1:%d %b %Y}, the pyramid "
          "data's last day.\n")
    w("**One pyramid unit plus k put units** (each $100k):\n")
    keep = mix.put_units.isin([1, 2, 3]) | (mix.note == "best Calmar") | (
        (mix.note == "equal worst drawdown") & (mix.puts == C.PUT_LABEL["rec"]))
    x = mix[keep].copy()
    x["Mix"] = x.pyramid + " + " + x.puts.str.lower()
    x["k"] = x.put_units.map(lambda v: f"{v:g}") + np.where(x.note != "", " (" + x.note + ")", "")
    x["worst_drawdown"] = -x.worst_drawdown
    x = x[["Mix", "k", "profit_per_year", "worst_drawdown", "drawdown_trough", "calmar", "peak_capital",
           "peak_capital_if_separate", "return_on_peak_capital"]]
    x.columns = ["Mix", "Put units", "Profit per year", "Worst drawdown", "Low point", "Calmar",
                 "Peak capital, one account", "Peak capital, two accounts", "Profit / peak capital"]
    w(_md_table(x, {"Profit per year": _usd, "Worst drawdown": _usd, "Calmar": lambda v: f"{v:.2f}",
                    "Peak capital, one account": _usd, "Peak capital, two accounts": _usd,
                    "Profit / peak capital": pct}) + "\n")
    r1, r2, r3, rb = k_("pyr7", "rec", 1), k_("pyr7", "rec", 2), k_("pyr7", "rec", 3), best("pyr7", "rec")
    f1, fb = k_("pyr7", "fix", 1), best("pyr7", "fix")
    n1, n2, nb = k_("pyr0", "rec", 1), k_("pyr0", "rec", 2), best("pyr0", "rec")
    w(f"* **Calmar rises with the recovery-rule puts:** {pyr.calmar:.2f} alone, {r1.calmar:.2f} with 1 put unit, "
      f"{r2.calmar:.2f} with 2 and {r3.calmar:.2f} with 3, peaking at {rb.calmar:.2f} with about {rb.put_units:g} units. "
      "Beyond that the puts dominate and Calmar slides back toward their own "
      f"{sa.loc[C.PUT_LABEL['rec'] + ' (-5% hedge)'].calmar:.2f}.")
    w(f"* **Fixed-size puts barely move it** ({f1.calmar:.2f} with 1 unit, at most {fb.calmar:.2f}). They earn little "
      "per unit, and their losses fell in the same 2025 sell-off that produced the pyramid's worst drawdown.")
    w(f"* **Without the weekly calls the gain is bigger:** {sa.loc[C.PYR_LABEL['pyr0']].calmar:.2f} alone, "
      f"{n1.calmar:.2f} with 1 unit, {n2.calmar:.2f} with 2, {nb.calmar:.2f} at best. That version's worst drawdown "
      "(2018-19) had nothing to do with put losses.")
    w(f"* **One account needs less than two separate ones:** at 1 + 2 units, {_usd(r2.peak_capital)} at the peak instead "
      f"of {_usd(r2.peak_capital_if_separate)} ({pct(r2.capital_saved_by_one_account)} less), because the two peaks came "
      "at different times.")
    w(f"* **But profit per dollar of capital does not improve.** Profit / peak capital is {pct(pyr.return_on_peak_capital)} "
      f"for the pyramid alone, {pct(r1.return_on_peak_capital)} at 1 + 1, {pct(r2.return_on_peak_capital)} at 1 + 2 and "
      f"{pct(rb.return_on_peak_capital)} at the best-Calmar mix. The recovery rule's margin is the cost: up to "
      f"{_usd(cb['by_year'].puts_rec_peak_margin.max())} per unit in {cb['by_year'].puts_rec_peak_margin.idxmax()}, when it "
      f"held {cb['frame'].notional_rec.max() / 1e5:.1f}x size. With a 6% put margin "
      f"instead of 10% it is about break-even ({pct(m6r(1).return_on_peak_capital)} at 1 + 1, "
      f"{pct(m6r(2).return_on_peak_capital)} at 1 + 2).\n")
    st = cb["states"].reset_index()
    st = st[["market", "share_of_days", "pyramid_notional", "pyramid_margin", "puts_rec_margin",
             "pyramid_capital_in_use", "puts_rec_capital_in_use"]]
    st.columns = ["Market", "Share of days", "Pyramid: NQ held", "Pyramid: margin", "Puts (recovery): margin",
                  "Pyramid: capital in use", "Puts (recovery): capital in use"]
    w("**Does the pyramid free up capital when the market is down?** Daily averages per $100k unit, by how far NDX was "
      "below its 52-week high:\n")
    w(_md_table(st, {"Share of days": pct, "Pyramid: NQ held": _usd, "Pyramid: margin": _usd,
                     "Puts (recovery): margin": _usd, "Pyramid: capital in use": _usd,
                     "Puts (recovery): capital in use": _usd}) + "\n")
    ov = cb["overlap"]
    po = ov[ov.strategy == C.PUT_LABEL["rec"]]
    pp = ov[ov.strategy == C.PYR_LABEL["pyr7"]]
    w("![Combined with the pyramid](figures/8_combined_with_pyramid.png)\n")
    w("Worst drawdowns of each strategy, and what the other one did over the same dates:\n")
    o = ov.copy()
    sg = lambda v: "" if pd.isna(v) else ("$0" if round(v) == 0 else _money(v, True))
    o["Other strategy, same dates"] = np.where(o.strategy == C.PYR_LABEL["pyr7"],
                                               o.puts_rec_same_dates.map(lambda v: f"puts (recovery) {sg(v)}"),
                                               o.pyr7_same_dates.map(lambda v: f"pyramid {sg(v)}"))
    o = o[o.strategy != C.PUT_LABEL["fix"]][["strategy", "from", "to", "ndx_move", "drawdown", "Other strategy, same dates"]]
    o.columns = ["Strategy", "From", "To", "NDX", "Drawdown", "Other strategy, same dates"]
    w(_md_table(o, {"NDX": lambda v: f"{100 * v:+.0f}%", "Drawdown": _usd}) + "\n")
    flat = po[po.pyr7_same_dates == 0]
    both = po[po.pyr7_same_dates < 0]
    w(f"* **Yes for margin.** Near its high the pyramid held {_usd(cb['states'].pyramid_notional.iloc[0])} of NQ on average; "
      f"5% or more below it, only {_usd(cb['states'].pyramid_notional.iloc[1:].min())}-"
      f"{_usd(cb['states'].pyramid_notional.iloc[1:].max())}. The recovery puts' margin moved the other way. Day by day "
      f"the two margins were unrelated (correlation {cb['margin_corr']:.2f}), not opposite.")
    w(f"* **Yes in long bear markets:** in {len(flat)} of the puts' {len(po)} worst drawdowns ("
      + ", ".join(f"{r['from']:%Y}" for _, r in flat.iterrows())
      + ") the pyramid sat flat and lost nothing.")
    w("* **No in choppy corrections:** in "
      + ", ".join(f"{r['from']:%b %Y}-{r['to']:%b %Y} (pyramid {_usd(r.pyr7_same_dates)})" for _, r in both.iterrows())
      + " both lost at the same time. The pyramid had bought the rally and was stopped out on the way down, just as the puts "
        "went in the money. That is the joint risk to plan for.")
    w(f"* In the pyramid's own worst drawdowns (whipsaws near highs) the puts did little either way "
      f"({_money(pp.puts_rec_same_dates.min(), True)} to {_money(pp.puts_rec_same_dates.max(), True)}).")
    mc = cb["monthly_corr"]
    w(f"* Monthly P&L correlation with the pyramid: {mc.loc['pyr7', 'puts_rec']:.2f} (recovery rule), "
      f"{mc.loc['pyr7', 'puts_fix']:.2f} (fixed). Both make money in rising years.\n")
    by = cb["by_year"].reset_index()
    by = by[["year", "ndx_move", "pyramid_pnl", "puts_rec_pnl", "puts_fix_pnl", "one_to_one_rec_pnl",
             "one_to_two_rec_pnl", "pyramid_peak_margin", "puts_rec_peak_margin"]]
    by.columns = ["Year", "NDX", "Pyramid", "Puts, recovery", "Puts, fixed", "Pyramid + 1 put unit (recovery)",
                  "Pyramid + 2 put units (recovery)", "Pyramid peak margin", "Puts (recovery) peak margin"]
    by["Year"] = by.Year.astype(str)
    by.loc[by.index[0], "Year"] += f" (from {t0:%d %b})"
    by.loc[by.index[-1], "Year"] += " YTD"
    w("P&L by year, per $100k unit:\n")
    w(_md_table(by, {"NDX": lambda v: f"{100 * v:+.0f}%", "Pyramid": _usd, "Puts, recovery": _usd, "Puts, fixed": _usd,
                     "Pyramid + 1 put unit (recovery)": _usd, "Pyramid + 2 put units (recovery)": _usd,
                     "Pyramid peak margin": _usd,
                     "Puts (recovery) peak margin": _usd}) + "\n")
    w(f"**Takeaway:** add 1-2 recovery-rule put units per pyramid unit. Calmar rises from {pyr.calmar:.2f} to "
      f"{r1.calmar:.2f}-{r2.calmar:.2f}, profit rises by {_usd(r1.profit_per_year - pyr.profit_per_year)}-"
      f"{_usd(r2.profit_per_year - pyr.profit_per_year)} a year, and the shared account needs "
      f"{pct(r1.capital_saved_by_one_account)}-{pct(r2.capital_saved_by_one_account)} less capital than two separate "
      f"ones. Going to about {rb.put_units:g} units maximises Calmar ({rb.calmar:.2f}), but needs "
      f"{_usd(rb.peak_capital)} of peak capital per pyramid unit.\n")
    w("Files: [`results/combo_pyramid_mix.csv`](../results/combo_pyramid_mix.csv) (all mixes, 10% and 6% put margin), "
      "`combo_pyramid_market_state.csv`, `combo_pyramid_overlap.csv`, `combo_pyramid_by_year.csv`, and "
      "[`results/combo_pyramid_daily.csv`](../results/combo_pyramid_daily.csv) (daily P&L and notional of both "
      "strategies). Inputs: `data/external/nqpyramidingup/` (see its SOURCE.md). Code: `nqput/combo.py`.\n")
    if "underwater" in cb:
        L.extend(_underwater_section(cb))
    return L


def _dur(days: float) -> str:
    """Calendar days as months, or years from 12 months up."""
    if days >= 365:
        return f"{days / 365.25:.1f} years"
    m = days / 30.44
    return f"{m:.0f} months" if m >= 1.5 else f"{days:.0f} days"


def _underwater_section(cb: dict) -> list[str]:
    L: list[str] = []
    w = L.append
    t0, t1, _ = cb["period"]
    u = cb["underwater"].set_index("key")
    cols = ["pyramid", "1+1", "1+2", "puts"]
    w("### 10.1 Combined P&L, and how long it stays below an old high\n")
    w(f"One pyramid unit plus 1 or 2 put units (-5% hedge, recovery rule), in dollars, never reinvested, "
      f"{t0:%d %b %Y} to {t1:%d %b %Y}. \"Below the old high\" means the total P&L is under the highest total "
      "reached so far. The stretch ends on the day the P&L is back at that high.\n")
    w("![Combined P&L and time below the old high](figures/9_combined_pnl_drawdowns.png)\n")

    def span(r, which):
        to = r[f"{which}_to"]
        end = f"{to:%b %Y}" if to is not None and not pd.isna(to) else "not yet"
        return f"{_dur(r[f'{which}_days'])} ({r[f'{which}_from']:%b %Y} to {end}, low {_usd(-r[f'{which}_depth'])})"

    rows = [
        ("Total P&L", lambda r: _usd(r.total_pnl)),
        ("Profit per year", lambda r: _usd(r.profit_per_year)),
        ("Worst drawdown", lambda r: f"{_usd(-r.worst_drawdown)} ({r.worst_drawdown_date:%b %Y})"),
        ("Calmar", lambda r: f"{r.calmar:.2f}"),
        ("Longest time below an old high", lambda r: span(r, "longest")),
        ("Second longest", lambda r: span(r, "second")),
        ("Drawdowns deeper than $25k", lambda r: f"{r.n_drawdowns_over_25k}"),
        ("... back at the high within 3 months", lambda r: f"{r.back_within_3m}"),
        ("... back in 3 to 12 months", lambda r: f"{r.back_in_3_to_12m}"),
        ("... back after more than 12 months", lambda r: f"{r.back_after_12m}"),
        ("Share of days below the old high", lambda r: f"{100 * r.share_days_below_high:.0f}%"),
        ("Share of days more than $50k below", lambda r: f"{100 * r.share_days_50k_below:.0f}%"),
        ("Share of days more than $100k below", lambda r: f"{100 * r.share_days_100k_below:.0f}%"),
        ("Whole calendar years below the old high", lambda r: r.whole_years_below_high.replace(" ", ", ") or "none"),
        (f"Now ({t1:%d %b %Y})", lambda r: (f"{_usd(r.now_below_high)} below the {r.now_since:%d %b %Y} high "
                                            f"({_dur(r.now_days)})") if r.now_days else "at its high"),
    ]
    t = pd.DataFrame({"": [n for n, _ in rows],
                      **{u.loc[c, "series"]: [f(u.loc[c]) for _, f in rows] for c in cols}})
    w(_md_table(t) + "\n")

    def episodes_table(key):
        ep = cb["episodes"][key]
        ep = ep[(ep.depth >= 50_000) | (ep.days_below_high >= 182) | ep.ongoing].copy()
        out = pd.DataFrame({
            "Old high": ep.old_high_date.dt.strftime("%d %b %Y"),
            "Low": ep.low_date.dt.strftime("%d %b %Y"),
            "Drawdown": (-ep.depth).map(_usd),
            "Back at the old high": [("not yet" if o else f"{d:%d %b %Y}") for d, o in zip(ep.back_at_high, ep.ongoing)],
            "Time below the high": [_dur(d) + (" so far" if o else "") for d, o in zip(ep.days_below_high, ep.ongoing)],
            "Falling": ep.days_falling.map(_dur),
            "Climbing back": [("at the low now" if o and d == 0 else _dur(d) + (" so far" if o else ""))
                              for d, o in zip(ep.days_recovering, ep.ongoing)],
        })
        return _md_table(out)
    w("**Every stretch of 6+ months or $50k+ below the old high, pyramid + 2 put units:**\n")
    w(episodes_table("1+2") + "\n")
    w("<details><summary>The same list for the pyramid alone</summary>\n")
    w(episodes_table("pyramid") + "\n")
    w("</details>\n")
    p, c2 = u.loc["pyramid"], u.loc["1+2"]
    w(f"* **The combined P&L is below its old high most of the time** ({100 * c2.share_days_below_high:.0f}% of days, "
      f"the same as the pyramid alone at {100 * p.share_days_below_high:.0f}%). It makes new highs in short bursts during "
      "rallies, then gives part back. What matters is how deep and for how long.")
    w(f"* **The puts shorten the long dry spells.** Longest stretch: {_dur(c2.longest_days)} instead of "
      f"{_dur(p.longest_days)}; second longest {_dur(c2.second_days)} instead of {_dur(p.second_days)}. Whole calendar "
      f"years without getting back to the high: {c2.whole_years_below_high.replace(' ', ', ') or 'none'} instead of "
      f"{p.whole_years_below_high.replace(' ', ', ')}. The puts keep earning in sideways years, when the pyramid is "
      "stopped out or flat.")
    e2 = cb["episodes"]["1+2"]
    quick = e2[(e2.depth >= 100_000) & (e2.days_below_high <= 91)].sort_values("depth", ascending=False)
    yrs = cb["period"][2]
    w(f"* **Plan for 1 to {c2.longest_days / 365.25:.1f} years under water, {c2.back_after_12m} times in {yrs:.0f} "
      f"years.** That many of the {c2.n_drawdowns_over_25k} drawdowns deeper than $25k took more than a year to win "
      f"back. {c2.back_within_3m} were back within 3 months, including sharp drops of $100k+ ("
      + ", ".join(f"{r.old_high_date:%b %Y} {_usd(-r.depth)}" for r in quick.head(3).itertuples()) + ").")
    w(f"* **More dips, slightly deeper, but shorter dry spells:** worst {_usd(-c2.worst_drawdown)} vs "
      f"{_usd(-p.worst_drawdown)}, and {c2.n_drawdowns_over_25k} dips deeper than $25k vs {p.n_drawdowns_over_25k}. Part "
      "of the higher count is long stretches splitting in two: the puts' income lifts the total back to its high in "
      "between (April 2011 splits the pyramid's 2010-13 stretch).")
    if c2.now_days:
        w(f"* **Now:** {_usd(c2.now_below_high)} below the {c2.now_since:%d %b %Y} high, {_dur(c2.now_days)} into the "
          "stretch.\n")
    w("Files: [`results/combo_pyramid_drawdowns.csv`](../results/combo_pyramid_drawdowns.csv) (every stretch below the "
      "high, for all four lines), [`results/combo_pyramid_underwater.csv`](../results/combo_pyramid_underwater.csv) "
      "(the summary above).\n")
    return L


def _markdown(df, ctx, runs, grid, grid01, pt, sy, sens, lad, cal, pao, snap, camp) -> str:
    mp = ctx.mp
    settled = pt[pt.status == "settled"]
    nq = A.NAKED.name
    nh, fx, rc = A.NO_HEDGE.name, A.FIXED.name, A.RECOVER.name
    ps10, ps20 = A.STRUCTURES[2].name, A.STRUCTURES[4].name
    base = _row(grid, nq, nh, fx)
    fut = _row(grid, A.BENCH.name, nh, fx)
    rec = _row(grid, nq, nh, rc)
    p10 = _row(grid, ps10, nh, fx)
    cap = _row(grid, nq, A.HEDGES[4].name, fx)
    dh = _row(grid, nq, A.HEDGES[1].name, fx)
    first, last = settled.entry.iloc[0], settled.expiry.iloc[-1]
    wins = settled.naked_pnl_pct_notional > 0
    q = snap["indicative_quotes"][0]
    op = snap.get("open_position", {})
    vrp = A.vrp_stats(ctx)
    avg_win = settled.naked_pnl_pct_notional[settled.naked_pnl_pct_notional > 0].mean()
    avg_loss = settled.naked_pnl_pct_notional[settled.naked_pnl_pct_notional < 0].mean()
    wings = grid[(grid.hedge == A.NO_HEDGE.name) & (grid.sizing == A.FIXED.name)].set_index("structure")
    sens_dh = sens[sens.strategy.str.contains("Delta hedge daily")].set_index("scenario")
    sy_r = sy.groupby("strategy").ruined.apply(lambda s: int((s.fillna("").astype(str).str.len() > 0).sum()))
    n_years = sy.start_year.nunique()
    calp = cal.copy()

    def calrow(cal_name, st, hd, sz):
        r = calp[(calp.calendar == cal_name) & (calp.structure == st) & (calp.hedge == hd) & (calp.sizing == sz)]
        return r.iloc[0]

    rec_ruins = {k: sy_r.get(f"{s} | {nh} | {z}", 0) for k, s, z in
                 [("naked", nq, rc), ("ps10", ps10, rc), ("ps20", ps20, rc), ("once", nq, A.SIZINGS[2].name)]}
    by_year = A.premium_by_year(pt)
    dec = settled.assign(decade=(pd.to_datetime(settled.entry).dt.year // 10 * 10).astype(str) + "s")
    dec_t = dec.groupby("decade").agg(rolls=("entry", "size"), iv=("atm_iv_3m_pct", "mean"),
                                       prem=("put_premium_pct", "mean"), usd=("put_premium_usd_per_NQ", "mean"),
                                       itm=("expired_itm", "mean"), pnl=("naked_pnl_pct_notional", "mean")).reset_index()
    dec_t.columns = ["Decade", "Rolls", "Avg 3M ATM IV %", "Avg premium % of notional", "Avg premium $ per NQ",
                     "Share expired ITM", "Avg naked P&L % per qtr"]
    dec_fmt = {"Avg 3M ATM IV %": lambda v: f"{v:.1f}", "Avg premium % of notional": lambda v: f"{v:.2f}",
               "Avg premium $ per NQ": lambda v: f"${v:,.0f}", "Share expired ITM": lambda v: f"{100 * v:.0f}%",
               "Avg naked P&L % per qtr": lambda v: f"{v:+.2f}"}

    L: list[str] = []
    w = L.append
    w("# Selling 3-month ATM puts on Nasdaq-100 futures (NQ): backtest 1986-2026\n")
    w(f"*Data through {snap['as_of']}. {len(settled)} settled quarterly rolls, {first} to {last}. "
      "All option prices are **model estimates** (free historical NQ option quotes do not exist). "
      "See [Method](#1-what-was-tested) and [Limitations](#10-limitations).*\n")
    w("## TL;DR: what to take from this\n")
    w(f"1. **Premiums.** A 3-month ATM put on NQ paid on average **{settled.put_premium_pct.mean():.1f}% of notional** "
      f"(median {settled.put_premium_pct.median():.1f}%, range {settled.put_premium_pct.min():.1f}% in 2017 to "
      f"{settled.put_premium_pct.max():.1f}% in 2001). At today's index that is about **${settled.put_premium_pct.mean() / 100 * snap['ndx'] * 20:,.0f} per NQ contract**. "
      f"Right now (VXN {snap['vxn']:.1f}) the estimate is **{100 * q['atm_put_pct']:.1f}%, about ${q['atm_put_usd_per_NQ']:,.0f} per NQ**, "
      "richer than the long-run average.")
    w(f"2. **Plain strategy** (sell one ATM put per $1 of notional every quarter, hold to expiry): "
      f"**{base.ann_return_pct:+.1f}%/yr** on notional, {base.pct_quarters_up:.0f}% winning quarters. But the losses are big: "
      f"worst quarter {base.worst_quarter_pct:.0f}%, max drawdown **{base.max_dd_pct_capital:.0f}% of notional** (2000-02). "
      f"Sharpe {base.sharpe:.2f}, while simply holding 0.5x NQ futures (the put's average delta) had Sharpe {fut.sharpe:.2f}. "
      "Almost all of the put's profit is Nasdaq beta. The volatility premium in ATM NDX options is thin: "
      f"3-month ATM implied vol was on average only {vrp['mean_gap']:.1f} vol pts (median {vrp['median_gap']:.1f}) above the "
      "realized vol that followed.")
    w(f"3. **Increasing size after an ITM loss to win it back is a martingale, and it is the main risk in the plan.** "
      f"On the Mar/Jun/Sep/Dec calendar it lifted returns to {rec.ann_return_pct:.1f}%/yr. To do that it needed up to "
      f"**{rec.max_mult:.0f}x size** and suffered a {rec.worst_quarter_pct:.0f}% quarter (drawdown {rec.max_dd_pct_capital:.0f}% of capital). "
      "It survived 2000-02 only because the ~11x position sold in March 2001 happened to expire out of the money. "
      f"The *same rule* on the Jan/Apr/Jul/Oct or Feb/May/Aug/Nov calendars **wiped out the account in 2001**. "
      f"By start year it was wiped out in {rec_ruins['naked']}/{n_years} start years (naked) and in "
      f"{rec_ruins['ps10']}/{n_years} and {rec_ruins['ps20']}/{n_years} start years with -10%/-20% put spreads. "
      "For the naked put, every softened version (max 3x, recover once, recover over 4 quarters, 200-day trend filter) "
      "still lost more than 100% of starting capital at its worst point on at least one calendar. The mildest version, "
      "'recover once' on a -10% put spread, stayed below that but deepened drawdowns from 36-53% to 51-85% for little or no "
      "Sharpe gain. **Don't upsize after losses.**")
    w(f"4. **Buying an OTM put (put spread)** is a risk dial, not an edge. With a -10% wing the worst quarter is "
      f"{p10.worst_quarter_pct:.0f}% (vs {base.worst_quarter_pct:.0f}%) and the max drawdown {p10.max_dd_pct_capital:.0f}% "
      f"(vs {base.max_dd_pct_capital:.0f}%), but the return halves to {p10.ann_return_pct:.1f}%/yr; Sharpe {p10.sharpe:.2f} vs {base.sharpe:.2f}. "
      "Put spreads make the martingale *worse*: the net credit is smaller, so 'recovering' needs larger multipliers.")
    w(f"5. **Delta hedging.** A full daily futures hedge strips out the equity premium and leaves only the thin vol premium: "
      f"{dh.ann_return_pct:+.1f}%/yr. That figure is fragile: it ranges from {sens_dh.loc['Implied vol -10%', 'ann_return_pct']:+.1f}% to "
      f"{sens_dh.loc['Implied vol +10%', 'ann_return_pct']:+.1f}%/yr if true implied vol was 10% lower or higher than estimated. "
      f"The one hedge that helped on every calendar is a **delta cap**: short futures only for the delta the put gains *above its entry delta* as NQ falls. "
      f"It returned {cap.ann_return_pct:.1f}%/yr at Sharpe {cap.sharpe:.2f} (vs {base.sharpe:.2f}) with max drawdown {cap.max_dd_pct_capital:.0f}% "
      f"(vs {base.max_dd_pct_capital:.0f}%).")
    lose, winr = pao.loc["after a losing quarter"], pao.loc["after a winning quarter"]
    w(f"6. **How to get your 'recovery' without a martingale.** After a losing quarter implied vol is higher, so the *same size* "
      f"already collects more: on average {lose.avg_premium_pct:.1f}% of notional vs {winr.avg_premium_pct:.1f}% after a win, and the "
      f"next quarter averaged {lose.next_q_naked_pnl_pct:+.1f}% vs {winr.next_q_naked_pnl_pct:+.1f}%. Size for survival instead: "
      f"the naked put lost {base.max_dd_pct_capital:.0f}% of its notional in 2000-02, so naked notional of about 0.3-0.5x equity "
      f"would have cost {0.3 * base.max_dd_pct_capital:.0f}-{0.5 * base.max_dd_pct_capital:.0f}% of the account in that scenario. "
      "Cap the tail with a -15% to -20% wing or a delta cap. "
      "Ladder entries monthly (1/3 of the size per cycle) so results do not hinge on one roll date.")
    if op:
        w(f"7. **Today ({snap['as_of']}).** The 3-month put sold {op['entry']} (strike ~{op['strike']:,.0f}, "
          f"premium ~{op['premium_pts']:,.0f} pts = ${op['premium_usd_per_NQ']:,.0f}/NQ) is **in the money**. NQ is about "
          f"{op['futures_now']:,.0f}, the put is worth ~{op['put_value_now_pts']:,.0f} pts, and the mark-to-market P&L is "
          f"~{op['pnl_to_date_pts']:+,.0f} pts ({_money(op['pnl_to_date_pts'] * 20, True)} per NQ). It has {op['days_left']} days left and delta ~{op['delta_now']:.2f}. "
          "Under your rule, a loss at the 18-Dec expiry would trigger a bigger position. The backtest says roll at normal size, "
          "because today's rich premium already does part of the recovery.\n")

    csm, cfx = camp["summary"], camp["fixed_summary"]
    w(f"8. **From 2008, winning back every loss in one quarter (section 9).** On $100k of base notional, not reinvested: "
      f"a normal quarter that expires OTM pays about {_usd(csm['base_premium_avg'])}; total P&L {_usd(csm['total_pnl'])} "
      f"(fixed size: {_usd(cfx['total_pnl'])}). The worst cumulated loss was {_usd(csm['worst_cum_loss'])} at an expiry and "
      f"{_usd(csm['worst_cum_loss_mtm'])} inside a quarter, holding up to {csm['max_size_x']:.1f}x size "
      f"({_usd(csm['max_notional'])} of notional).\n")
    if "combo" in camp:
        from . import combo as C
        cb = camp["combo"]
        mx = cb["mix"]
        sel = mx[(mx.pyramid == C.PYR_LABEL["pyr7"]) & (mx.puts == C.PUT_LABEL["rec"])].set_index("put_units")
        L[-1] = L[-1].rstrip("\n")
        w(f"9. **Combined with the NQ pyramid strategy in one account (section 10).** Per $100k pyramid unit plus 1-2 "
          f"put units (-5% hedge, recovery rule): Calmar {sel.loc[0].calmar:.2f} alone, {sel.loc[1].calmar:.2f}-"
          f"{sel.loc[2].calmar:.2f} combined, with {_usd(sel.loc[1].profit_per_year)}-{_usd(sel.loc[2].profit_per_year)} "
          f"a year instead of {_usd(sel.loc[0].profit_per_year)}. The pyramid holds little NQ when the market is down, so "
          f"one account needs {100 * sel.loc[1].capital_saved_by_one_account:.0f}-"
          f"{100 * sel.loc[2].capital_saved_by_one_account:.0f}% less capital than two. Profit per dollar of peak "
          f"capital does not improve ({100 * sel.loc[0].return_on_peak_capital:.0f}% alone, "
          f"{100 * sel.loc[1].return_on_peak_capital:.0f}% and {100 * sel.loc[2].return_on_peak_capital:.0f}% combined), "
          "and in choppy corrections (2010, 2015-16, 2025) both lose together. "
          + (lambda u: f"The longest stretch below an old P&L high shrinks from "
             f"{u.loc['pyramid', 'longest_days'] / 365.25:.1f} to {u.loc['1+2', 'longest_days'] / 365.25:.1f} years "
             f"(pyramid + 2 put units).")(cb["underwater"].set_index("key")) + "\n")
    if "catchup" in camp.get("h5", {}):
        L[-1] = L[-1].rstrip("\n")
        w(_catchup_tldr(camp["h5"]["catchup"]) + "\n")
    if "mix" in camp.get("h5", {}):
        L[-1] = L[-1].rstrip("\n")
        w(_mix_tldr(camp["h5"]["mix"]) + "\n")
    if "spx" in camp.get("h5", {}) and "catchup" in camp["h5"]:
        L[-1] = L[-1].rstrip("\n")
        w(_spx_tldr(camp["h5"]["spx"], camp["h5"]["catchup"]) + "\n")
    if "trigger" in camp.get("h5", {}):
        L[-1] = L[-1].rstrip("\n")
        w(_trigger_tldr(camp["h5"]["trigger"]) + "\n")
    w("## 1. What was tested\n")
    w("* **Trade.** At the close of each quarterly NQ expiry (3rd Friday of Mar/Jun/Sep/Dec), sell the put that expires "
      "at the next quarterly expiry (~13 weeks) with the **strike at the futures price (ATM-forward)**. Hold it to expiry. "
      "Settlement uses the NDX close on expiry day. 1 NQ option = $20 x index.")
    w("* **Size.** Base position = $1,000,000 notional (= 1.0x a $1M account; ~1.8 NQ at today's level). Sizes are fractional. "
      "Profits are not reinvested, so every quarter of 40 years counts equally. "
      "Returns, drawdowns and quarters are all in % of the $1M starting capital (= base notional).")
    w("* **Pricing.** Black-76 on the NQ future, with F = NDX x exp((r - q)T), T-bill r and q = 0.7%. Implied vol is estimated as:")
    d = ctx.diag
    w(f"  1. 30-day level = **VXN** (actual since {d['vxn_proxy']['fit_from']}). Before that VXN is reconstructed from VIX "
      f"(or VXO before 1990) and the NDX/SPX realized-vol ratio: regression R² {d['vxn_proxy']['r2']:.2f}.")
    a = d.get("atm_vs_vxn", {})
    w(f"  2. ATM vol = {a.get('a', -2.3):.2f} + {a.get('b', 0.98):.3f} x VXN. VXN is a variance-swap-style index that includes "
      f"skew, so it sits above ATM. This line is calibrated on Nasdaq's **VOLQ** at-the-money NDX vol index "
      f"({a.get('window', '')}, mean ATM/VXN = {a.get('mean_ratio', 0.89):.2f}).")
    w(f"  3. 3-month ATM vol = 30-day ATM vol x **VIX3M/VIX** term-structure ratio (regression proxy before 2006, "
      f"R² {d['term_structure_proxy']['r2']:.2f}).")
    w("  4. Put skew: sigma(K) = sigma_ATM + 0.22/sqrt(T) x ln(F/K). For 3 months that is about +4.6 vol pts at a 10% OTM strike, "
      "and the 25-delta risk reversal is about -4.5 vols, typical for NDX.")
    w("* **Costs.** Options trade 0.5 vol pt worse than model mid (about 2-3% of the ATM premium), plus $2.50 per contract. "
      "Futures hedges cost 1 bp of notional per side. Daily mark-to-market at model mid.")
    w("* **Margin and ruin.** Margin is assumed at 10% of notional for a naked put, or the max loss for a spread. A position "
      "is cut back if equity cannot carry it. 'Wiped out' means account equity reached zero.")
    w("* **Recovery sizing (your rule).** Next size = 1 + (drawdown from equity high) / (premium per $1 of notional). "
      "If the new put expires worthless it repays the whole deficit and still earns the normal premium (the 'earn a bit'). "
      "Variants tested: *recover once* (only one upsized quarter after a base-size loss), *max 3x*, "
      "*recover over 4 quarters*, and *+ 200-day trend filter* (stand aside when NDX < 200-day average).")
    w("* **Hedges.** Full delta hedge daily or weekly, 50% hedge, *delta cap* (short futures only for delta above the entry delta), "
      "and *stop hedge* (fully delta-hedged only while the put is ITM).\n")

    w("## 2. Premium history\n")
    w("![premium history](figures/1_premium_history.png)\n")
    w(_md_table(dec_t, dec_fmt) + "\n")
    w(f"Over all rolls: {100 * settled.expired_itm.mean():.0f}% expired ITM, but only {100 * (~wins).mean():.0f}% lost money, "
      f"because the premium absorbs small dips. Average winning quarter **{avg_win:+.1f}%**, "
      f"average losing quarter **{avg_loss:+.1f}%** of notional. One loss wipes out about {abs(avg_loss) / avg_win:.1f} wins, "
      "which is why the win rate looks great while the equity curve does not.\n")
    worst = settled.nsmallest(8, "naked_pnl_pct_notional")[["entry", "expiry", "atm_iv_3m_pct", "put_premium_pct",
                                                            "ndx_move_pct", "naked_pnl_pct_notional",
                                                            "spread10_pnl_pct_notional", "spread20_pnl_pct_notional"]]
    worst.columns = ["Sold", "Expiry", "IV %", "Premium %", "NDX move %", "Naked P&L %", "Spread -10% P&L %",
                     "Spread -20% P&L %"]
    w("**Worst quarters** (% of notional):\n")
    w(_md_table(worst) + "\n")
    w("Per-year detail (expiry year; premium $ per NQ is at that year's index level): "
      "[`results/premiums_by_year.csv`](../results/premiums_by_year.csv). Every roll: "
      "[`results/premiums_quarterly.csv`](../results/premiums_quarterly.csv).\n")
    yt = by_year.tail(12).reset_index()[["year", "avg_atm_iv_3m_pct", "avg_premium_pct", "avg_premium_usd_per_NQ",
                                         "expired_itm", "naked_pnl_pct", "ndx_move_pct"]]
    yt.insert(1, "rolls", by_year.tail(12)["rolls"].values)
    yt.columns = ["Year", "Rolls", "Avg IV %", "Avg premium %", "Avg premium $/NQ", "Expired ITM", "Naked P&L % (year)",
                  "NDX move %"]
    w(_md_table(yt, {"Avg premium $/NQ": lambda v: f"${v:,.0f}", "Expired ITM": lambda v: f"{int(v)}",
                     "Year": lambda v: f"{int(v)}", "Rolls": lambda v: f"{int(v)}"}) + "\n")

    w("## 3. Results at fixed size\n")
    w("![fixed size](figures/2_fixed_size_structures.png)\n")
    rows = grid[(grid.hedge == nh) & (grid.sizing == fx)].copy()
    w(_metric_table(rows, ["structure"], [c for c in METRIC_COLS if c not in ("max_mult", "ruined")]) + "\n")
    w(f"*Long NQ futures 1x is shown at full notional. At 0.5x (roughly the put's average delta) it returns "
      f"{fut.ann_return_pct / 2:.1f}%/yr at the same Sharpe {fut.sharpe:.2f} with max drawdown {fut.max_dd_pct_capital / 2:.0f}%.*\n")
    g1 = grid01[(grid01.hedge == nh) & (grid01.sizing == fx)].copy()
    w("Since 2001 (actual VXN only):\n")
    w(_metric_table(g1, ["structure"], ["ann_return_pct", "sharpe", "max_dd_pct_capital", "worst_quarter_pct"]) + "\n")

    w("## 4. Recovery sizing: \"next 3 months increase size to cover the loss\"\n")
    w("![recovery](figures/3_recovery_sizing.png)\n")
    t = cal[(cal.hedge == nh) & cal.structure.isin([nq, ps10])].copy()
    t["label"] = t.structure.str.replace("Put spread ATM/", "Spread ") + " · " + t.sizing
    piv = t.pivot_table(index="label", columns="calendar", values="max_dd_pct_capital", sort=False)
    piv_r = t.pivot_table(index="label", columns="calendar", values="ann_return_pct", sort=False)
    ruin = t.assign(r=t.ruined.fillna("")).pivot_table(index="label", columns="calendar", values="r", aggfunc="first",
                                                       sort=False)
    cals = list(A.CALENDARS)
    out = pd.DataFrame(index=piv.index)
    for cname in cals:
        out[cname] = [
            (f"**wiped out {ruin.loc[i, cname][:7]}**" if ruin.loc[i, cname] else
             f"{piv_r.loc[i, cname]:+.1f}%/yr, DD {piv.loc[i, cname]:.0f}%")
            for i in out.index]
    w("Same rule on the three possible 3-month roll calendars (return %/yr and max drawdown as % of starting capital):\n")
    w(_md_table(out.reset_index().rename(columns={"label": "Structure · sizing"})) + "\n")
    w("![start year](figures/4_recovery_by_start_year.png)\n")
    ep = settled.assign(d=pd.to_datetime(settled.entry))
    e1 = ep[(ep.d >= "2000-03-01") & (ep.d < "2002-10-01")]
    w(f"Why it fails: losses cluster. In the 2000-02 bust {int((e1.naked_pnl_pct_notional < 0).sum())} of {len(e1)} "
      "quarterly puts lost money. Each loss raises the next size by (loss / next premium). A -25% quarter followed by a 5% "
      "premium means 6x size, and a second loss at 6x costs 150% of base notional. So two or three losses in a row "
      "compound to 10-30x size, right when volatility and gap risk are highest. Richer premiums after losses do not offset "
      "this. The rule turns a once-a-decade drawdown into an account-ending one, and survival depends on which month "
      "you happen to roll in.\n")

    w("## 5. Buying the OTM put\n")
    rows = grid[(grid.hedge == nh) & grid.sizing.isin([fx, rc, A.SIZINGS[2].name])].copy()
    w(_metric_table(rows, ["structure", "sizing"]) + "\n")
    wq = [wings.loc[A.STRUCTURES[i].name, "worst_quarter_pct"] for i in range(1, 5)]
    wsh = [wings.loc[A.STRUCTURES[i].name, "sharpe"] for i in range(1, 5)]
    w(f"The wing caps the loss. The naked put's worst quarter was {wings.loc[A.NAKED.name, 'worst_quarter_pct']:.0f}%. "
      f"With -5/-10/-15/-20% wings it is {' / '.join(f'{v:.0f}%' for v in wq)}. "
      f"Return falls about in proportion: Sharpe is {' / '.join(f'{v:.2f}' for v in wsh)} vs "
      f"{wings.loc[A.NAKED.name, 'sharpe']:.2f} naked. Skew makes the protective put relatively expensive "
      "(+2 to +10 vol pts over ATM), so the tightest wing (-5%) is the worst deal. "
      "Prefer -15% to -20% wings to remove the catastrophe while keeping most of the income.\n")

    w("## 6. Delta hedging\n")
    w("![hedging](figures/5_delta_hedging.png)\n")
    rows = grid[(grid.structure == nq) & (grid.sizing == fx)].copy()
    w(_metric_table(rows, ["hedge"], [c for c in METRIC_COLS if c not in ("max_mult", "ruined")]) + "\n")
    hc = cal[(cal.structure == nq) & (cal.sizing == fx)].pivot_table(index="hedge", columns="calendar",
                                                                       values="sharpe", sort=False)
    hc = hc.reindex([h.name for h in A.HEDGES])
    w("Sharpe ratio on each roll calendar (robustness):\n")
    w(_md_table(hc.reset_index().rename(columns={"hedge": "Hedge"}),
                {c: (lambda v: f"{v:.2f}") for c in cals}) + "\n")
    bd = vrp["by_decade"]
    w("* **Full delta hedge**: P&L ≈ ½·Γ·S²·(σ_implied² − σ_realized²). For 3-month NDX ATM options the implied-minus-realized "
      f"gap averaged {vrp['mean_gap']:+.1f} vol pts (by decade: "
      + ", ".join(f"{k}s {v:+.1f}" for k, v in bd.items())
      + "), so after costs very little is left. Hedging *put spreads* is negative because you are long the expensive skew.")
    w("* **Delta cap** keeps the original ~0.5 delta exposure (the equity premium is where the money came from) but stops the "
      "short put from getting *longer* as the market falls. That is the convexity that hurts in crashes.")
    w("* **Stop hedge** (hedge only while ITM) cuts drawdowns but whipsaws: it buys high and sells low around the strike.\n")

    w("## 7. Robustness and sensitivity\n")
    sv = sens.pivot_table(index="scenario", columns="strategy", values="ann_return_pct", sort=False)
    sd = sens.pivot_table(index="scenario", columns="strategy", values="sharpe", sort=False)
    combos = list(sv.columns)
    short = {c: c.replace("Naked ATM put", "Naked").replace("Put spread ATM/-10%", "Spread -10%")
             .replace(" | No hedge", "").replace(" | ", ", ").replace("Recover until whole", "recover")
             .replace("Fixed 1x", "fixed").replace("Delta hedge daily", "delta-hedged") for c in combos}
    so = pd.DataFrame(index=sv.index)
    ruined_s = sens.assign(r=sens.ruined.fillna("")).pivot_table(index="scenario", columns="strategy", values="r",
                                                                 aggfunc="first", sort=False)
    for c in combos:
        so[short[c]] = [("wiped out " + str(ruined_s.loc[i, c])[:4]) if ruined_s.loc[i, c] else
                        f"{sv.loc[i, c]:+.1f}% ({sd.loc[i, c]:.2f})" for i in so.index]
    w("Return %/yr (Sharpe) under alternative assumptions:\n")
    w(_md_table(so.reset_index().rename(columns={"scenario": "Scenario"})) + "\n")
    w(f"Laddering (1/3 of the size on each monthly cycle) vs single calendars, fixed size, since 1990:\n")
    lt = lad.copy()
    lt = lt[["structure", "cycle", "ann_return_pct", "ann_vol_pct", "sharpe", "max_dd_pct_capital"]]
    lt.columns = ["Structure", "Calendar", "Return %/yr", "Vol %/yr", "Sharpe", "Max DD % cap."]
    w(_md_table(lt, FMT) + "\n")
    w("Takeaways: the *level* of implied vol is the biggest unknown (±10% IV moves the naked put Sharpe from about 0.3 to 0.5 "
      "and flips the delta-hedged result's sign). The martingale's fate depends on the calendar and on small modelling "
      "choices; the fixed-size results do not.\n")

    w("## 8. Where we are now\n")
    w(f"As of {snap['as_of']}: NDX {snap['ndx']:,.0f}, VXN {snap['vxn']:.1f}, estimated ATM IV 1M {100 * snap['atm_iv_1m']:.1f}% / "
      f"3M {100 * snap['atm_iv_3m']:.1f}%.\n")
    qt = pd.DataFrame(snap["indicative_quotes"])
    qt = qt[["contract", "days", "futures", "atm_iv", "atm_put_pts", "atm_put_pct", "atm_put_usd_per_NQ",
             "otm10_put_pts", "spread10_credit_pts"]]
    qt.columns = ["Contract (indicative, model)", "Days", "NQ fut.", "ATM IV", "ATM put pts", "% of notional",
                  "$ per NQ", "-10% put pts", "Spread -10% credit pts"]
    w(_md_table(qt, {"NQ fut.": lambda v: f"{v:,.0f}", "ATM IV": lambda v: f"{100 * v:.1f}%",
                     "ATM put pts": lambda v: f"{v:,.0f}", "% of notional": lambda v: f"{100 * v:.2f}%",
                     "$ per NQ": lambda v: f"${v:,.0f}", "-10% put pts": lambda v: f"{v:,.0f}",
                     "Spread -10% credit pts": lambda v: f"{v:,.0f}", "Days": lambda v: f"{int(v)}"}) + "\n")
    if op:
        w(f"Open backtest position: sold {op['entry']}, strike {op['strike']:,.0f}, expiry {op['expiry']}. It is ITM by "
          f"{op['intrinsic_pts']:,.0f} pts, with model value {op['put_value_now_pts']:,.0f} pts vs {op['premium_pts']:,.0f} collected.\n")
    w("Check these against live quotes before trading. The model ignores the current skew and term structure of NQ "
      "options specifically.\n")

    L.extend(_campaign_section(camp))
    L.extend(_variant_section(camp["variants"]))
    L.extend(_h5_section(camp["h5"]))
    if "combo" in camp:
        L.extend(_combo_section(camp["combo"], camp["h5"].get("calmar")))
    w("## 11. Limitations\n")
    w("* Premiums are reconstructed from VXN/VIX, not traded quotes. Error is probably ±10% of premium, and larger before 2001 "
      "(VXN proxy) and before 1990 (VXO-based). NQ options did not exist before ~1999-2000; earlier years are a "
      "hypothetical on the index.")
    w("* Settlement uses the expiry-day close. Real quarterly NQ options settle to the Friday-morning SOQ, and early "
      "exercise of American-style quarterlies is ignored.")
    w("* The skew is a fixed parametric shape. In real crashes the skew and the term structure move, which matters for "
      "spread marks and hedge ratios (but not for expiry payoffs).")
    w("* Returns are excess of cash: collateral would also earn T-bill interest (~3% avg). Taxes are ignored.")
    w("* Margin is approximate. SPAN margin can jump in a crash, and that is exactly when the martingale needs more of it.\n")
    w("## 12. Reproduce\n")
    w("```bash\npip install -r requirements.txt\npython run_backtest.py --refresh   # downloads data, ~30 s\n```\n")
    w("Outputs: `results/*.csv` (grid of 200+ strategy variants, premium history, sensitivities), "
      "`reports/figures/*.png`, and this report.\n")
    return "\n".join(L)


# ----------------------------------------------------------------------------- 9.8 S&P 500 and size caps
_SPX_CANDS = ["q_fixed", "q_always", "q_after_up", "q_skip", "q_skip_cap", "m_fixed", "m_after_up", "m_skip"]


def _spx_tldr(sx: dict, cu: dict) -> str:
    n = cu["robust"]["by_start_year"].set_index("id")
    s = sx["robust"]["by_start_year"].set_index("id")
    ss = sx["robust"]["sensitivity"]
    s_lo = ss[ss.scenario == "Implied vol -10%"].set_index("id")
    cp = sx["caps"]
    b = cp[cp.scenario == "Base case"].set_index(["index", "id", "cap"])
    lo = cp[cp.scenario == "Implied vol -10%"].set_index(["index", "id", "cap"])
    inf = float("inf")
    return (f"12. **S&P 500 instead of Nasdaq-100, and a size cap (section 9.8).** At fixed size the SPX put earns about "
            f"the same per $100k from a smaller premium, because the S&P moves less: median Calmar "
            f"{s.loc['q_fixed', 'calmar_median']:.2f} against {n.loc['q_fixed', 'calmar_median']:.2f}. Catching up "
            f"quarterly is riskier on SPX (worst day {_usd(s.loc['q_after_up', 'worst_day'])}, up to "
            f"{s.loc['q_after_up', 'max_size_x']:.0f}x; {_usd(s_lo.loc['q_after_up', 'worst_day'])} with implied vol "
            f"10% lower). The best SPX version is monthly version 1 (median Calmar "
            f"{s.loc['m_after_up', 'calmar_median']:.2f}, worst {s.loc['m_after_up', 'calmar_worst']:.2f}, worst day "
            f"{_usd(s.loc['m_after_up', 'worst_day'])}). A 3x size cap on quarterly version 1 keeps its median Calmar "
            f"on both indexes and cuts the worst day with implied vol 10% lower from "
            f"{_usd(lo.loc[('NDX', 'q_after_up', inf), 'worst_day'])} to {_usd(lo.loc[('NDX', 'q_after_up', 3.0), 'worst_day'])} "
            f"(NDX) and from {_usd(lo.loc[('SPX', 'q_after_up', inf), 'worst_day'])} to "
            f"{_usd(lo.loc[('SPX', 'q_after_up', 3.0), 'worst_day'])} (SPX).")


def _spx_section(sx: dict, cu: dict) -> list[str]:
    """sx from nqput.spx.run; cu = the NDX catch-up results (section 9.6) for the side-by-side tables."""
    L: list[str] = []
    w = L.append
    f2 = lambda v: f"{v:.2f}"
    pc = lambda v, d=1: f"{100 * v:.{d}f}%"
    inf = float("inf")
    w("### 9.8 The same strategy on the S&P 500 (ES options), and a maximum size\n")
    w("Same engine, rules, hedge and $100k base notional; only the inputs change. Underlying = S&P 500 (the ES future "
      "is SPX x exp((r - q) T), q = trailing 12-month dividend yield from the S&P 500 total-return index); implied vol "
      "from VIX (VXO before 1990) instead of VXN, with the same ATM-vs-index fit (ATM about 0.89 x VIX) and skew; "
      "commission $2.50 per ES option, slippage 0.5 vol pt and 1 bp per futures side as for NQ. There is no free SPX "
      "ATM vol index to refit the ATM level on, so read the *implied vol -10%* columns as part of the result.\n")

    p = sx["periods"].set_index(["index", "cadence"])
    cols = [("NDX", "quarterly"), ("SPX", "quarterly"), ("NDX", "monthly"), ("SPX", "monthly")]
    spec = [("Implied vol at entry", "iv_at_entry", pc), ("Premium, % of notional", "premium_pct", lambda v: pc(v, 2)),
            ("P&L per period after hedge and costs", "pnl_per_period_pct", lambda v: pc(v, 2)),
            ("P&L per year per $100k", "pnl_per_year_usd", _usd), ("Ends in the money", "share_itm", lambda v: pc(v, 0)),
            ("-5% hedge switched on", "share_hedged", lambda v: pc(v, 0)),
            ("Worst period", "worst_period_pct", pc), ("Index move per period, std dev", "move_sd_pct", pc),
            ("P&L per unit of index move", "pnl_per_move_sd", f2)]
    rows = [{"Fixed size, ATM put, -5% hedge, from 1990": lab,
             **{f"{i} {c}": fn(p.loc[(i, c), k]) for i, c in cols}} for lab, k, fn in spec]
    w("**One period at fixed size** (average over every roll from 1990):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    n = cu["robust"]["by_start_year"].set_index("id")
    s = sx["robust"]["by_start_year"].set_index("id")
    ns, ss = cu["robust"]["sensitivity"], sx["robust"]["sensitivity"]
    n_lo = ns[ns.scenario == "Implied vol -10%"].set_index("id")
    s_lo = ss[ss.scenario == "Implied vol -10%"].set_index("id")
    rows = []
    for cid in _SPX_CANDS:
        rows.append({"Version (ATM put, -5% hedge unless noted)": n.loc[cid, "label"].replace("ATM ", ""),
                     "Calmar median, NDX / SPX": f"{n.loc[cid, 'calmar_median']:.2f} / {s.loc[cid, 'calmar_median']:.2f}",
                     "Calmar worst, NDX / SPX": f"{n.loc[cid, 'calmar_worst']:.2f} / {s.loc[cid, 'calmar_worst']:.2f}",
                     "Worst day, NDX / SPX": f"{_usd(n.loc[cid, 'worst_day'])} / {_usd(s.loc[cid, 'worst_day'])}",
                     "Max size, NDX / SPX": f"{n.loc[cid, 'max_size_x']:.0f}x / {s.loc[cid, 'max_size_x']:.0f}x",
                     "Implied vol -10%: worst day, NDX / SPX": f"{_usd(n_lo.loc[cid, 'worst_day'])} / "
                     f"{_usd(s_lo.loc[cid, 'worst_day'])}",
                     "... max size": f"{n_lo.loc[cid, 'max_size_x']:.0f}x / {s_lo.loc[cid, 'max_size_x']:.0f}x"})
    w(f"**The versions on both indexes**: {int(n.loc['q_fixed', 'tests'])} quarterly tests (three roll calendars x every "
      f"second start year 1990-2020) and {int(n.loc['m_fixed', 'tests'])} monthly tests; the implied vol -10% columns "
      "use starts 2008 and 1990 on every calendar:\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    ep = sx["episode"]
    big = ep.loc[ep.size_x.idxmax()]
    hl = ep.nsmallest(2, "hedge_pnl_usd").sort_values("entry")
    rec = {y: sx["mix"][y]["recovery"].set_index("id") for y in ("1990", "2008")}
    rows = []
    for sid, r in rec["1990"].iterrows():
        r8 = rec["2008"].loc[sid]
        rows.append({"SPX version (one book, $100k base)": r.label, "Calmar 1990+ / 2008+": f"{r.calmar:.2f} / {r8.calmar:.2f}",
                     "Worst drawdown 1990+ / 2008+": f"{_usd(r.max_drawdown)} / {_usd(r8.max_drawdown)}",
                     "Longest below old high, 1990+": f"{r.longest_years:.1f} yrs ({r.longest_from:%b %Y} to "
                     f"{r.longest_to:%b %Y})" if pd.notna(r.longest_to) else f"{r.longest_years:.1f} yrs (open)",
                     "Longest, 2008+": f"{r8.longest_years:.1f} yrs",
                     "Drawdowns > $10k: median length": f"{r.deep_median_months:.0f} months"})
    w("**Recovery times on SPX** (same books as section 9.7):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    m, m8 = (sx["mix"][y]["mixes"].set_index("id") for y in ("1990", "2008"))
    rows = [{"SPX mix (total base $100k)": r.label, "Calmar 1990+ (best part)": f"{r.calmar:.2f} ({r.best_component_calmar:.2f})",
             "Calmar 2008+ (best part)": f"{m8.loc[mid, 'calmar']:.2f} ({m8.loc[mid, 'best_component_calmar']:.2f})",
             "Worst drawdown vs its parts": f"{100 * r.dd_ratio:.0f}% / {100 * m8.loc[mid, 'dd_ratio']:.0f}%",
             "Longest below old high": f"{r.longest_years:.1f} / {m8.loc[mid, 'longest_years']:.1f} yrs"}
            for mid, r in m.iterrows()]
    w("**Running SPX versions together** (from 1990 / from 2008):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    cr, cr8 = sx["cross"]["1990"], sx["cross"]["2008"]
    x, x8 = cr["mixes"].set_index("id"), cr8["mixes"].set_index("id")
    rows = [{"NDX book + SPX book (1/2 each, total base $100k)": r.label,
             "Monthly P&L correlation of the two halves": f"{r.part_corr:.2f} / {x8.loc[mid, 'part_corr']:.2f}",
             "Calmar 1990+ (NDX half, SPX half)": f"{r.calmar:.2f} ({r.ndx_part_calmar:.2f}, {r.spx_part_calmar:.2f})",
             "Calmar 2008+ (NDX half, SPX half)": f"{x8.loc[mid, 'calmar']:.2f} ({x8.loc[mid, 'ndx_part_calmar']:.2f}, "
             f"{x8.loc[mid, 'spx_part_calmar']:.2f})",
             "Worst drawdown vs its parts": f"{100 * r.dd_ratio:.0f}% / {100 * x8.loc[mid, 'dd_ratio']:.0f}%",
             "Longest below old high": f"{r.longest_years:.1f} / {x8.loc[mid, 'longest_years']:.1f} yrs"}
            for mid, r in x.iterrows()]
    w("**NDX and SPX books side by side** (from 1990 / from 2008):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    cp = sx["caps"]
    b = cp[cp.scenario == "Base case"].set_index(["index", "id", "cap"])
    lo = cp[cp.scenario == "Implied vol -10%"].set_index(["index", "id", "cap"])
    rows = []
    for cid, lab in [("q_after_up", "Version 1, quarterly"), ("m_after_up", "Monthly version 1"),
                     ("m_skip", "Monthly version 2")]:
        for cap in (1.0, 3.0, 5.0, 8.0, inf):
            r = {"Version": lab, "Max size": "none" if cap == inf else ("1x (= fixed size)" if cap == 1 else f"{cap:.0f}x")}
            for ix in ("NDX", "SPX"):
                q, ql = b.loc[(ix, cid, cap)], lo.loc[(ix, cid, cap)]
                r[f"{ix}: Calmar median (worst)"] = f"{q.calmar_median:.2f} ({q.calmar_worst:.2f})"
                r[f"{ix}: worst day"] = _usd(q.worst_day)
                r[f"{ix}: capital needed"] = _usd(q.capital_needed)
                r[f"{ix}: worst day, implied vol -10%"] = _usd(ql.worst_day)
            rows.append(r)
    w("**A maximum size for the catch-up trade** (capital needed = worst cumulated loss + 10% margin on the largest "
      "position; same tests as above):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    nq, sq = p.loc[("NDX", "quarterly")], p.loc[("SPX", "quarterly")]
    nm, sm = p.loc[("NDX", "monthly")], p.loc[("SPX", "monthly")]
    wins = sx["robust"]["wins"]
    w(f"* **Per $100k the SPX put earns about the same as the NDX put, with less risk.** Its premium is smaller "
      f"({pc(sq.premium_pct, 1)} against {pc(nq.premium_pct, 1)} a quarter), but the S&P moves less (std dev of the "
      f"quarterly move {pc(sq.move_sd_pct)} against {pc(nq.move_sd_pct)}) and the -5% hedge switches on in "
      f"{pc(sq.share_hedged, 0)} of quarters against {pc(nq.share_hedged, 0)}: {_usd(sq.pnl_per_year_usd)} a year at fixed "
      f"size against {_usd(nq.pnl_per_year_usd)}, {sq.pnl_per_move_sd / nq.pnl_per_move_sd:.1f}x as much per unit of index "
      f"move. Monthly the gap is larger: {_usd(sm.pnl_per_year_usd)} a year on SPX against {_usd(nm.pnl_per_year_usd)}.")
    w(f"* **Fixed size is better on SPX:** median Calmar {s.loc['q_fixed', 'calmar_median']:.2f} against "
      f"{n.loc['q_fixed', 'calmar_median']:.2f} quarterly, {s.loc['m_fixed', 'calmar_median']:.2f} against "
      f"{n.loc['m_fixed', 'calmar_median']:.2f} monthly.")
    w(f"* **Catching up quarterly is more dangerous on SPX.** The smaller premium needs a larger size to win back the "
      f"same loss. Version 1 has the same median Calmar as fixed size ({s.loc['q_after_up', 'calmar_median']:.2f}; it "
      f"beat fixed size in {wins['q_after_up_vs_fixed']} of {wins['q_tests']} tests), but on Mar/Jun/Sep/Dec from 1990 a "
      f"chain of up quarters followed by new losses in 2000-03 pushed it to {big.size_x:.0f}x in {big.entry:%b %Y}: the "
      f"hedge lost {_usd(-hl.hedge_pnl_usd.iloc[0])} and {_usd(-hl.hedge_pnl_usd.iloc[1])} in the quarters from "
      f"{hl.entry.iloc[0]:%b %Y} and {hl.entry.iloc[1]:%b %Y} when the S&P fell through the trigger and came back, and the "
      f"worst day was {_usd(s.loc['q_after_up', 'worst_day'])} ([`results/spx_v1_2000_03.csv`](../results/spx_v1_2000_03.csv)).")
    w(f"* **The best SPX version is monthly version 1** (sell every month, catch up after an up month): median Calmar "
      f"{s.loc['m_after_up', 'calmar_median']:.2f}, worst {s.loc['m_after_up', 'calmar_worst']:.2f} (the best worst case "
      f"of every version on either index), worst day {_usd(s.loc['m_after_up', 'worst_day'])}, at most "
      f"{s.loc['m_after_up', 'max_size_x']:.0f}x; better than fixed size in {wins['m_after_up_vs_fixed']} of "
      f"{wins['m_tests']} tests; longest stretch below the high {rec['1990'].loc['m1', 'longest_years']:.1f} years. "
      f"Monthly version 2 (sell only after an up month) does badly on SPX (median {s.loc['m_skip', 'calmar_median']:.2f}).")
    w(f"* **Same rule on both indexes diversifies little since 2008**: monthly P&L correlation "
      f"{cr8['corr']['fixed']:.2f} at fixed size, {cr8['corr']['v1']:.2f} for version 1 ({cr['corr']['fixed']:.2f} and "
      f"{cr['corr']['v1']:.2f} from 1990). **Best combination tested:** the NDX best mix from section 9.7 plus SPX monthly "
      f"version 1, half each: Calmar {x.loc['ndx_best+spx_m1', 'calmar']:.2f} from 1990 and "
      f"{x8.loc['ndx_best+spx_m1', 'calmar']:.2f} from 2008, longest stretch below the high "
      f"{x.loc['ndx_best+spx_m1', 'longest_years']:.1f} years.")
    nb, nl = b.loc[("NDX", "q_after_up", 3.0)], lo.loc[("NDX", "q_after_up", 3.0)]
    sb, sl = b.loc[("SPX", "q_after_up", 3.0)], lo.loc[("SPX", "q_after_up", 3.0)]
    nbi, nli = b.loc[("NDX", "q_after_up", inf)], lo.loc[("NDX", "q_after_up", inf)]
    sbi, sli = b.loc[("SPX", "q_after_up", inf)], lo.loc[("SPX", "q_after_up", inf)]
    w(f"* **A 3x cap on quarterly version 1 keeps the median result and removes most of the stress tail.** Median Calmar "
      f"{nb.calmar_median:.2f} (uncapped {nbi.calmar_median:.2f}) on NDX and {sb.calmar_median:.2f} "
      f"({sbi.calmar_median:.2f}) on SPX; worst test {nb.calmar_worst:.2f} ({nbi.calmar_worst:.2f}) on NDX and "
      f"{sb.calmar_worst:.2f} ({sbi.calmar_worst:.2f}) on SPX; capital needed {_usd(nb.capital_needed)} instead of {_usd(nbi.capital_needed)} "
      f"(NDX) and {_usd(sb.capital_needed)} instead of {_usd(sbi.capital_needed)} (SPX); with implied vol 10% lower the "
      f"worst day is {_usd(nl.worst_day)} instead of {_usd(nli.worst_day)} (NDX) and {_usd(sl.worst_day)} instead of "
      f"{_usd(sli.worst_day)} (SPX).")
    mb3, mbi = b.loc[("NDX", "m_after_up", 3.0)], b.loc[("NDX", "m_after_up", inf)]
    sb3, sbi2 = b.loc[("SPX", "m_after_up", 3.0)], b.loc[("SPX", "m_after_up", inf)]
    sl3, sli2 = lo.loc[("SPX", "m_after_up", 3.0)], lo.loc[("SPX", "m_after_up", inf)]
    w(f"* **On the monthly versions a cap is mixed.** A capped catch-up takes several months, so a loss can still be open "
      f"when the next one comes. NDX monthly version 1: median Calmar {mb3.calmar_median:.2f} with a 3x cap against "
      f"{mbi.calmar_median:.2f} uncapped, with no smaller worst day ({_usd(mb3.worst_day)} against {_usd(mbi.worst_day)}). "
      f"SPX monthly version 1: a 3x cap keeps its Calmar ({sb3.calmar_median:.2f} against {sbi2.calmar_median:.2f}) and "
      f"needs {_usd(sb3.capital_needed)} instead of {_usd(sbi2.capital_needed)}, but with implied vol 10% lower its worst "
      f"day is {_usd(sl3.worst_day)} against {_usd(sli2.worst_day)} uncapped (2 tests only).")
    w("* Files: [`results/spx_vs_ndx_periods.csv`](../results/spx_vs_ndx_periods.csv), "
      "[`results/spx_robustness.csv`](../results/spx_robustness.csv), "
      "[`results/spx_start_years.csv`](../results/spx_start_years.csv), "
      "[`results/spx_recovery.csv`](../results/spx_recovery.csv), "
      "[`results/spx_combinations.csv`](../results/spx_combinations.csv), "
      "[`results/spx_correlation.csv`](../results/spx_correlation.csv), "
      "[`results/ndx_spx_together.csv`](../results/ndx_spx_together.csv), "
      "[`results/size_caps.csv`](../results/size_caps.csv), "
      "[`results/size_caps_by_test.csv`](../results/size_caps_by_test.csv).\n")
    return L


# ----------------------------------------------------------------------------- 9.9 hedge trigger
def _trig_label(t: float) -> str:
    return "no hedge" if t < 0 else ("at the strike (0%)" if t == 0 else f"-{100 * t:g}%")


def _trigger_tldr(tr: dict) -> str:
    s = tr["summary"].set_index(["index", "scenario", "id", "trigger"])
    g = lambda i, t, k="calmar_median", sc="Base case", ix="SPX": s.loc[(ix, sc, i, t), k]
    return (f"13. **Hedge trigger on SPX: -2% or -3% instead of -5%? (section 9.9)** Not for the catch-up versions: a "
            f"lower trigger hedges more dips that come back, and every hedge loss raises the next catch-up size "
            f"(version 1 capped at 3x: median Calmar {g('q_after_up_cap3', 0.03):.2f} at -3%, "
            f"{g('q_after_up_cap3', 0.02):.2f} at -2%, {g('q_after_up_cap3', 0.05):.2f} at -5%; monthly version 1 at -3% "
            f"needed up to {g('m_after_up', 0.03, 'max_size_x'):.0f}x). At fixed size -3% is an option: same median "
            f"Calmar ({g('q_fixed', 0.03):.2f} against {g('q_fixed', 0.05):.2f}), worst day "
            f"{_usd(g('q_fixed', 0.03, 'worst_day'))} instead of {_usd(g('q_fixed', 0.05, 'worst_day'))}, about "
            f"{100 * (1 - g('q_fixed', 0.03, 'pnl_per_year_median') / g('q_fixed', 0.05, 'pnl_per_year_median')):.0f}% "
            "less profit.")


def _trigger_section(tr: dict) -> list[str]:
    """tr from nqput.spx.run_triggers."""
    L: list[str] = []
    w = L.append
    pc = lambda v, d=0: f"{100 * v:.{d}f}%"
    s = tr["summary"].set_index(["index", "scenario", "id", "trigger"])
    trig = sorted(tr["summary"].trigger.unique())
    ids = [("q_fixed", "Quarterly, fixed size"), ("q_after_up", "Version 1"), ("q_after_up_cap3", "Version 1 capped at 3x"),
           ("m_fixed", "Monthly, fixed size"), ("m_after_up", "Monthly version 1")]
    w("### 9.9 Hedge trigger: does SPX need -2% or -3% instead of -5%?\n")
    w("The S&P moves about a third less than the Nasdaq-100 (section 9.8), so a 5% fall is a bigger event on SPX. "
      "Tested: the delta hedge switched on when the future closes t% below the strike and kept to expiry, for t = 0% "
      "(as soon as the put is in the money), 2%, 3%, 4%, 5% (the rule so far) and 7%, and no hedge; on both indexes, "
      "same tests as section 9.8.\n")
    p = tr["periods"].assign(trigger=tr["periods"].trigger.fillna(-1.0)).set_index(["index", "cadence", "trigger"])
    rows = []
    for t in trig:
        q, m = p.loc[("SPX", "quarterly", t)], p.loc[("SPX", "monthly", t)]
        rows.append({"Trigger": _trig_label(t), "Quarterly: P&L per year per $100k": _usd(q.pnl_per_year_usd),
                     "... quarters hedged": pc(q.share_hedged), "... hedge P&L per year": _usd(q.hedge_pnl_per_year_usd),
                     "... hedged quarters where the put expired worthless": "" if t < 0 else pc(q.share_hedged_ending_otm / 1),
                     "... worst quarter": pc(q.worst_period_pct, 1), "Monthly: P&L per year": _usd(m.pnl_per_year_usd),
                     "... months hedged": pc(m.share_hedged), "... worst month": pc(m.worst_period_pct, 1)})
    w("**SPX, one period at a time at fixed size, from 1990** (Mar/Jun/Sep/Dec and monthly rolls; hedge P&L includes "
      "its trading cost):\n")
    w(_md_table(pd.DataFrame(rows)) + "\n")

    def grid(ix, sc, fn):
        out = []
        for t in trig:
            r = {"Trigger": _trig_label(t)}
            for i, lab in ids:
                r[lab] = fn(s.loc[(ix, sc, i, t)])
            out.append(r)
        return pd.DataFrame(out)

    cm = lambda r: f"{r.calmar_median:.2f} ({r.calmar_worst:.2f})"
    n_q = int(s.loc[("SPX", "Base case", "q_fixed", 0.05), "tests"])
    n_m = int(s.loc[("SPX", "Base case", "m_fixed", 0.05), "tests"])
    w(f"**SPX: Calmar median (worst test)**, {n_q} quarterly / {n_m} monthly tests:\n")
    w(_md_table(grid("SPX", "Base case", cm)) + "\n")
    w("**SPX: worst day / largest size**:\n")
    w(_md_table(grid("SPX", "Base case", lambda r: f"{_usd(r.worst_day)} / {r.max_size_x:.0f}x")) + "\n")
    w("**SPX with implied vol 10% lower: Calmar median (worst test)**, starts 2008 and 1990:\n")
    w(_md_table(grid("SPX", "Implied vol -10%", cm)) + "\n")
    w(f"**NDX for comparison: Calmar median (worst test)**, {n_q} quarterly / {n_m} monthly tests:\n")
    w(_md_table(grid("NDX", "Base case", cm)) + "\n")

    g = lambda i, t, k="calmar_median", sc="Base case", ix="SPX": s.loc[(ix, sc, i, t), k]
    q3, q5 = p.loc[("SPX", "quarterly", 0.03)], p.loc[("SPX", "quarterly", 0.05)]
    w(f"* **A lower trigger mostly sells dips that come back.** On SPX the -3% hedge switches on in "
      f"{pc(q3.share_hedged)} of quarters (-5%: {pc(q5.share_hedged)}); {pc(q3.share_hedges_that_lost)} of those hedges lost "
      f"money, and in {pc(q3.share_hedged_ending_otm)} of those quarters the put expired worthless anyway. Hedging costs {_usd(-q3.hedge_pnl_per_year_usd)} a year "
      f"per $100k at -3% against {_usd(-q5.hedge_pnl_per_year_usd)} at -5%; it caps the worst quarter at "
      f"{pc(q3.worst_period_pct, 1)} (-5%: {pc(q5.worst_period_pct, 1)}).")
    w(f"* **On SPX, -2% and hedging at the strike are worse in every version.** Fixed size quarterly: median Calmar "
      f"{g('q_fixed', 0.02):.2f} / {g('q_fixed', 0.0):.2f} against {g('q_fixed', 0.05):.2f}; version 1: "
      f"{g('q_after_up', 0.02):.2f} / {g('q_after_up', 0.0):.2f} against {g('q_after_up', 0.05):.2f}.")
    w(f"* **At fixed size, -3% trades profit for a smaller drawdown.** Quarterly: median Calmar {g('q_fixed', 0.03):.2f} "
      f"(-5%: {g('q_fixed', 0.05):.2f}), worst test {g('q_fixed', 0.03, 'calmar_worst'):.2f} "
      f"({g('q_fixed', 0.05, 'calmar_worst'):.2f}), worst day {_usd(g('q_fixed', 0.03, 'worst_day'))} "
      f"({_usd(g('q_fixed', 0.05, 'worst_day'))}), median profit {_usd(g('q_fixed', 0.03, 'pnl_per_year_median'))} a year "
      f"({_usd(g('q_fixed', 0.05, 'pnl_per_year_median'))}). With implied vol 10% lower -3% is worse "
      f"({g('q_fixed', 0.03, sc='Implied vol -10%'):.2f} against {g('q_fixed', 0.05, sc='Implied vol -10%'):.2f}). "
      f"Monthly at fixed size -4% was best: {g('m_fixed', 0.04):.2f} ({g('m_fixed', 0.04, 'calmar_worst'):.2f}) against "
      f"{g('m_fixed', 0.05):.2f} ({g('m_fixed', 0.05, 'calmar_worst'):.2f}) at -5%; the {n_m} monthly tests are start "
      "years on one calendar, so they overlap more than the quarterly ones.")
    w(f"* **The catch-up versions get worse with a lower trigger**, because every hedge loss is added to the loss the "
      f"next trade must win back. Version 1 capped at 3x: {g('q_after_up_cap3', 0.03):.2f} at -3%, "
      f"{g('q_after_up_cap3', 0.04):.2f} at -4%, {g('q_after_up_cap3', 0.05):.2f} at -5%. Monthly version 1 at -3%: "
      f"median {g('m_after_up', 0.03):.2f}, up to {g('m_after_up', 0.03, 'max_size_x'):.0f}x and a worst day of "
      f"{_usd(g('m_after_up', 0.03, 'worst_day'))} (at -5%: {g('m_after_up', 0.05):.2f}, "
      f"{g('m_after_up', 0.05, 'max_size_x'):.0f}x, {_usd(g('m_after_up', 0.05, 'worst_day'))}).")
    w(f"* **If anything, a wider trigger suits capped version 1 on SPX:** at -7% its median Calmar is "
      f"{g('q_after_up_cap3', 0.07):.2f} (-5%: {g('q_after_up_cap3', 0.05):.2f}) but its worst test is "
      f"{g('q_after_up_cap3', 0.07, 'calmar_worst'):.2f} ({g('q_after_up_cap3', 0.05, 'calmar_worst'):.2f}), and with "
      f"implied vol 10% lower its worst day is {_usd(g('q_after_up_cap3', 0.07, 'worst_day', 'Implied vol -10%'))} "
      f"({_usd(g('q_after_up_cap3', 0.05, 'worst_day', 'Implied vol -10%'))}).")
    w(f"* **No hedge at all** earns the most per period but has the deepest losses (worst quarter "
      f"{pc(p.loc[('SPX', 'quarterly', -1.0)].worst_period_pct, 1)}); its median Calmar is "
      f"{g('q_fixed', -1.0):.2f} at fixed size quarterly against {g('q_fixed', 0.05):.2f} with the -5% hedge.")
    w(f"* **NDX:** -5% stays the best or near-best trigger for the quarterly versions (version 1: "
      f"{g('q_after_up', 0.05, ix='NDX'):.2f}; -4%: {g('q_after_up', 0.04, ix='NDX'):.2f}; -3%: "
      f"{g('q_after_up', 0.03, ix='NDX'):.2f}).")
    w(f"* **Monthly catch-up results jump between neighbouring triggers** (NDX monthly version 1: "
      f"{g('m_after_up', 0.02, ix='NDX'):.2f} at -2%, {g('m_after_up', 0.03, ix='NDX'):.2f} at -3%, "
      f"{g('m_after_up', 0.04, ix='NDX'):.2f} at -4%, {g('m_after_up', 0.05, ix='NDX'):.2f} at -5%): the catch-up size "
      "makes the result hang on a few months, so a trigger that wins there is not reliably better. The fixed-size rows "
      "are the steadier guide.")
    w("* Files: [`results/hedge_trigger.csv`](../results/hedge_trigger.csv), "
      "[`results/hedge_trigger_by_test.csv`](../results/hedge_trigger_by_test.csv), "
      "[`results/hedge_trigger_periods.csv`](../results/hedge_trigger_periods.csv).\n")
    return L
