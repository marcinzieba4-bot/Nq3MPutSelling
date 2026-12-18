# Selling 3-month ATM puts on Nasdaq-100 futures (NQ): backtest 1986-2026

*Data through 2026-11-02. 162 settled quarterly rolls, 1986-03-21 to 2026-09-18. All option prices are **model estimates** (free historical NQ option quotes do not exist). See [Method](#1-what-was-tested) and [Limitations](#10-limitations).*

## TL;DR: what to take from this

1. **Premiums.** A 3-month ATM put on NQ paid on average **4.8% of notional** (median 4.2%, range 2.0% in 2017 to 12.4% in 2001). At today's index that is about **$26,915 per NQ contract**. Right now (VXN 30.9) the estimate is **5.6%, about $31,840 per NQ**, richer than the long-run average.
2. **Plain strategy** (sell one ATM put per $1 of notional every quarter, hold to expiry): **+6.1%/yr** on notional, 81% winning quarters. But the losses are big: worst quarter -26%, max drawdown **85% of notional** (2000-02). Sharpe 0.41, while simply holding 0.5x NQ futures (the put's average delta) had Sharpe 0.55. Almost all of the put's profit is Nasdaq beta. The volatility premium in ATM NDX options is thin: 3-month ATM implied vol was on average only 1.1 vol pts (median 2.6) above the realized vol that followed.
3. **Increasing size after an ITM loss to win it back is a martingale, and it is the main risk in the plan.** On the Mar/Jun/Sep/Dec calendar it lifted returns to 13.7%/yr. To do that it needed up to **11x size** and suffered a -95% quarter (drawdown 212% of capital). It survived 2000-02 only because the ~11x position sold in March 2001 happened to expire out of the money. The *same rule* on the Jan/Apr/Jul/Oct or Feb/May/Aug/Nov calendars **wiped out the account in 2001**. By start year it was wiped out in 5/38 start years (naked) and in 13/38 and 14/38 start years with -10%/-20% put spreads. For the naked put, every softened version (max 3x, recover once, recover over 4 quarters, 200-day trend filter) still lost more than 100% of starting capital at its worst point on at least one calendar. The mildest version, 'recover once' on a -10% put spread, stayed below that but deepened drawdowns from 36-53% to 51-85% for little or no Sharpe gain. **Don't upsize after losses.**
4. **Buying an OTM put (put spread)** is a risk dial, not an edge. With a -10% wing the worst quarter is -8% (vs -26%) and the max drawdown 36% (vs 85%), but the return halves to 3.1%/yr; Sharpe 0.42 vs 0.41. Put spreads make the martingale *worse*: the net credit is smaller, so 'recovering' needs larger multipliers.
5. **Delta hedging.** A full daily futures hedge strips out the equity premium and leaves only the thin vol premium: +0.5%/yr. That figure is fragile: it ranges from -1.4% to +2.4%/yr if true implied vol was 10% lower or higher than estimated. The one hedge that helped on every calendar is a **delta cap**: short futures only for the delta the put gains *above its entry delta* as NQ falls. It returned 5.2%/yr at Sharpe 0.50 (vs 0.41) with max drawdown 58% (vs 85%).
6. **How to get your 'recovery' without a martingale.** After a losing quarter implied vol is higher, so the *same size* already collects more: on average 6.2% of notional vs 4.5% after a win, and the next quarter averaged +2.4% vs +1.3%. Size for survival instead: the naked put lost 85% of its notional in 2000-02, so naked notional of about 0.3-0.5x equity would have cost 26-43% of the account in that scenario. Cap the tail with a -15% to -20% wing or a delta cap. Ladder entries monthly (1/3 of the size per cycle) so results do not hinge on one roll date.
7. **Today (2026-11-02).** The 3-month put sold 2026-09-18 (strike ~29,888, premium ~1,206 pts = $24,112/NQ) is **in the money**. NQ is about 28,106, the put is worth ~2,190 pts, and the mark-to-market P&L is ~-1,014 pts (-$20,281 per NQ). It has 46 days left and delta ~0.72. Under your rule, a loss at the 18-Dec expiry would trigger a bigger position. The backtest says roll at normal size, because today's rich premium already does part of the recovery.

8. **From 2008, winning back every loss in one quarter (section 9).** On $100k of base notional, not reinvested: a normal quarter that expires OTM pays about $4,216; total P&L $242,680 (fixed size: $151,765). The worst cumulated loss was -$53,140 at an expiry and -$104,425 inside a quarter, holding up to 7.9x size ($793,846 of notional).
9. **Combined with the NQ pyramid strategy in one account (section 10).** Per $100k pyramid unit plus 1-2 put units (-5% hedge, recovery rule): Calmar 0.43 alone, 0.47-0.50 combined, with $85,366-$95,197 a year instead of $75,535. The pyramid holds little NQ when the market is down, so one account needs 19-24% less capital than two. Profit per dollar of peak capital does not improve (36% alone, 35% and 32% combined), and in choppy corrections (2010, 2015-16, 2025) both lose together. The longest stretch below an old P&L high shrinks from 3.6 to 2.5 years (pyramid + 2 put units).
10. **Time the catch-up trade (section 9.6).** Keep selling every quarter, but make the bigger catch-up trade only after NQ has risen for a quarter. With the -5% hedge, over 48 start-year and calendar tests: median Calmar 0.26 against 0.20 at fixed size and 0.19 catching up at once; worst day -$48,189 instead of -$131,230, at most 11x size. It is still a martingale: with implied vol 10% below the model it needed up to 45x. Selling only after an up quarter (and catching up then) was worse: worst day -$259,738, up to 36x.
11. **Recovery times and mixing versions (section 9.7).** Since 1990 the longest stretch below an old P&L high was 9.6 years at fixed size, 3.4 for version 1 (catch up after an up quarter) and 1.3 for the monthly versions. Two rules on the same puts move together (monthly P&L correlation 0.84); different roll dates diversify (0.36-0.46). Best mix: half version 1 spread over the three quarterly calendars, half monthly version 2: Calmar 0.28 from 1990 and 0.41 from 2008, longest stretch below the high 1.7 years.
12. **S&P 500 instead of Nasdaq-100, and a size cap (section 9.8).** At fixed size the SPX put earns about the same per $100k from a smaller premium, because the S&P moves less: median Calmar 0.28 against 0.20. Catching up quarterly is riskier on SPX (worst day -$211,738, up to 43x; -$640,032 with implied vol 10% lower). The best SPX version is monthly version 1 (median Calmar 0.25, worst 0.21, worst day -$44,547). A 3x size cap on quarterly version 1 keeps its median Calmar on both indexes and cuts the worst day with implied vol 10% lower from -$282,810 to -$106,229 (NDX) and from -$640,032 to -$64,892 (SPX).
13. **Hedge trigger on SPX: -2% or -3% instead of -5%? (section 9.9)** Not for the catch-up versions: a lower trigger hedges more dips that come back, and every hedge loss raises the next catch-up size (version 1 capped at 3x: median Calmar 0.22 at -3%, 0.13 at -2%, 0.29 at -5%; monthly version 1 at -3% needed up to 75x). At fixed size -3% is an option: same median Calmar (0.28 against 0.28), worst day -$16,550 instead of -$27,168, about 17% less profit.

## 1. What was tested

* **Trade.** At the close of each quarterly NQ expiry (3rd Friday of Mar/Jun/Sep/Dec), sell the put that expires at the next quarterly expiry (~13 weeks) with the **strike at the futures price (ATM-forward)**. Hold it to expiry. Settlement uses the NDX close on expiry day. 1 NQ option = $20 x index.
* **Size.** Base position = $1,000,000 notional (= 1.0x a $1M account; ~1.8 NQ at today's level). Sizes are fractional. Profits are not reinvested, so every quarter of 40 years counts equally. Returns, drawdowns and quarters are all in % of the $1M starting capital (= base notional).
* **Pricing.** Black-76 on the NQ future, with F = NDX x exp((r - q)T), T-bill r and q = 0.7%. Implied vol is estimated as:
  1. 30-day level = **VXN** (actual since 2001-01-23). Before that VXN is reconstructed from VIX (or VXO before 1990) and the NDX/SPX realized-vol ratio: regression R² 0.95.
  2. ATM vol = -2.30 + 0.982 x VXN. VXN is a variance-swap-style index that includes skew, so it sits above ATM. This line is calibrated on Nasdaq's **VOLQ** at-the-money NDX vol index (2019-09-30..2023-09-28, mean ATM/VXN = 0.89).
  3. 3-month ATM vol = 30-day ATM vol x **VIX3M/VIX** term-structure ratio (regression proxy before 2006, R² 0.68).
  4. Put skew: sigma(K) = sigma_ATM + 0.22/sqrt(T) x ln(F/K). For 3 months that is about +4.6 vol pts at a 10% OTM strike, and the 25-delta risk reversal is about -4.5 vols, typical for NDX.
* **Costs.** Options trade 0.5 vol pt worse than model mid (about 2-3% of the ATM premium), plus $2.50 per contract. Futures hedges cost 1 bp of notional per side. Daily mark-to-market at model mid.
* **Margin and ruin.** Margin is assumed at 10% of notional for a naked put, or the max loss for a spread. A position is cut back if equity cannot carry it. 'Wiped out' means account equity reached zero.
* **Recovery sizing (your rule).** Next size = 1 + (drawdown from equity high) / (premium per $1 of notional). If the new put expires worthless it repays the whole deficit and still earns the normal premium (the 'earn a bit'). Variants tested: *recover once* (only one upsized quarter after a base-size loss), *max 3x*, *recover over 4 quarters*, and *+ 200-day trend filter* (stand aside when NDX < 200-day average).
* **Hedges.** Full delta hedge daily or weekly, 50% hedge, *delta cap* (short futures only for delta above the entry delta), and *stop hedge* (fully delta-hedged only while the put is ITM).

## 2. Premium history

![premium history](figures/1_premium_history.png)

| Decade | Rolls | Avg 3M ATM IV % | Avg premium % of notional | Avg premium $ per NQ | Share expired ITM | Avg naked P&L % per qtr |
|---|---|---|---|---|---|---|
| 1980s | 16 | 21.0 | 4.12 | $149 | 38% | +0.68 |
| 1990s | 40 | 25.4 | 5.01 | $908 | 20% | +2.88 |
| 2000s | 40 | 30.3 | 5.99 | $2,097 | 45% | -0.64 |
| 2010s | 40 | 17.4 | 3.47 | $2,926 | 25% | +1.79 |
| 2020s | 26 | 26.1 | 5.17 | $16,132 | 31% | +2.96 |

Over all rolls: 31% expired ITM, but only 19% lost money, because the premium absorbs small dips. Average winning quarter **+4.3%**, average losing quarter **-10.2%** of notional. One loss wipes out about 2.4 wins, which is why the win rate looks great while the equity curve does not.

**Worst quarters** (% of notional):

| Sold | Expiry | IV % | Premium % | NDX move % | Naked P&L % | Spread -10% P&L % | Spread -20% P&L % |
|---|---|---|---|---|---|---|---|
| 2000-12-15 | 2001-03-16 | 51.55 | 10.09 | -35.38 | -26.21 | -6.34 | -13.74 |
| 2008-09-19 | 2008-12-19 | 27.45 | 5.45 | -30.25 | -24.95 | -7.06 | -15.64 |
| 2000-09-15 | 2000-12-15 | 40.76 | 7.99 | -30.65 | -23.67 | -6.61 | -14.47 |
| 2001-06-15 | 2001-09-21 | 54.29 | 11.08 | -33.77 | -23.28 | -6.23 | -13.43 |
| 2002-03-15 | 2002-06-21 | 38.75 | 7.96 | -30.75 | -23.11 | -6.61 | -14.47 |
| 1990-06-15 | 1990-09-21 | 18.69 | 3.78 | -23.91 | -21.70 | -7.65 | -16.80 |
| 1987-09-18 | 1987-12-18 | 20.67 | 4.05 | -23.27 | -20.46 | -7.57 | -16.62 |
| 2019-12-20 | 2020-03-20 | 14.56 | 2.89 | -19.41 | -16.79 | -7.89 | -16.95 |

Per-year detail (expiry year; premium $ per NQ is at that year's index level): [`results/premiums_by_year.csv`](../results/premiums_by_year.csv). Every roll: [`results/premiums_quarterly.csv`](../results/premiums_quarterly.csv).

| Year | Rolls | Avg IV % | Avg premium % | Avg premium $/NQ | Expired ITM | Naked P&L % (year) | NDX move % |
|---|---|---|---|---|---|---|---|
| 2015 | 4 | 16.46 | 3.28 | $2,869 | 1 | 8.67 | 5.45 |
| 2016 | 4 | 17.96 | 3.57 | $3,221 | 2 | 10.98 | 8.86 |
| 2017 | 4 | 13.26 | 2.63 | $2,902 | 0 | 10.13 | 31.57 |
| 2018 | 4 | 15.51 | 3.10 | $4,431 | 1 | -7.99 | -6.49 |
| 2019 | 4 | 19.67 | 3.87 | $5,522 | 0 | 15.08 | 43.54 |
| 2020 | 4 | 36.12 | 7.18 | $12,722 | 1 | 8.72 | 46.78 |
| 2021 | 4 | 25.92 | 5.16 | $14,012 | 0 | 20.24 | 24.04 |
| 2022 | 4 | 30.53 | 6.06 | $15,981 | 3 | -12.36 | -28.84 |
| 2023 | 4 | 23.55 | 4.63 | $12,399 | 1 | 17.82 | 47.86 |
| 2024 | 4 | 17.98 | 3.57 | $13,390 | 1 | 13.22 | 28.08 |
| 2025 | 4 | 20.60 | 4.06 | $17,816 | 1 | 7.82 | 19.05 |
| 2026 | 3 | 24.83 | 4.90 | $26,389 | 2 | 4.79 | 16.95 |

## 3. Results at fixed size

![fixed size](figures/2_fixed_size_structures.png)

| Structure | Return %/yr | Vol %/yr | Sharpe | Max DD % cap. | Worst qtr % | Qtrs up % |
|---|---|---|---|---|---|---|
| Naked ATM put | 6.1 | 14.9 | 0.41 | 85 | -26.2 | 81 |
| Put spread ATM/-5% | 1.3 | 4.3 | 0.30 | 22 | -3.7 | 74 |
| Put spread ATM/-10% | 3.1 | 7.3 | 0.42 | 36 | -7.9 | 76 |
| Put spread ATM/-15% | 4.0 | 9.5 | 0.42 | 53 | -12.5 | 78 |
| Put spread ATM/-20% | 4.4 | 11.1 | 0.40 | 65 | -17.0 | 80 |
| Long NQ futures 1x | 14.1 | 25.6 | 0.55 | 146 | -36.2 | 69 |

*Long NQ futures 1x is shown at full notional. At 0.5x (roughly the put's average delta) it returns 7.1%/yr at the same Sharpe 0.55 with max drawdown 73%.*

Since 2001 (actual VXN only):

| Structure | Return %/yr | Sharpe | Max DD % cap. | Worst qtr % |
|---|---|---|---|---|
| Naked ATM put | 7.0 | 0.49 | 49 | -25.0 |
| Put spread ATM/-5% | 1.5 | 0.34 | 12 | -3.7 |
| Put spread ATM/-10% | 3.4 | 0.45 | 24 | -7.9 |
| Put spread ATM/-15% | 4.6 | 0.46 | 33 | -12.5 |
| Put spread ATM/-20% | 5.0 | 0.44 | 39 | -17.0 |
| Long NQ futures 1x | 13.3 | 0.54 | 76 | -34.3 |

## 4. Recovery sizing: "next 3 months increase size to cover the loss"

![recovery](figures/3_recovery_sizing.png)

Same rule on the three possible 3-month roll calendars (return %/yr and max drawdown as % of starting capital):

| Structure · sizing | Mar/Jun/Sep/Dec | Jan/Apr/Jul/Oct | Feb/May/Aug/Nov |
|---|---|---|---|
| Naked ATM put · Fixed 1x | +6.1%/yr, DD 85% | +6.4%/yr, DD 76% | +7.6%/yr, DD 73% |
| Naked ATM put · Recover until whole | +13.7%/yr, DD 212% | **wiped out 2001-09** | **wiped out 2001-09** |
| Naked ATM put · Recover once | +8.0%/yr, DD 143% | +8.7%/yr, DD 83% | +10.3%/yr, DD 121% |
| Naked ATM put · Recover, max 3x | +10.3%/yr, DD 196% | +10.3%/yr, DD 187% | +11.4%/yr, DD 161% |
| Naked ATM put · Recover over 4 quarters | +8.6%/yr, DD 148% | +8.2%/yr, DD 154% | +9.6%/yr, DD 126% |
| Naked ATM put · Fixed + 200d trend filter | +5.2%/yr, DD 37% | +5.4%/yr, DD 33% | +4.8%/yr, DD 55% |
| Naked ATM put · Recover + 200d trend filter | +9.2%/yr, DD 39% | +8.5%/yr, DD 83% | +9.2%/yr, DD 159% |
| Spread -10% · Fixed 1x | +3.1%/yr, DD 36% | +1.6%/yr, DD 53% | +3.2%/yr, DD 49% |
| Spread -10% · Recover until whole | +7.5%/yr, DD 159% | **wiped out 2001-07** | **wiped out 2008-02** |
| Spread -10% · Recover once | +5.0%/yr, DD 51% | +2.1%/yr, DD 78% | +3.8%/yr, DD 85% |
| Spread -10% · Recover, max 3x | +5.2%/yr, DD 95% | +3.8%/yr, DD 129% | +5.3%/yr, DD 118% |
| Spread -10% · Recover over 4 quarters | +4.5%/yr, DD 87% | **wiped out 2006-07** | +4.7%/yr, DD 169% |
| Spread -10% · Fixed + 200d trend filter | +2.3%/yr, DD 16% | +1.6%/yr, DD 33% | +2.5%/yr, DD 20% |
| Spread -10% · Recover + 200d trend filter | +5.3%/yr, DD 24% | **wiped out 1998-10** | +5.5%/yr, DD 76% |

![start year](figures/4_recovery_by_start_year.png)

Why it fails: losses cluster. In the 2000-02 bust 6 of 11 quarterly puts lost money. Each loss raises the next size by (loss / next premium). A -25% quarter followed by a 5% premium means 6x size, and a second loss at 6x costs 150% of base notional. So two or three losses in a row compound to 10-30x size, right when volatility and gap risk are highest. Richer premiums after losses do not offset this. The rule turns a once-a-decade drawdown into an account-ending one, and survival depends on which month you happen to roll in.

## 5. Buying the OTM put

| Structure | Sizing | Return %/yr | Vol %/yr | Sharpe | Max DD % cap. | Worst qtr % | Qtrs up % | Max size x | Wiped out |
|---|---|---|---|---|---|---|---|---|---|
| Naked ATM put | Fixed 1x | 6.1 | 14.9 | 0.41 | 85 | -26.2 | 81 | 1.0 | no |
| Naked ATM put | Recover until whole | 13.7 | 35.1 | 0.39 | 212 | -95.3 | 81 | 10.9 | no |
| Naked ATM put | Recover once | 8.0 | 23.2 | 0.34 | 143 | -88.3 | 81 | 4.3 | no |
| Put spread ATM/-5% | Fixed 1x | 1.3 | 4.3 | 0.30 | 22 | -3.7 | 74 | 1.0 | no |
| Put spread ATM/-5% | Recover until whole | -4.4 | 24.8 | -0.18 | 166 | -82.0 | 70 | 29.9 | 2008-09-19 |
| Put spread ATM/-5% | Recover once | 2.6 | 6.7 | 0.39 | 36 | -10.3 | 74 | 3.8 | no |
| Put spread ATM/-10% | Fixed 1x | 3.1 | 7.3 | 0.42 | 36 | -7.9 | 76 | 1.0 | no |
| Put spread ATM/-10% | Recover until whole | 7.5 | 23.9 | 0.31 | 159 | -63.5 | 76 | 19.5 | no |
| Put spread ATM/-10% | Recover once | 5.0 | 10.7 | 0.47 | 51 | -23.8 | 76 | 4.2 | no |
| Put spread ATM/-15% | Fixed 1x | 4.0 | 9.5 | 0.42 | 53 | -12.5 | 78 | 1.0 | no |
| Put spread ATM/-15% | Recover until whole | -6.2 | 49.1 | -0.13 | 252 | -123.7 | 74 | 13.0 | 2002-06-06 |
| Put spread ATM/-15% | Recover once | 6.6 | 13.7 | 0.48 | 70 | -30.1 | 78 | 4.7 | no |
| Put spread ATM/-20% | Fixed 1x | 4.4 | 11.1 | 0.40 | 65 | -17.0 | 80 | 1.0 | no |
| Put spread ATM/-20% | Recover until whole | -6.2 | 56.9 | -0.11 | 275 | -124.9 | 76 | 13.5 | 2002-09-19 |
| Put spread ATM/-20% | Recover once | 6.4 | 16.9 | 0.38 | 105 | -45.5 | 80 | 5.0 | no |
| Long NQ futures 1x | Fixed 1x | 14.1 | 25.6 | 0.55 | 146 | -36.2 | 69 | 1.0 | no |

The wing caps the loss. The naked put's worst quarter was -26%. With -5/-10/-15/-20% wings it is -4% / -8% / -13% / -17%. Return falls about in proportion: Sharpe is 0.30 / 0.42 / 0.42 / 0.40 vs 0.41 naked. Skew makes the protective put relatively expensive (+2 to +10 vol pts over ATM), so the tightest wing (-5%) is the worst deal. Prefer -15% to -20% wings to remove the catastrophe while keeping most of the income.

## 6. Delta hedging

![hedging](figures/5_delta_hedging.png)

| Hedge | Return %/yr | Vol %/yr | Sharpe | Max DD % cap. | Worst qtr % | Qtrs up % |
|---|---|---|---|---|---|---|
| No hedge | 6.1 | 14.9 | 0.41 | 85 | -26.2 | 81 |
| Delta hedge daily | 0.5 | 2.6 | 0.19 | 17 | -6.7 | 63 |
| Delta hedge weekly | 0.7 | 3.4 | 0.20 | 14 | -9.4 | 63 |
| 50% delta hedge daily | 3.3 | 8.0 | 0.42 | 42 | -14.6 | 81 |
| Delta cap (hedge delta above entry) | 5.2 | 10.5 | 0.50 | 58 | -18.4 | 77 |
| Stop hedge (hedge while ITM) | 2.7 | 5.9 | 0.46 | 31 | -8.7 | 62 |

Sharpe ratio on each roll calendar (robustness):

| Hedge | Mar/Jun/Sep/Dec | Jan/Apr/Jul/Oct | Feb/May/Aug/Nov |
|---|---|---|---|
| No hedge | 0.41 | 0.41 | 0.50 |
| Delta hedge daily | 0.19 | 0.22 | 0.40 |
| Delta hedge weekly | 0.20 | 0.18 | 0.17 |
| 50% delta hedge daily | 0.42 | 0.42 | 0.53 |
| Delta cap (hedge delta above entry) | 0.50 | 0.45 | 0.59 |
| Stop hedge (hedge while ITM) | 0.46 | 0.36 | 0.52 |

* **Full delta hedge**: P&L ≈ ½·Γ·S²·(σ_implied² − σ_realized²). For 3-month NDX ATM options the implied-minus-realized gap averaged +1.1 vol pts (by decade: 1980s +2.5, 1990s +1.8, 2000s -0.7, 2010s +0.0, 2020s +3.8), so after costs very little is left. Hedging *put spreads* is negative because you are long the expensive skew.
* **Delta cap** keeps the original ~0.5 delta exposure (the equity premium is where the money came from) but stops the short put from getting *longer* as the market falls. That is the convexity that hurts in crashes.
* **Stop hedge** (hedge only while ITM) cuts drawdowns but whipsaws: it buys high and sells low around the strike.

## 7. Robustness and sensitivity

Return %/yr (Sharpe) under alternative assumptions:

| Scenario | Naked, fixed | Naked, recover | Spread -10%, fixed | Spread -10%, recover | Naked, delta-hedged, fixed |
|---|---|---|---|---|---|
| Base case | +6.1% (0.41) | +13.7% (0.39) | +3.1% (0.42) | +7.5% (0.31) | +0.5% (0.19) |
| Implied vol -10% | +4.2% (0.28) | +11.6% (0.24) | +2.8% (0.36) | wiped out 2008 | -1.4% (-0.57) |
| Implied vol +10% | +8.1% (0.54) | +15.3% (0.51) | +3.3% (0.47) | +7.7% (0.35) | +2.4% (0.84) |
| Flatter skew (alpha 0.15) | +6.1% (0.41) | +13.7% (0.38) | +3.9% (0.53) | +8.2% (0.39) | +0.6% (0.22) |
| Steeper skew (alpha 0.30) | +6.1% (0.42) | +13.7% (0.40) | +2.1% (0.30) | wiped out 2001 | +0.4% (0.15) |
| Zero trading costs | +6.6% (0.44) | +14.1% (0.41) | +3.9% (0.53) | +8.2% (0.38) | +1.1% (0.41) |
| Double trading costs | +5.7% (0.38) | +13.3% (0.37) | +2.3% (0.31) | wiped out 2002 | -0.1% (-0.03) |
| Cycle Jan/Apr/Jul/Oct | +6.4% (0.41) | wiped out 2001 | +1.6% (0.21) | wiped out 2001 | +0.6% (0.22) |
| Cycle Feb/May/Aug/Nov | +7.6% (0.50) | wiped out 2001 | +3.2% (0.44) | wiped out 2008 | +0.9% (0.40) |
| Only 2001+ (actual VXN) | +7.0% (0.49) | +13.6% (0.46) | +3.4% (0.45) | +7.4% (0.39) | +0.6% (0.26) |
| Only 2009+ (post-GFC) | +9.8% (0.80) | +13.6% (0.89) | +5.2% (0.72) | +8.0% (0.80) | +0.7% (0.33) |

Laddering (1/3 of the size on each monthly cycle) vs single calendars, fixed size, since 1990:

| Structure | Calendar | Return %/yr | Vol %/yr | Sharpe | Max DD % cap. |
|---|---|---|---|---|---|
| Naked ATM put | Mar/Jun/Sep/Dec | 6.5 | 14.9 | 0.44 | 85 |
| Naked ATM put | Jan/Apr/Jul/Oct | 6.8 | 15.6 | 0.43 | 76 |
| Naked ATM put | Feb/May/Aug/Nov | 8.2 | 15.5 | 0.53 | 73 |
| Naked ATM put | Ladder: 1/3 in each cycle | 7.1 | 14.9 | 0.48 | 77 |
| Put spread ATM/-10% | Mar/Jun/Sep/Dec | 3.3 | 7.4 | 0.44 | 36 |
| Put spread ATM/-10% | Jan/Apr/Jul/Oct | 2.0 | 7.7 | 0.26 | 53 |
| Put spread ATM/-10% | Feb/May/Aug/Nov | 3.5 | 7.5 | 0.46 | 49 |
| Put spread ATM/-10% | Ladder: 1/3 in each cycle | 2.9 | 7.0 | 0.41 | 46 |

Takeaways: the *level* of implied vol is the biggest unknown (±10% IV moves the naked put Sharpe from about 0.3 to 0.5 and flips the delta-hedged result's sign). The martingale's fate depends on the calendar and on small modelling choices; the fixed-size results do not.

## 8. Where we are now

As of 2026-11-02: NDX 27,990, VXN 30.9, estimated ATM IV 1M 28.0% / 3M 28.6%.

| Contract (indicative, model) | Days | NQ fut. | ATM IV | ATM put pts | % of notional | $ per NQ | -10% put pts | Spread -10% credit pts |
|---|---|---|---|---|---|---|---|---|
| 3-month (91d) ATM put | 91 | 28,220 | 28.6% | 1,592 | 5.64% | $31,840 | 701 | 891 |
| Dec-2026 quarterly (to 2026-12-18) | 46 | 28,106 | 28.3% | 1,122 | 3.99% | $22,443 | 360 | 762 |
| Mar-2027 quarterly (to 2027-03-19) | 137 | 28,338 | 28.6% | 1,951 | 6.89% | $39,024 | 989 | 962 |

Open backtest position: sold 2026-09-18, strike 29,888, expiry 2026-12-18. It is ITM by 1,782 pts, with model value 2,190 pts vs 1,206 collected.

Check these against live quotes before trading. The model ignores the current skew and term structure of NQ options specifically.

## 9. From 2008: win back every loss in one quarter ($100k base, in dollars)

*Every quarter sells ATM puts on $100,000 of NQ notional, starting with the first 2008 roll (2008-03-20). After a loss the next put is sized so that, if it expires out of the money, its premium repays the whole cumulated loss plus the normal quarter's premium. A campaign starts with a loss and ends when the loss is won back; the next one starts again from $100,000. Profits are not reinvested and nothing limits the size, so the worst cumulated loss is what you must be able to carry.*

* **Normal P&L when the put expires OTM** (premium on $100k): average **$4,216** a quarter, from $1,877 (2017-03-17) to $11,806 (2020-03-20).
* 74 quarters: 53 expired OTM, 10 finished in the money but above breakeven, 11 lost money (-$128,986 in total).
* **Total P&L:** $242,680, about $13,120 a year, not reinvested.
* **Worst cumulated loss:** **-$53,140** at the Dec 2008 expiry. Inside the next quarter (2008-12-19 to 2009-03-20) it reached **-$104,425** marked to market, while the rule held 7.94x size = $793,846 of notional.
* 10 campaigns; every finished one was won back within 4 quarters.
* **Fixed size, no recovery** (same trades at $100k every quarter): $151,765 total, worst cumulated loss -$29,924 (-$40,304 on the worst day).
* **Other roll calendars from 2008:** Jan/Apr/Jul/Oct: worst -$22,869 at expiry, -$67,800 on the worst day, biggest position $335,872; Feb/May/Aug/Nov: worst -$40,370 at expiry, -$49,473 on the worst day, biggest position $624,914.
* **Capital:** holding $793,846 of puts needs margin of roughly $79,385 (10% of notional) on top of the -$104,425 hole: about $183,810 of capital per $100k of base notional.

![campaigns](figures/6_recovery_2008.png)

**Campaigns** (from the first loss until it is won back):

| Campaign started | Quarters | Losing quarters | Worst cumulated loss (expiry) | Worst on any day | Biggest size (x) | Biggest notional | Won back at expiry | P&L of the winning quarter |
|---|---|---|---|---|---|---|---|---|
| 2008-06-20 | 4 | 2 | -$53,140 | -$104,425 | 7.94 | $793,846 | 2009-06-19 | $18,819 |
| 2012-03-16 | 2 | 1 | -$1,300 | -$5,481 | 1.30 | $130,010 | 2012-09-21 | $5,631 |
| 2012-09-21 | 2 | 1 | -$4,014 | -$8,978 | 2.17 | $217,002 | 2013-03-15 | $7,444 |
| 2015-06-19 | 2 | 1 | -$1,406 | -$8,493 | 1.33 | $133,293 | 2015-12-18 | $5,631 |
| 2018-09-21 | 2 | 1 | -$16,587 | -$22,926 | 4.27 | $426,805 | 2019-03-15 | $21,662 |
| 2019-12-20 | 2 | 1 | -$16,790 | -$17,032 | 2.42 | $242,208 | 2020-06-19 | $28,596 |
| 2021-12-17 | 3 | 2 | -$29,033 | -$30,545 | 5.24 | $524,440 | 2022-09-16 | $35,873 |
| 2024-12-20 | 2 | 1 | -$4,071 | -$23,962 | 1.99 | $199,249 | 2025-06-20 | $8,172 |
| 2025-12-19 | 2 | 1 | -$2,646 | -$5,869 | 1.51 | $150,884 | 2026-06-18 | $7,846 |
| 2026-09-18 | 1 | 1 | -$3,393 | -$3,393 | 1.00 | $100,000 | still open |  |

**By year:**

| Year (expiries) | Quarters | OTM quarters | Normal P&L if OTM (avg, $100k) | P&L of OTM quarters | P&L of other quarters | Worst cumulated loss (expiry) | Worst on any day | Biggest notional | Total P&L at year end |
|---|---|---|---|---|---|---|---|---|---|
| 2008 | 3 | 1 | $5,133 | $5,266 | -$53,140 | -$53,140 | -$73,176 | $193,043 | -$47,875 |
| 2009 | 4 | 3 | $6,513 | $28,993 | $42,540 | -$10,600 | -$104,425 | $793,846 | $23,660 |
| 2010 | 4 | 3 | $4,210 | $13,382 | $2,610 | $0 | -$6,492 | $100,000 | $39,651 |
| 2011 | 4 | 2 | $4,464 | $7,731 | $6,238 | $0 | -$7,029 | $100,000 | $53,621 |
| 2012 | 4 | 2 | $3,916 | $10,457 | -$5,314 | -$4,014 | -$8,978 | $130,010 | $58,765 |
| 2013 | 4 | 4 | $2,867 | $15,480 | $0 | $0 | -$6,797 | $217,002 | $74,244 |
| 2014 | 4 | 4 | $2,572 | $10,289 | $0 | $0 | -$6,218 | $100,000 | $84,533 |
| 2015 | 4 | 3 | $3,176 | $11,483 | -$1,406 | -$1,406 | -$8,493 | $133,293 | $94,610 |
| 2016 | 4 | 2 | $3,471 | $6,539 | $4,441 | $0 | -$8,880 | $100,000 | $105,591 |
| 2017 | 4 | 4 | $2,533 | $10,131 | $0 | $0 | -$1,666 | $100,000 | $115,722 |
| 2018 | 4 | 3 | $3,001 | $8,592 | -$16,587 | -$16,587 | -$17,001 | $100,000 | $107,727 |
| 2019 | 4 | 4 | $3,769 | $31,664 | $0 | $0 | -$22,926 | $426,805 | $139,391 |
| 2020 | 4 | 3 | $7,075 | $42,303 | -$16,790 | -$16,790 | -$17,032 | $242,208 | $164,904 |
| 2021 | 4 | 4 | $5,060 | $20,239 | $0 | $0 | -$3,412 | $100,000 | $185,143 |
| 2022 | 4 | 1 | $5,956 | $35,873 | -$28,696 | -$29,033 | -$30,545 | $524,440 | $192,319 |
| 2023 | 4 | 3 | $4,534 | $14,133 | $3,692 | $0 | -$4,582 | $100,000 | $210,144 |
| 2024 | 4 | 3 | $3,470 | $10,745 | $2,471 | $0 | -$7,154 | $100,000 | $223,360 |
| 2025 | 4 | 3 | $3,960 | $15,958 | -$4,071 | -$4,071 | -$23,962 | $199,249 | $235,248 |
| 2026 | 3 | 1 | $4,799 | $7,846 | -$414 | -$2,646 | -$5,869 | $150,884 | $242,680 |

**Every quarter:**

| Sold | Expires | Normal P&L if OTM ($100k) | Size (x) | Notional | Premium | Outcome | P&L | Cumulated loss (expiry) | Worst inside quarter | Total P&L |
|---|---|---|---|---|---|---|---|---|---|---|
| 2008-03-20 | 2008-06-20 | $5,266 | 1.00 | $100,000 | $5,266 | expired OTM | $5,266 | $0 | -$107 | $5,266 |
| 2008-06-20 | 2008-09-19 | $4,789 | 1.00 | $100,000 | $4,789 | ITM, loss | -$4,973 | -$4,973 | -$10,799 | $293 |
| 2008-09-19 | 2008-12-19 | $5,345 | 1.93 | $193,043 | $10,318 | ITM, loss | -$48,167 | -$53,140 | -$73,176 | -$47,875 |
| 2008-12-19 | 2009-03-20 | $7,659 | 7.94 | $793,846 | $60,799 | ITM, still a profit | $42,540 | -$10,600 | -$104,425 | -$5,334 |
| 2009-03-20 | 2009-06-19 | $8,220 | 2.29 | $228,957 | $18,819 | expired OTM | $18,819 | $0 | -$10,851 | $13,485 |
| 2009-06-19 | 2009-09-18 | $5,439 | 1.00 | $100,000 | $5,439 | expired OTM | $5,439 | $0 | -$2,041 | $18,925 |
| 2009-09-18 | 2009-12-18 | $4,735 | 1.00 | $100,000 | $4,735 | expired OTM | $4,735 | $0 | -$1,864 | $23,660 |
| 2009-12-18 | 2010-03-19 | $4,187 | 1.00 | $100,000 | $4,187 | expired OTM | $4,187 | $0 | -$1,189 | $27,847 |
| 2010-03-19 | 2010-06-18 | $3,457 | 1.00 | $100,000 | $3,457 | ITM, still a profit | $2,610 | $0 | -$5,144 | $30,457 |
| 2010-06-18 | 2010-09-17 | $4,863 | 1.00 | $100,000 | $4,863 | expired OTM | $4,863 | $0 | -$6,492 | $35,320 |
| 2010-09-17 | 2010-12-17 | $4,332 | 1.00 | $100,000 | $4,332 | expired OTM | $4,332 | $0 | -$106 | $39,651 |
| 2010-12-17 | 2011-03-18 | $3,573 | 1.00 | $100,000 | $3,573 | expired OTM | $3,573 | $0 | -$105 | $43,224 |
| 2011-03-18 | 2011-06-17 | $4,618 | 1.00 | $100,000 | $4,618 | ITM, still a profit | $3,507 | $0 | -$105 | $46,732 |
| 2011-06-17 | 2011-09-16 | $4,158 | 1.00 | $100,000 | $4,158 | expired OTM | $4,158 | $0 | -$4,242 | $50,890 |
| 2011-09-16 | 2011-12-16 | $5,509 | 1.00 | $100,000 | $5,509 | ITM, still a profit | $2,731 | $0 | -$7,029 | $53,621 |
| 2011-12-16 | 2012-03-16 | $4,826 | 1.00 | $100,000 | $4,826 | expired OTM | $4,826 | $0 | -$449 | $58,447 |
| 2012-03-16 | 2012-06-15 | $3,774 | 1.00 | $100,000 | $3,774 | ITM, loss | -$1,300 | -$1,300 | -$5,481 | $57,147 |
| 2012-06-15 | 2012-09-21 | $4,331 | 1.30 | $130,010 | $5,631 | expired OTM | $5,631 | $0 | -$1,875 | $62,778 |
| 2012-09-21 | 2012-12-21 | $2,732 | 1.00 | $100,000 | $2,732 | ITM, loss | -$4,014 | -$4,014 | -$8,978 | $58,765 |
| 2012-12-21 | 2013-03-15 | $3,431 | 2.17 | $217,002 | $7,444 | expired OTM | $7,444 | $0 | -$6,797 | $66,209 |
| 2013-03-15 | 2013-06-21 | $2,373 | 1.00 | $100,000 | $2,373 | expired OTM | $2,373 | $0 | -$1,324 | $68,582 |
| 2013-06-21 | 2013-09-20 | $3,343 | 1.00 | $100,000 | $3,343 | expired OTM | $3,343 | $0 | -$595 | $71,924 |
| 2013-09-20 | 2013-12-20 | $2,320 | 1.00 | $100,000 | $2,320 | expired OTM | $2,320 | $0 | -$2,256 | $74,244 |
| 2013-12-20 | 2014-03-21 | $2,478 | 1.00 | $100,000 | $2,478 | expired OTM | $2,478 | $0 | -$1,403 | $76,723 |
| 2014-03-21 | 2014-06-20 | $3,060 | 1.00 | $100,000 | $3,060 | expired OTM | $3,060 | $0 | -$3,621 | $79,783 |
| 2014-06-20 | 2014-09-19 | $2,197 | 1.00 | $100,000 | $2,197 | expired OTM | $2,197 | $0 | -$103 | $81,979 |
| 2014-09-19 | 2014-12-19 | $2,554 | 1.00 | $100,000 | $2,554 | expired OTM | $2,554 | $0 | -$6,218 | $84,533 |
| 2014-12-19 | 2015-03-20 | $3,080 | 1.00 | $100,000 | $3,080 | expired OTM | $3,080 | $0 | -$2,683 | $87,614 |
| 2015-03-20 | 2015-06-19 | $2,772 | 1.00 | $100,000 | $2,772 | expired OTM | $2,772 | $0 | -$2,076 | $90,386 |
| 2015-06-19 | 2015-09-18 | $2,629 | 1.00 | $100,000 | $2,629 | ITM, loss | -$1,406 | -$1,406 | -$8,493 | $88,980 |
| 2015-09-18 | 2015-12-18 | $4,224 | 1.33 | $133,293 | $5,631 | expired OTM | $5,631 | $0 | -$6,011 | $94,610 |
| 2015-12-18 | 2016-03-18 | $3,743 | 1.00 | $100,000 | $3,743 | ITM, still a profit | $1,563 | $0 | -$8,880 | $96,173 |
| 2016-03-18 | 2016-06-17 | $3,603 | 1.00 | $100,000 | $3,603 | ITM, still a profit | $2,878 | $0 | -$102 | $99,052 |
| 2016-06-17 | 2016-09-16 | $3,736 | 1.00 | $100,000 | $3,736 | expired OTM | $3,736 | $0 | -$2,345 | $102,788 |
| 2016-09-16 | 2016-12-16 | $2,803 | 1.00 | $100,000 | $2,803 | expired OTM | $2,803 | $0 | -$1,616 | $105,591 |
| 2016-12-16 | 2017-03-17 | $2,607 | 1.00 | $100,000 | $2,607 | expired OTM | $2,607 | $0 | -$872 | $108,198 |
| 2017-03-17 | 2017-06-16 | $1,877 | 1.00 | $100,000 | $1,877 | expired OTM | $1,877 | $0 | -$1,079 | $110,074 |
| 2017-06-16 | 2017-09-15 | $3,226 | 1.00 | $100,000 | $3,226 | expired OTM | $3,226 | $0 | -$845 | $113,301 |
| 2017-09-15 | 2017-12-15 | $2,421 | 1.00 | $100,000 | $2,421 | expired OTM | $2,421 | $0 | -$1,666 | $115,722 |
| 2017-12-15 | 2018-03-16 | $2,278 | 1.00 | $100,000 | $2,278 | expired OTM | $2,278 | $0 | -$2,688 | $118,000 |
| 2018-03-16 | 2018-06-15 | $3,240 | 1.00 | $100,000 | $3,240 | expired OTM | $3,240 | $0 | -$6,786 | $121,240 |
| 2018-06-15 | 2018-09-21 | $3,074 | 1.00 | $100,000 | $3,074 | expired OTM | $3,074 | $0 | -$2,887 | $124,314 |
| 2018-09-21 | 2018-12-21 | $3,413 | 1.00 | $100,000 | $3,413 | ITM, loss | -$16,587 | -$16,587 | -$17,001 | $107,727 |
| 2018-12-21 | 2019-03-15 | $5,075 | 4.27 | $426,805 | $21,662 | expired OTM | $21,662 | $0 | -$22,926 | $129,389 |
| 2019-03-15 | 2019-06-21 | $2,892 | 1.00 | $100,000 | $2,892 | expired OTM | $2,892 | $0 | -$2,205 | $132,281 |
| 2019-06-21 | 2019-09-20 | $3,443 | 1.00 | $100,000 | $3,443 | expired OTM | $3,443 | $0 | -$2,166 | $135,724 |
| 2019-09-20 | 2019-12-20 | $3,667 | 1.00 | $100,000 | $3,667 | expired OTM | $3,667 | $0 | -$2,052 | $139,391 |
| 2019-12-20 | 2020-03-20 | $2,788 | 1.00 | $100,000 | $2,788 | ITM, loss | -$16,790 | -$16,790 | -$17,032 | $122,601 |
| 2020-03-20 | 2020-06-19 | $11,806 | 2.42 | $242,208 | $28,596 | expired OTM | $28,596 | $0 | -$17,032 | $151,197 |
| 2020-06-19 | 2020-09-18 | $6,059 | 1.00 | $100,000 | $6,059 | expired OTM | $6,059 | $0 | -$729 | $157,256 |
| 2020-09-18 | 2020-12-18 | $7,648 | 1.00 | $100,000 | $7,648 | expired OTM | $7,648 | $0 | -$430 | $164,904 |
| 2020-12-18 | 2021-03-19 | $5,495 | 1.00 | $100,000 | $5,495 | expired OTM | $5,495 | $0 | -$132 | $170,399 |
| 2021-03-19 | 2021-06-18 | $6,255 | 1.00 | $100,000 | $6,255 | expired OTM | $6,255 | $0 | -$100 | $176,654 |
| 2021-06-18 | 2021-09-17 | $4,246 | 1.00 | $100,000 | $4,246 | expired OTM | $4,246 | $0 | -$100 | $180,900 |
| 2021-09-17 | 2021-12-17 | $4,243 | 1.00 | $100,000 | $4,243 | expired OTM | $4,243 | $0 | -$3,412 | $185,143 |
| 2021-12-17 | 2022-03-18 | $5,459 | 1.00 | $100,000 | $5,459 | ITM, loss | -$3,135 | -$3,135 | -$11,843 | $182,007 |
| 2022-03-18 | 2022-06-17 | $5,415 | 1.58 | $157,898 | $8,550 | ITM, loss | -$25,897 | -$29,033 | -$30,545 | $156,110 |
| 2022-06-17 | 2022-09-16 | $6,840 | 5.24 | $524,440 | $35,873 | expired OTM | $35,873 | $0 | -$29,557 | $191,983 |
| 2022-09-16 | 2022-12-16 | $6,109 | 1.00 | $100,000 | $6,109 | ITM, still a profit | $336 | $0 | -$5,348 | $192,319 |
| 2022-12-16 | 2023-03-17 | $5,270 | 1.00 | $100,000 | $5,270 | expired OTM | $5,270 | $0 | -$2,491 | $197,589 |
| 2023-03-17 | 2023-06-16 | $5,302 | 1.00 | $100,000 | $5,302 | expired OTM | $5,302 | $0 | -$99 | $202,891 |
| 2023-06-16 | 2023-09-15 | $4,003 | 1.00 | $100,000 | $4,003 | ITM, still a profit | $3,692 | $0 | -$1,205 | $206,583 |
| 2023-09-15 | 2023-12-15 | $3,561 | 1.00 | $100,000 | $3,561 | expired OTM | $3,561 | $0 | -$4,582 | $210,144 |
| 2023-12-15 | 2024-03-15 | $3,017 | 1.00 | $100,000 | $3,017 | expired OTM | $3,017 | $0 | -$1,097 | $213,161 |
| 2024-03-15 | 2024-06-21 | $3,750 | 1.00 | $100,000 | $3,750 | expired OTM | $3,750 | $0 | -$2,259 | $216,911 |
| 2024-06-21 | 2024-09-20 | $3,137 | 1.00 | $100,000 | $3,137 | ITM, still a profit | $2,471 | $0 | -$7,154 | $219,382 |
| 2024-09-20 | 2024-12-20 | $3,978 | 1.00 | $100,000 | $3,978 | expired OTM | $3,978 | $0 | -$99 | $223,360 |
| 2024-12-20 | 2025-03-21 | $3,953 | 1.00 | $100,000 | $3,953 | ITM, loss | -$4,071 | -$4,071 | -$6,453 | $219,290 |
| 2025-03-21 | 2025-06-20 | $4,102 | 1.99 | $199,249 | $8,172 | expired OTM | $8,172 | $0 | -$23,962 | $227,462 |
| 2025-06-20 | 2025-09-19 | $4,093 | 1.00 | $100,000 | $4,093 | expired OTM | $4,093 | $0 | -$99 | $231,555 |
| 2025-09-19 | 2025-12-19 | $3,693 | 1.00 | $100,000 | $3,693 | expired OTM | $3,693 | $0 | -$1,235 | $235,248 |
| 2025-12-19 | 2026-03-20 | $3,732 | 1.00 | $100,000 | $3,732 | ITM, loss | -$2,646 | -$2,646 | -$2,795 | $232,602 |
| 2026-03-20 | 2026-06-18 | $5,200 | 1.51 | $150,884 | $7,846 | expired OTM | $7,846 | $0 | -$5,869 | $240,448 |
| 2026-06-18 | 2026-09-18 | $5,466 | 1.00 | $100,000 | $5,466 | ITM, still a profit | $2,232 | $0 | -$5,824 | $242,680 |
| 2026-09-18 | 2026-12-18 | $3,935 | 1.00 | $100,000 | $3,935 | open (marked to market) | -$3,393 | -$3,393 | -$3,393 | $239,288 |

CSV: [`results/recovery_2008_ledger.csv`](../results/recovery_2008_ledger.csv), [`results/recovery_2008_campaigns.csv`](../results/recovery_2008_campaigns.csv).

### 9.1 Buying the 10% OTM put, and delta hedging after a 2.5% or 5% fall

Same rule, same $100k base and start. Variants: the naked put; the put spread (sell the ATM put, buy the put 10% below it, same expiry); and NQ futures hedges that make the position delta-neutral (rebalanced daily) once NQ is 2.5% or 5% below the strike. *While below* removes the hedge when NQ climbs back above the trigger; *to expiry* keeps it until expiry once triggered. For the spread, the normal P&L is the net credit: the ATM premium minus the cost of the 10% OTM put.

*Premiums are neither fixed nor traded quotes. Each quarter's premium is priced on the sale date with Black-76 from that day's estimated implied volatility (VXN, calibrated to at-the-money levels, plus the VIX3M/VIX term structure), so it moves with the market. The 10% OTM put adds the model's skew (about +4.6 vol points at 3 months). Hedges trade NQ futures at modelled prices from daily Nasdaq-100 closes.*

| Variant (from 2008, Mar/Jun/Sep/Dec) | Normal P&L if OTM | Total P&L | Per year | Worst cumulated loss (expiry) | Worst on any day | Biggest size (x) | Biggest notional | Capital needed | Fixed size: total P&L | Fixed size: worst day |
|---|---|---|---|---|---|---|---|---|---|---|
| Naked ATM put | $4,216 | $242,680 | $13,120 | -$53,140 | -$104,425 | 7.9 | $793,846 | $183,810 | $151,765 | -$40,304 |
| ATM put + long put 10% lower | $2,560 | $143,297 | $7,747 | -$30,756 | -$87,417 | 10.1 | $1,012,083 | $97,836 | $80,925 | -$19,622 |
| Naked + delta hedge below -2.5% | $4,216 | $156,789 | $8,476 | -$26,235 | -$28,573 | 4.2 | $419,174 | $68,612 | $72,721 | -$15,099 |
| Naked + delta hedge below -5% | $4,216 | $196,170 | $10,606 | -$93,927 | -$95,288 | 12.4 | $1,242,711 | $219,560 | $88,257 | -$29,455 |
| Naked + delta hedge from -2.5% to expiry | $4,216 | $121,751 | $6,582 | -$49,858 | -$55,131 | 14.8 | $1,483,758 | $199,751 | $49,224 | -$16,531 |
| Naked + delta hedge from -5% to expiry | $4,216 | $187,442 | $10,134 | -$20,414 | -$22,614 | 6.7 | $666,564 | $87,752 | $96,276 | -$12,934 |
| Spread -10% + delta hedge below -5% | $2,560 | $117,066 | $6,329 | -$41,272 | -$43,925 | 12.9 | $1,294,906 | $126,037 | $57,502 | -$13,967 |

![variants](figures/7_recovery_2008_variants.png)

**Worst cumulated loss on any day, every roll calendar, starting 2008 and 1990** (USD, $100k base):

| Variant | 2008 Mar | 2008 Jan | 2008 Feb | 1990 Mar | 1990 Jan | 1990 Feb | Biggest size, any test |
|---|---|---|---|---|---|---|---|
| Naked ATM put | -$104,425 | -$67,800 | -$49,473 | -$204,772 | -$410,524 | -$543,420 | 23x |
| ATM put + long put 10% lower | -$87,417 | -$74,106 | -$47,184 | -$176,579 | -$585,040 | -$521,238 | 146x |
| Naked + delta hedge below -2.5% | -$28,573 | -$62,275 | -$35,603 | -$133,435 | -$208,775 | -$140,682 | 20x |
| Naked + delta hedge below -5% | -$95,288 | -$86,544 | -$40,602 | -$118,339 | -$365,730 | -$361,274 | 38x |
| Naked + delta hedge from -2.5% to expiry | -$55,131 | -$20,639 | -$41,034 | -$121,355 | -$51,575 | -$57,016 | 33x |
| Naked + delta hedge from -5% to expiry | -$22,614 | -$38,322 | -$39,035 | -$57,608 | -$126,241 | -$130,863 | 18x |
| Spread -10% + delta hedge below -5% | -$43,925 | -$192,257 | -$31,747 | -$50,296 | -$378,515 | -$596,502 | 123x |

* **The 10% OTM put does not make the recovery rule safe.** It lowers the normal P&L from $4,216 to $2,560 a quarter, so winning back a loss needs a bigger multiple: up to 10x from 2008 and 146x in the tests from 1990. Worst day from 2008: -$47,184 to -$87,417 across the three calendars (naked -$49,473 to -$104,425). What it does cap is the margin: about $97,836 of capital per $100k instead of $183,810. At fixed size it is a clean risk cut: worst day -$19,622 vs -$40,304.
* **Hedging after the fall and keeping the hedge to expiry worked best.** From -5%: worst day -$22,614 to -$39,035 from 2008 and -$57,608 to -$130,863 from 1990, for $10,134 a year (naked $13,120). From -2.5%: -$20,639 to -$55,131 from 2008 and -$51,575 to -$121,355 from 1990, but only $6,582 a year, because it hedges far more quarters and every hedge loss raises the next recovery size (up to 33x, vs 18x from -5%).
* **Hedges that switch off when NQ bounces back were unstable:** from 2008 the worst day was -$28,573 to -$62,275 (below -2.5%) and -$40,602 to -$95,288 (below -5%), and from 1990 down to -$365,730. In choppy markets (early 2009) the hedge goes on low and comes off high, and each of those losses raises the next recovery size.
* With unlimited sizing, every variant still has a worst case far above its normal quarterly income. Fixed size keeps all the holes small.

### 9.2 Inside "hedge from -5% until expiry"

**How it works.** Nothing happens until NQ closes 5% below the put's strike. That day the position sells NQ futures equal to the put's delta, which makes it delta-neutral. Every day until expiry the hedge is re-sized to the put's delta: if NQ keeps falling, more futures are sold (up to about one future per put when deep in the money); if NQ rises, futures are bought back. The position is never net short. At expiry the futures and the put settle together.

**Did the rebound effect happen? Yes.** Per $100k of notional at fixed size (no recovery sizing), 28 of 74 quarters since 2008 switched the hedge on:

| What NQ did after the trigger | Quarters | Naked put P&L | With the hedge | Hedge effect | Average effect | Worst effect | Best effect |
|---|---|---|---|---|---|---|---|
| hedge never switched on | 46 | $191,461 | $191,461 | $0 | $0 | $0 | $0 |
| fell through the trigger and stayed down | 11 | -$94,533 | -$43,285 | $51,248 | $4,659 | -$3,220 | $18,344 |
| fell through the trigger, recovered part of the way | 7 | $15,560 | -$19,864 | -$35,424 | -$5,061 | -$6,955 | -$3,374 |
| fell through the trigger, then rebounded above the strike | 10 | $39,275 | -$32,037 | -$71,312 | -$7,131 | -$9,640 | -$5,511 |
| all quarters | 74 | $151,763 | $96,275 | -$55,488 | -$750 | -$9,640 | $18,344 |

* In all 10 quarters where NQ fell through -5% and then finished above the strike, the naked put would have kept its whole premium, but the hedged version lost money: the futures sold on the way down were bought back higher on the way up. Cost -$71,312 in total. The strongest rebound was 2025-03-21 to 2025-06-20: NQ fell 13.6% below the strike, then rose 25.7% from the low; the hedge (up to $87,334 of futures) lost -$9,614.
* The damage stays limited because the hedge shrinks as NQ rises: by the time NQ is back above the strike the put's delta is small and so is the short. The loss is the round trip (sell low, buy back high), not an open short position into a rally.
* When NQ kept falling, the hedge paid: $51,248 over 11 quarters, the best $18,344 in a single quarter.
* Net, the hedge cost -$55,488 per $100k since 2008. That is the price of the protection. Every hedged quarter ended between -$8,208 and -$1,142, so the worst quarter improved from -$24,952 to -$8,208.

**Why it looks so good with the recovery rule.** The hedge turns rare big losses into frequent small ones. Small losses need only a modest size increase to win back, so the recovery rule rarely escalates. The trade-off is that about one quarter in three becomes a small loss.

**Overall profitability** (USD, Mar/Jun/Sep/Dec calendar; premiums are net of option trading costs):

| From 2008, $100k base | Premiums kept | Put payouts | Hedge P&L | Hedge trading costs | Total P&L | Worst day | Biggest size |
|---|---|---|---|---|---|---|---|
| Recovery rule | $487,321 | -$220,656 | -$78,347 | -$872 | $187,441 | -$22,614 | 6.7x |
| Fixed size | $311,992 | -$160,224 | -$54,852 | -$637 | $96,275 | -$12,934 | 1.0x |

By year, recovery rule:

| Year | Premiums kept | Put payouts | Hedge P&L | Hedge costs | P&L | Worst day | Biggest size |
|---|---|---|---|---|---|---|---|
| 2008 | $18,197 | -$55,913 | $30,173 | -$53 | -$7,597 | -$13,330 | 1.5x |
| 2009 | $56,056 | -$6,163 | -$18,558 | -$78 | $31,257 | -$22,319 | 3.1x |
| 2010 | $29,211 | -$847 | -$19,773 | -$74 | $8,519 | -$12,762 | 3.0x |
| 2011 | $21,622 | -$5,786 | -$15,659 | -$104 | $71 | -$11,349 | 1.7x |
| 2012 | $24,803 | -$11,820 | -$861 | -$21 | $12,102 | -$8,110 | 2.5x |
| 2013 | $15,531 | $0 | $0 | $0 | $15,531 | -$6,867 | 2.2x |
| 2014 | $12,740 | $0 | -$11,626 | -$54 | $1,060 | -$4,284 | 2.1x |
| 2015 | $21,158 | -$4,035 | -$16,887 | -$64 | $170 | -$11,607 | 2.2x |
| 2016 | $44,825 | -$12,424 | -$16,496 | -$68 | $15,836 | -$22,614 | 6.7x |
| 2017 | $10,131 | $0 | $0 | $0 | $10,131 | -$1,666 | 1.0x |
| 2018 | $16,589 | -$20,000 | $3,730 | -$54 | $266 | -$11,777 | 2.5x |
| 2019 | $20,164 | $0 | $0 | $0 | $20,164 | -$8,060 | 2.0x |
| 2020 | $36,509 | -$19,577 | $8,595 | -$13 | $25,513 | -$8,378 | 1.7x |
| 2021 | $20,239 | $0 | -$6,649 | -$27 | $13,562 | -$3,419 | 1.0x |
| 2022 | $48,686 | -$65,478 | $23,283 | -$101 | $6,390 | -$16,444 | 3.4x |
| 2023 | $26,657 | -$312 | -$17,108 | -$61 | $9,176 | -$7,130 | 2.1x |
| 2024 | $20,231 | -$666 | -$6,088 | -$31 | $13,446 | -$4,782 | 1.9x |
| 2025 | $26,928 | -$8,024 | -$11,070 | -$48 | $7,786 | -$12,047 | 3.3x |
| 2026 | $17,044 | -$9,611 | -$3,353 | -$21 | $4,058 | -$5,869 | 1.5x |

**Does the recovery rule add anything?** Compare it with simply trading a bigger fixed size that has the same worst day:

| Test | Recovery rule: per year | Worst day | Capital needed | Fixed size with the same worst day | Fixed: per year | Fixed: capital needed |
|---|---|---|---|---|---|---|
| from 2008, Mar/Jun/Sep/Dec | $10,134 | -$22,614 | $87,752 | 1.75x | $9,100 | $40,098 |
| from 1990, Mar/Jun/Sep/Dec | $9,305 | -$57,608 | $98,481 | 2.41x | $9,665 | $81,726 |
| from 2008, Jan/Apr/Jul/Oct | $8,970 | -$38,322 | $90,093 | 1.83x | $7,359 | $56,651 |
| from 1990, Jan/Apr/Jul/Oct | $8,807 | -$126,241 | $278,829 | 4.47x | $14,647 | $170,893 |
| from 2008, Feb/May/Aug/Nov | $9,704 | -$39,035 | $104,241 | 2.78x | $14,275 | $66,796 |
| from 1990, Feb/May/Aug/Nov | $8,907 | -$130,863 | $310,413 | 4.40x | $18,638 | $174,855 |

At the same worst-day loss, the bigger fixed size earned more in 4 of 6 tests and always needed less capital. The value is in the hedge; the recovery sizing mostly adds calendar luck.

**Calmar ratio** = average annual P&L / largest peak-to-trough drawdown of the daily marked P&L. Profits are not reinvested, so both are in dollars and the ratio does not depend on account size:

| Variant | Sizing | 2008 Mar | 2008 Jan | 2008 Feb | 1990 Mar | 1990 Jan | 1990 Feb | Median |
|---|---|---|---|---|---|---|---|---|
| Naked ATM put | Recovery rule | 0.12 | 0.18 | 0.27 | 0.07 | 0.03 | 0.03 | 0.09 |
| Naked ATM put | Fixed size | 0.19 | 0.24 | 0.20 | 0.08 | 0.09 | 0.11 | 0.15 |
| Hedge from -5% to expiry | Recovery rule | 0.42 | 0.22 | 0.25 | 0.16 | 0.07 | 0.06 | 0.19 |
| Hedge from -5% to expiry | Fixed size | 0.40 | 0.19 | 0.37 | 0.16 | 0.11 | 0.12 | 0.17 |

From 2008 on the Mar/Jun/Sep/Dec calendar the hedge scores 0.42 with the recovery rule ($10,134 a year over a -$24,193 drawdown) and 0.40 at fixed size. That is the best of the six tests; including the dot-com bust (from 1990) it drops to 0.06-0.16.

### 9.3 Reinvesting after each successful series

Account of $100k, base trade = puts on 1x the account. With reinvesting, every time a quarter ends at a new account high (a losing series fully won back) the base is reset to 1x the new account value; during a losing series it stays fixed. Calmar here is the standard one: compound annual growth (CAGR) divided by the largest drawdown as a % of the account's peak. (Without reinvesting this differs from the dollar Calmar above, which uses the average yearly profit on the starting account.)

| Sizing | Reinvest | End value of $100k (2008) | CAGR (2008) | Max drawdown (2008) | Calmar (2008) | Calmar, median of 6 tests | Worst drawdown, 6 tests |
|---|---|---|---|---|---|---|---|
| Recovery rule | no | $287,315 | 5.9% | 21.3% | 0.28 | 0.14 | 60.8% |
| Recovery rule | yes | $622,000 | 10.4% | 23.8% | 0.44 | 0.20 | 85.4% |
| Fixed size | no | $196,177 | 3.7% | 12.4% | 0.30 | 0.17 | 21.4% |
| Fixed size | yes | $256,653 | 5.2% | 13.0% | 0.40 | 0.17 | 34.0% |

* From 2008 reinvesting lifts Calmar because CAGR rises while the worst drawdown barely changes: that drawdown came in 2008-09, before there was anything to reinvest.
* From 1990 the dot-com crash arrives after ten years of compounding, so the drawdown grows with the account: with the recovery rule the worst drawdown goes from 28.6%-60.8% to 58.3%-85.4%, while Calmar moves only from 0.07-0.14 to 0.09-0.16.
* At fixed size, reinvesting leaves the median Calmar unchanged; the drawdowns grow in proportion to the growth.
* Full grid (leverage 0.5x-2x, naked put too): [`results/reinvest_study.csv`](../results/reinvest_study.csv).

### 9.4 Can it be improved? Calls, extra puts, switching to stocks

Baseline: the -5% hedge kept to expiry, base = 1x a $100k account, reinvesting after each series is won back. Each idea was run with the recovery rule and at fixed size, on all three roll calendars from 2008 and from 1990 (six tests). Calls are sold at the stated % above the futures price, same expiry, and are not hedged; the switch ideas hold long NQ futures (1x the base, optionally with a put 10% below) instead of selling puts until the drawdown is back within half the trigger.

**Fixed size:**

| Idea | Calmar, 2008 | Calmar, median of 6 | CAGR, median of 6 | Worst drawdown | Tests wiped out |
|---|---|---|---|---|---|
| -5% hedge (baseline) | 0.40 | 0.17 | 4.1% | 34% | 0 of 6 |
| + sell call 5% above | 0.00 | 0.02 | 1.0% | 100% | 1 of 6 |
| + sell call 10% above | 0.08 | 0.08 | 3.2% | 100% | 1 of 6 |
| + buy put 15% below | 0.39 | 0.15 | 2.8% | 25% | 0 of 6 |
| + buy put 20% below | 0.39 | 0.19 | 3.4% | 28% | 0 of 6 |
| + sell call 10% above, buy put 20% below | 0.04 | 0.06 | 2.1% | 100% | 1 of 6 |
| after a 40% drawdown: long NQ + put 10% below | 0.40 | 0.17 | 4.1% | 34% | 0 of 6 |
| after a 40% drawdown: long NQ, no put | 0.40 | 0.17 | 4.1% | 34% | 0 of 6 |
| after a 25% drawdown: long NQ + put 10% below | 0.40 | 0.17 | 4.0% | 98% | 0 of 6 |
| NQ 40% below its 52-week high: long NQ + put 10% below | 0.27 | 0.09 | 4.0% | 100% | 2 of 6 |
| NQ 40% below its 52-week high: long NQ, no put | 0.28 | 0.10 | 4.3% | 100% | 2 of 6 |
| NQ 30% below its 52-week high: long NQ + put 10% below | 0.24 | 0.09 | 4.3% | 100% | 2 of 6 |

**Recovery rule:**

| Idea | Calmar, 2008 | Calmar, median of 6 | CAGR, median of 6 | Worst drawdown | Tests wiped out |
|---|---|---|---|---|---|
| -5% hedge (baseline) | 0.44 | 0.20 | 9.3% | 85% | 0 of 6 |
| + sell call 5% above | 0.07 | -0.45 | -47.6% | 100% | 3 of 6 |
| + sell call 10% above | 0.12 | 0.09 | 7.0% | 100% | 2 of 6 |
| + buy put 15% below | 0.36 | 0.15 | 6.8% | 94% | 0 of 6 |
| + buy put 20% below | 0.39 | 0.17 | 7.6% | 95% | 0 of 6 |
| + sell call 10% above, buy put 20% below | 0.08 | 0.08 | 5.9% | 100% | 1 of 6 |
| after a 40% drawdown: long NQ + put 10% below | 0.44 | 0.20 | 9.3% | 100% | 2 of 6 |
| after a 40% drawdown: long NQ, no put | 0.44 | 0.20 | 9.3% | 100% | 2 of 6 |
| after a 25% drawdown: long NQ + put 10% below | 0.44 | 0.16 | 7.8% | 100% | 2 of 6 |
| NQ 40% below its 52-week high: long NQ + put 10% below | 0.40 | 0.16 | 8.7% | 100% | 2 of 6 |
| NQ 40% below its 52-week high: long NQ, no put | 0.41 | -0.36 | -45.3% | 100% | 3 of 6 |
| NQ 30% below its 52-week high: long NQ + put 10% below | 0.34 | 0.15 | 8.4% | 100% | 2 of 6 |

* **Selling calls makes it worse.** The Nasdaq-100 rises too often and too far: in rallies such as 1999 and 2020 the short calls lose, and the recovery rule then upsizes. Median Calmar falls from 0.17 to 0.08 (10% calls, fixed size), and some tests are wiped out.
* **A put 20% below is the only small gain, and only at fixed size:** worst drawdown 34% to 28%, median Calmar 0.17 to 0.19, for less growth (median CAGR 4.1% to 3.4%). With the recovery rule it lowers the premium, so sizes grow and the worst drawdown gets deeper.
* **Switching to stocks after a 40% account drawdown never fires at fixed size** (its worst drawdown is 34%). With the recovery rule it fires only in the 1990 tests, in the middle of the dot-com crash, and the long position wiped out the account in 2001-02.
* **Switching to stocks after the market falls 40% (from its 52-week high)** buys too early in a long bear market: it helped a little after 2008-09 but wiped out two of the three 1990 tests in 2001-02, protective put or not. The -5% hedge is already delta-neutral in a crash; going long re-adds the risk it removed.
* Full results: [`results/improvement_study.csv`](../results/improvement_study.csv).

### 9.5 Only after an up quarter, monthly puts, OTM puts (all with the -5% hedge)

Every variant keeps the delta hedge from 5% below the strike until expiry, on $100k of notional at a time, not reinvested (dollar Calmar = profit per year / worst drawdown). *Only if NQ rose*: sell only when the Nasdaq-100 closed higher at the roll than at the previous roll; otherwise stay flat until the next roll. *Monthly*: a 1-month put sold at each monthly expiry (3rd Friday), so there is one test per start year instead of three roll calendars. *OTM*: the strike is that % below the futures price; the hedge still starts 5% below the strike, except in the 'hedge from 5% below entry' row, where it starts at the same NQ level as for the ATM put. 'Median of calendars' is over the three quarterly calendars (one value for monthly). The first row of each table is the baseline of section 9.2; win rates are since 1990, on Mar/Jun/Sep/Dec or monthly.

**Fixed size:**

| Variant | Win rate | Profit / yr from 2008 | Calmar from 2008 (median of calendars) | Calmar from 1990 (median of calendars) | Worst day, any test |
|---|---|---|---|---|---|
| ATM, quarterly (baseline) | 55% | $5,204 | 0.35 | 0.11 | -$29,770 |
| ATM, quarterly, only if NQ rose last quarter | 58% | $3,440 | 0.26 | 0.17 | -$31,883 |
| 2.5% OTM, quarterly | 68% | $3,760 | 0.21 | 0.14 | -$33,684 |
| 5% OTM, quarterly | 77% | $3,599 | 0.29 | 0.11 | -$34,711 |
| 10% OTM, quarterly | 88% | $3,527 | 0.20 | 0.11 | -$41,467 |
| 5% OTM, quarterly, hedge from 5% below entry | 60% | $2,938 | 0.24 | 0.10 | -$24,084 |
| 5% OTM, quarterly, only if NQ rose last quarter | 79% | $2,085 | 0.23 | 0.19 | -$21,714 |
| ATM, monthly | 64% | $5,020 | 0.18 | 0.04 | -$64,508 |
| ATM, monthly, only if NQ rose last month | 68% | $4,075 | 0.26 | 0.11 | -$25,840 |
| 2.5% OTM, monthly | 77% | $3,830 | 0.18 | 0.05 | -$63,507 |
| 5% OTM, monthly | 86% | $3,796 | 0.21 | 0.07 | -$52,795 |

**Recovery rule:**

| Variant | Win rate | Profit / yr from 2008 | Calmar from 2008 (median of calendars) | Calmar from 1990 (median of calendars) | Worst day, any test | Biggest size | Reinvested account wiped out |
|---|---|---|---|---|---|---|---|
| ATM, quarterly (baseline) | 55% | $10,133 | 0.24 | 0.07 | -$131,230 | 18x | no |
| ATM, quarterly, only if NQ rose last quarter | 58% | $6,785 | 0.24 | 0.22 | -$259,738 | 36x | 2 test(s) |
| 2.5% OTM, quarterly | 68% | $8,923 | 0.27 | 0.11 | -$169,241 | 16x | 1 test(s) |
| 5% OTM, quarterly | 77% | $7,691 | 0.26 | 0.04 | -$225,771 | 28x | no |
| 10% OTM, quarterly | 88% | $5,533 | 0.21 | 0.11 | -$163,651 | 23x | 1 test(s) |
| 5% OTM, quarterly, hedge from 5% below entry | 60% | $6,347 | 0.30 | 0.07 | -$86,583 | 9x | no |
| 5% OTM, quarterly, only if NQ rose last quarter | 79% | $4,796 | 0.28 | 0.17 | -$80,104 | 15x | no |
| ATM, monthly | 64% | $17,005 | 0.13 | 0.01 | -$1,451,354 | 220x | no |
| ATM, monthly, only if NQ rose last month | 68% | $11,218 | 0.28 | 0.18 | -$56,906 | 23x | no |
| 2.5% OTM, monthly | 77% | $12,293 | 0.12 | 0.00 | -$5,357,489 | 996x | 1 test(s) |
| 5% OTM, monthly | 86% | $8,679 | 0.08 | 0.00 | -$5,494,101 | 665x | 1 test(s) |

* **Only after an up quarter: not worth it.** On average the quarters it skips were the better ones. Since 1990, hedged ATM quarters sold after a down quarter made $1,073 on average per $100k (premium $5,866), against $902 after an up quarter (premium $4,285): implied vol is higher after a fall. At fixed size profit fell by about a third. Calmar was lower on 3 of 3 calendars from 2008; from 1990 it was higher on 2 of 3, because the filter sat out part of the 2000-02 crash, and lower on the other. With the recovery rule it is dangerous: skipped quarters leave the loss open, so it was won back later at bigger sizes; in a $100k account margin capped those sizes, the loss was still open in January 2020, and the put sold then at 6.8x the account wiped it out in the March 2020 crash (2020-03-16, Jan/Apr/Jul/Oct calendar).
* **Monthly puts: no.** From 2008 they collected more premium ($26,737 a year per $100k against $16,866 for the quarterly put) but made about the same profit ($5,020 against $5,204): the extra premium went out again in put payouts, because a 1-month put is hit by every sharp monthly drop. The worst day from 1990 was -$64,508 against -$29,770 at worst for the quarterly put, and with the recovery rule the size reached 220x.
* **Monthly with 'only if NQ rose last month' is the one place the filter works:** months sold after a down month made -$19 on average, against $371 after an up month. It lifts monthly puts to a Calmar of 0.26 from 2008 at fixed size, within the quarterly put's range (0.19-0.40 across calendars) but below its median of 0.35; from 1990 it ties the quarterly median (0.11). With the recovery rule it needs up to 23x size.
* **OTM puts: no.** They win more often (55% ATM, 77% at 5% OTM, 88% at 10% OTM, since 1990) but earn less, and Calmar from 2008 fell from 0.35 to 0.20-0.29 at fixed size; from 1990 it is about the same. With the recovery rule the smaller premium needs bigger multiples (up to 28x). Starting the hedge at the ATM level (5% OTM, hedge from 5% below entry) shrinks the recovery rule's worst day from -$131,230 to -$86,583, but profit from 2008 falls from $10,133 to $6,347 a year.
* **Nothing here beats the baseline** (ATM, quarterly, -5% hedge to expiry) at fixed size from 2008; from 1990 the filtered variants score higher on some calendars and lower on others.
* Full results: [`results/ideas_study.csv`](../results/ideas_study.csv), [`results/ideas_summary.csv`](../results/ideas_summary.csv), [`results/ideas_after_up_down.csv`](../results/ideas_after_up_down.csv).

### 9.6 When to make the catch-up trade: at once, after an up quarter, or after a win

A put is sold every period. After a loss the recovery rule sizes one trade so that, if it expires out of the money, it repays the whole cumulated loss plus the normal premium. Three timings for that catch-up trade: *at the next trade* (the rule used so far); *after an up period*: only when NQ closed higher at this roll than at the previous roll, otherwise the put is still sold, at base size, and the catch-up waits; *after a win*: only when the previous trade made money; *sell only after an up period*: after a down period nothing is sold, and the next sale (after an up period) is sized to win back the whole loss: put payouts minus premiums, net of the hedge's P&L and all trading costs. $100k of notional at a time, not reinvested; quarterly puts on three roll calendars and monthly puts, from 2008 and from 1990 (6 quarterly tests, 2 monthly). The reinvested columns trade 1x a $100k account and reset the base after each new high, with margin (10% of notional) capping the size.

**ATM quarterly put, -5% hedge to expiry:**

| Sizing | Profit / yr from 2008 | Calmar, median | Calmar, worst test | Worst day | Biggest size | Capital needed | Reinvested: worst drawdown | Reinvested: wiped out |
|---|---|---|---|---|---|---|---|---|
| Fixed size | $5,204 | 0.17 | 0.11 | -$29,770 | 1.0x | $39,770 | 34% | no |
| Catch up at the next trade | $10,133 | 0.19 | 0.06 | -$131,230 | 18.0x | $311,270 | 85% | no |
| Catch up after an up period | $7,575 | 0.23 | 0.12 | -$48,189 | 10.8x | $142,997 | 66% | no |
| Catch up after a winning trade | $6,271 | 0.08 | 0.04 | -$107,915 | 26.5x | $373,198 | 88% | no |
| Sell only after an up period, catch up then | $6,785 | 0.23 | 0.02 | -$259,738 | 35.7x | $604,750 | 100% | 2 test(s) |
| Sell only after an up period, fixed size | $3,440 | 0.20 | 0.04 | -$31,883 | 1.0x | $41,883 | 33% | no |

**ATM monthly put, -5% hedge to expiry:**

| Sizing | Profit / yr from 2008 | Calmar, median | Calmar, worst test | Worst day | Biggest size | Capital needed | Reinvested: worst drawdown | Reinvested: wiped out |
|---|---|---|---|---|---|---|---|---|
| Fixed size | $5,020 | 0.11 | 0.04 | -$64,508 | 1.0x | $74,508 | 65% | no |
| Catch up at the next trade | $17,005 | 0.07 | 0.01 | -$1,451,354 | 219.7x | $3,647,930 | 100% | no |
| Catch up after an up period | $11,387 | 0.28 | 0.14 | -$80,169 | 16.3x | $195,794 | 68% | no |
| Catch up after a winning trade | $10,770 | 0.22 | 0.11 | -$94,744 | 16.3x | $233,802 | 72% | no |
| Sell only after an up period, catch up then | $11,218 | 0.23 | 0.18 | -$56,906 | 23.1x | $265,386 | 82% | no |
| Sell only after an up period, fixed size | $4,075 | 0.18 | 0.11 | -$25,840 | 1.0x | $35,840 | 27% | no |

**Catch up after an up period (sell every period), every strike and hedge:**

| Strike | Hedge | Quarterly: Calmar median | Quarterly: worst test | Quarterly: worst day | Quarterly: biggest size | Monthly: Calmar median | Monthly: worst test | Monthly: worst day | Monthly: biggest size | Wiped out (reinvested) |
|---|---|---|---|---|---|---|---|---|---|---|
| ATM | no hedge | 0.15 | 0.04 | -$248,039 | 17x | 0.13 | 0.10 | -$135,605 | 12x | 1 test(s) |
| ATM | -5% hedge to expiry | 0.23 | 0.12 | -$48,189 | 11x | 0.28 | 0.14 | -$80,169 | 16x | no |
| ATM | delta cap | 0.18 | 0.08 | -$96,982 | 10x | 0.14 | 0.06 | -$163,421 | 15x | 1 test(s) |
| 2.5% OTM | no hedge | 0.14 | 0.04 | -$218,664 | 18x | 0.10 | 0.09 | -$113,748 | 12x | 1 test(s) |
| 2.5% OTM | -5% hedge to expiry | 0.29 | 0.09 | -$69,692 | 12x | 0.09 | 0.07 | -$138,681 | 35x | no |
| 2.5% OTM | -5% hedge, from the entry price | 0.21 | 0.12 | -$39,827 | 14x | 0.19 | 0.12 | -$64,360 | 36x | 2 test(s) |
| 2.5% OTM | delta cap | 0.16 | 0.08 | -$80,492 | 10x | 0.11 | 0.05 | -$136,278 | 15x | 1 test(s) |
| 5% OTM | no hedge | 0.14 | 0.04 | -$186,825 | 19x | 0.14 | 0.09 | -$92,974 | 16x | 1 test(s) |
| 5% OTM | -5% hedge to expiry | 0.28 | 0.08 | -$76,509 | 10x | 0.12 | 0.05 | -$150,210 | 19x | no |
| 5% OTM | -5% hedge, from the entry price | 0.20 | 0.12 | -$32,216 | 11x | 0.19 | 0.12 | -$50,611 | 51x | no |
| 5% OTM | delta cap | 0.15 | 0.08 | -$64,479 | 9x | 0.14 | 0.05 | -$109,104 | 16x | no |
| 10% OTM | no hedge | 0.12 | 0.04 | -$132,628 | 22x | 0.13 | 0.12 | -$40,646 | 23x | 1 test(s) |
| 10% OTM | -5% hedge to expiry | 0.17 | 0.10 | -$44,918 | 10x | 0.13 | 0.02 | -$206,741 | 37x | no |
| 10% OTM | -5% hedge, from the entry price | 0.19 | 0.10 | -$26,322 | 8x | 0.16 | 0.05 | -$52,208 | 65x | no |
| 10% OTM | delta cap | 0.13 | 0.07 | -$47,978 | 9x | 0.10 | 0.03 | -$102,498 | 35x | no |

**Sell only after an up period, catch up then, every strike and hedge:**

| Strike | Hedge | Quarterly: Calmar median | Quarterly: worst test | Quarterly: worst day | Quarterly: biggest size | Monthly: Calmar median | Monthly: worst test | Monthly: worst day | Monthly: biggest size | Wiped out (reinvested) |
|---|---|---|---|---|---|---|---|---|---|---|
| ATM | no hedge | 0.20 | 0.09 | -$93,410 | 7x | 0.09 | 0.09 | -$135,339 | 14x | no |
| ATM | -5% hedge to expiry | 0.23 | 0.02 | -$259,738 | 36x | 0.23 | 0.18 | -$56,906 | 23x | 2 test(s) |
| ATM | delta cap | 0.19 | 0.13 | -$49,735 | 6x | 0.10 | 0.09 | -$88,276 | 18x | no |
| 2.5% OTM | no hedge | 0.20 | 0.09 | -$79,929 | 9x | 0.06 | 0.06 | -$129,627 | 17x | no |
| 2.5% OTM | -5% hedge to expiry | 0.20 | 0.07 | -$81,774 | 21x | 0.06 | 0.06 | -$119,045 | 49x | no |
| 2.5% OTM | -5% hedge, from the entry price | 0.25 | 0.02 | -$205,532 | 33x | 0.19 | 0.19 | -$36,018 | 46x | 2 test(s) |
| 2.5% OTM | delta cap | 0.18 | 0.12 | -$42,519 | 6x | 0.12 | 0.12 | -$45,523 | 17x | no |
| 5% OTM | no hedge | 0.18 | 0.09 | -$64,616 | 11x | 0.07 | 0.07 | -$79,667 | 19x | no |
| 5% OTM | -5% hedge to expiry | 0.19 | 0.06 | -$80,104 | 15x | 0.07 | 0.07 | -$75,887 | 13x | no |
| 5% OTM | -5% hedge, from the entry price | 0.24 | 0.02 | -$163,074 | 31x | 0.18 | 0.18 | -$25,943 | 65x | 2 test(s) |
| 5% OTM | delta cap | 0.17 | 0.11 | -$35,695 | 7x | 0.12 | 0.11 | -$32,766 | 25x | no |
| 10% OTM | no hedge | 0.16 | 0.11 | -$33,896 | 16x | 0.08 | 0.07 | -$32,333 | 26x | no |
| 10% OTM | -5% hedge to expiry | 0.14 | 0.09 | -$38,200 | 11x | 0.13 | 0.11 | -$19,745 | 26x | no |
| 10% OTM | -5% hedge, from the entry price | 0.18 | 0.02 | -$85,715 | 18x | 0.13 | 0.12 | -$15,280 | 87x | no |
| 10% OTM | delta cap | 0.17 | 0.08 | -$33,168 | 9x | 0.10 | 0.08 | -$19,500 | 48x | no |

**Robustness.** Every second start year from 1990 to 2020 on every calendar (48 quarterly tests, 16 monthly); then implied vol 10% lower or higher than the model, and double trading costs (from 2008 and 1990):

| Variant (-5% hedge) | Tests | Calmar, median | Calmar, worst | Worst day | Biggest size | IV -10%: Calmar worst | IV -10%: worst day | IV -10%: biggest size | IV +10%: Calmar worst | Double costs: Calmar worst |
|---|---|---|---|---|---|---|---|---|---|---|
| ATM quarterly, fixed size | 48 | 0.20 | 0.09 | -$29,770 | 1x | 0.03 | -$45,253 | 1x | 0.21 | 0.09 |
| ATM quarterly, catch up at the next trade | 48 | 0.19 | 0.06 | -$131,230 | 18x | 0.02 | -$472,510 | 67x | 0.15 | 0.05 |
| ATM quarterly, catch up after an up quarter | 48 | 0.26 | 0.12 | -$48,189 | 11x | 0.02 | -$282,810 | 45x | 0.25 | 0.08 |
| 2.5% OTM quarterly, catch up after an up quarter | 48 | 0.31 | 0.08 | -$69,692 | 12x | 0.04 | -$126,400 | 25x | 0.20 | 0.08 |
| 5% OTM quarterly, hedge from entry, catch up after an up quarter | 48 | 0.22 | 0.11 | -$32,216 | 11x | 0.01 | -$286,611 | 67x | 0.22 | 0.07 |
| ATM monthly, fixed size | 16 | 0.13 | 0.03 | -$64,508 | 1x | -0.00 | -$97,826 | 1x | 0.12 | 0.03 |
| ATM monthly, catch up at the next trade | 16 | 0.12 | 0.01 | -$1,451,354 | 220x | 0.00 | -$4,042,667 | 665x | 0.03 | 0.01 |
| ATM monthly, catch up after an up month | 16 | 0.31 | 0.14 | -$80,169 | 16x | 0.10 | -$98,742 | 27x | 0.20 | 0.13 |
| ATM quarterly, sell only after an up quarter, catch up then | 48 | 0.22 | 0.02 | -$259,738 | 36x | 0.01 | -$746,204 | 116x | 0.05 | 0.02 |
| ATM quarterly, sell only after an up quarter, fixed size | 48 | 0.19 | 0.03 | -$31,883 | 1x | 0.00 | -$42,049 | 1x | 0.09 | 0.03 |
| 2.5% OTM quarterly, sell only after an up quarter, catch up then | 48 | 0.26 | 0.07 | -$81,774 | 21x | 0.03 | -$146,951 | 39x | 0.13 | 0.06 |
| ATM monthly, sell only after an up month, catch up then | 16 | 0.23 | 0.18 | -$56,906 | 23x | 0.12 | -$77,984 | 34x | 0.27 | 0.16 |
| ATM quarterly, sell only after an up quarter, catch up then, delta cap | 48 | 0.18 | 0.10 | -$49,735 | 6x | 0.09 | -$60,882 | 7x | 0.19 | 0.12 |

**Why it helps: the 2000-03 bust** (Feb/May/Aug/Nov calendar, from 1990, ATM, -5% hedge, cumulated loss per $100k):

| Sold | NQ up last quarter | At once: size | At once: loss at expiry | At once: worst day | After up: size | After up: loss at expiry | After up: worst day |
|---|---|---|---|---|---|---|---|
| 2000-02-18 | yes | 1.0x | -$5,047 | -$5,206 | 1.0x | -$5,047 | -$5,148 |
| 2000-05-19 | no | 1.6x | -$11,668 | -$13,868 | 1.0x | -$9,263 | -$10,664 |
| 2000-08-18 | yes | 2.7x | -$21,092 | -$21,421 | 2.3x | -$17,472 | -$17,574 |
| 2000-11-17 | no | 3.2x | -$39,881 | -$41,127 | 1.0x | -$23,271 | -$23,656 |
| 2001-02-16 | no | 4.6x | -$56,167 | -$57,195 | 1.0x | -$26,812 | -$27,035 |
| 2001-05-18 | no | 6.9x | -$70,563 | -$83,805 | 1.0x | -$28,896 | -$30,812 |
| 2001-08-17 | no | 8.1x | -$79,082 | -$96,943 | 1.0x | -$29,946 | -$32,148 |
| 2001-11-16 | yes | 8.2x | -$40,906 | -$80,682 | 3.7x | -$12,601 | -$30,673 |
| 2002-02-15 | no | 6.1x | -$49,926 | -$62,667 | 1.0x | -$14,078 | -$16,166 |
| 2002-05-17 | no | 6.7x | -$63,695 | -$66,470 | 1.0x | -$16,133 | -$16,547 |
| 2002-08-16 | no | 8.5x | -$83,646 | -$86,948 | 1.0x | -$18,490 | -$18,880 |
| 2002-11-15 | yes | 10.5x | -$79,878 | -$98,692 | 3.1x | -$17,377 | -$22,937 |
| 2003-02-21 | no | 11.8x | -$99,894 | -$122,714 | 1.0x | -$19,070 | -$21,000 |
| 2003-05-16 | yes | 18.0x | $0 | -$131,230 | 4.2x | $0 | -$26,460 |

* **Waiting for an up quarter is the first catch-up rule that beats fixed size.** ATM quarterly with the -5% hedge, over 48 start-year and calendar tests: median Calmar 0.26 against 0.20 at fixed size and 0.19 catching up at once; worst test 0.12 against 0.09 and 0.06. It beat fixed size in 33 and catching up at once in 35 of the 48 tests. Worst day -$48,189 instead of -$131,230, biggest size 11x instead of 18x.
* **Why:** in a long fall, catching up at once adds size every quarter while NQ keeps falling. Waiting for an up quarter sells base size through the fall and makes the catch-up trade only after NQ has risen for a quarter. In 2000-03 the catch-up-at-once rule grew to 18x and -$131,230; waiting stayed at 1x after every down quarter and reached -$32,148. Both had won the loss back by May 2003.
* **Monthly puts work with it too:** catch up after an up month, median Calmar 0.31 over 16 start years (fixed monthly 0.13, catching up at once needed 220x), better than fixed size in 16 of 16, but it needs up to 16x size and a worst day of -$80,169.
* **Waiting for a winning trade instead is worse:** on quarterly puts median Calmar 0.08 with up to 27x size; on monthly puts 0.22, below waiting for an up month.
* **Selling only after an up quarter, and catching up then, is worse than catching up after an up quarter while selling every quarter.** ATM quarterly, -5% hedge, 48 tests: median Calmar 0.22 against 0.26, worst test 0.02 against 0.12, worst day -$259,738 against -$48,189, biggest size 36x against 11x. It did better in only 9 of 48 tests. Skipping does not shrink the loss, it only waits: the whole catch-up then lands on the few up quarters, which in a long bear market are short rallies. On the Jan/Apr/Jul/Oct calendar it sold 20x in Jan 2002, 25x in Jan 2003, 36x in Apr 2003; in Jan 2003 NQ fell through the hedge trigger and bounced back, and the hedge lost $229,025 at that size (table below).
* **With the delta cap instead of the -5% hedge, skipping is the tamest catch-up rule:** biggest size 5.5x (7.4x with implied vol 10% lower), worst day -$49,735, worst test 0.10; but its median Calmar (0.18) is below fixed size (0.20).
* **Monthly puts, selling only after an up month: the steadiest Calmar of all** (worst test 0.18, 0.12 with implied vol 10% lower) and a worst day of -$56,906, but a lower median than catching up after an up month while selling every month (0.23 against 0.31) and up to 23x size (34x with implied vol 10% lower). Better than monthly fixed size in 16 of 16 start years, better than the sell-every-month version in 7.
* **The -5% hedge is still needed:** without it the same timing rule had a worst day of -$248,039 and wiped out a reinvested account; the delta cap was in between.
* **It is still a martingale.** If true implied vol was 10% lower than the model, the ATM quarterly version needed 45x size and had a worst day of -$282,810 (fixed size -$45,253). The monthly version held up best there (27x, -$98,742). Cap the size, or check live premiums against the model.
**Selling only after an up quarter in 2000-03** (Jan/Apr/Jul/Oct calendar, from 1990, ATM, -5% hedge, per $100k; size 0 = skipped):

| Sold | NQ up last quarter | Size | Quarter P&L | of which hedge | Loss at expiry | Worst day |
|---|---|---|---|---|---|---|
| 2000-01-21 | yes | 9.7x | -$67,630 | -$38,155 | -$128,268 | -$128,268 |
| 2000-04-20 | no | 0.0x | $0 | $0 | -$128,268 | -$130,042 |
| 2000-07-21 | yes | 17.6x | -$43,108 | $45,307 | -$171,376 | -$186,978 |
| 2000-10-20 | no | 0.0x | $0 | $0 | -$171,376 | -$171,376 |
| 2001-01-19 | no | 0.0x | $0 | $0 | -$171,376 | -$171,376 |
| 2001-04-20 | no | 0.0x | $0 | $0 | -$171,376 | -$171,376 |
| 2001-07-20 | no | 0.0x | $0 | $0 | -$171,376 | -$171,376 |
| 2001-10-19 | no | 0.0x | $0 | $0 | -$171,376 | -$173,550 |
| 2002-01-18 | yes | 20.4x | -$897 | $38,409 | -$172,272 | -$205,579 |
| 2002-04-19 | no | 0.0x | $0 | $0 | -$172,272 | -$172,272 |
| 2002-07-19 | no | 0.0x | $0 | $0 | -$172,272 | -$172,272 |
| 2002-10-18 | no | 0.0x | $0 | $0 | -$172,272 | -$175,078 |
| 2003-01-17 | yes | 25.4x | -$50,657 | -$229,025 | -$222,929 | -$259,738 |
| 2003-04-17 | yes | 35.7x | $229,353 | $0 | $0 | -$247,696 |
| 2003-07-18 | yes | 1.0x | -$1,537 | -$7,758 | -$1,537 | -$1,817 |

* Full results: [`results/catchup_summary.csv`](../results/catchup_summary.csv) (every strike, hedge and timing), [`results/catchup_study.csv`](../results/catchup_study.csv), [`results/catchup_robustness.csv`](../results/catchup_robustness.csv), [`results/catchup_crash_2000_03.csv`](../results/catchup_crash_2000_03.csv), [`results/catchup_skip_2000_03.csv`](../results/catchup_skip_2000_03.csv).

### 9.7 Recovery times, and running several versions together

Each version is one book of $100k base notional with its own loss ledger (its catch-up only sees its own losses), not reinvested, ATM put with the -5% hedge to expiry unless noted; daily marked P&L from 16 Mar 1990 (and from 20 Mar 2008) to 18 Sep 2026. *Below the old high* = total P&L under its highest level so far; the stretch ends the day P&L is back at that high. *Loss campaign* = periods from the first loss until the cumulated loss is won back.

**Recovery times** (drawdown counts and lengths from 1990):

| Version | Calmar 1990+ / 2008+ | Worst drawdown | Longest below old high, 1990+ | Longest, 2008+ | Drawdowns > $10k | ... median length | ... over 1 year | Longest loss campaign |
|---|---|---|---|---|---|---|---|---|
| Fixed size, quarterly | 0.16 / 0.40 | $25,556 | 9.6 yrs (Mar 2000 to Oct 2009) | 1.9 yrs | 8 | 17 months | 5 | 22 quarters |
| Version 1: quarterly, catch up after an up quarter | 0.27 / 0.39 | $25,939 | 3.4 yrs (Mar 2000 to Aug 2003) | 1.9 yrs | 13 | 13 months | 7 | 14 quarters |
| Version 1 on Jan/Apr/Jul/Oct | 0.12 / 0.17 | $49,855 | 4.4 yrs (Jan 1999 to Jun 2003) | 1.2 yrs | 9 | 15 months | 5 | 23 quarters |
| Version 1 on Feb/May/Aug/Nov | 0.19 / 0.31 | $38,648 | 3.4 yrs (Mar 2000 to Aug 2003) | 1.4 yrs | 7 | 8 months | 3 | 14 quarters |
| Version 2: quarterly, sell only after an up quarter | 0.22 / 0.24 | $28,580 | 2.8 yrs (Mar 2000 to Jan 2003) | 2.0 yrs | 14 | 12 months | 7 | 14 quarters |
| Version 2 with the delta cap | 0.13 / 0.33 | $50,976 | 3.2 yrs (Mar 2000 to May 2003) | 1.6 yrs | 11 | 16 months | 7 | 13 quarters |
| Monthly version 1: catch up after an up month | 0.14 / 0.45 | $80,111 | 1.3 yrs (Jul 2000 to Nov 2001) | 0.8 yrs | 25 | 5 months | 1 | 16 months |
| Monthly version 2: sell only after an up month | 0.19 / 0.28 | $57,190 | 1.3 yrs (Jul 2000 to Oct 2001) | 0.8 yrs | 27 | 5 months | 1 | 16 months |

**Correlation of monthly P&L, from 1990** (V1 = sell every quarter, catch up after an up quarter; V2 = sell only after an up quarter; Mar/Jan/Feb = roll calendar):

|  | Fixed | V1 Mar | V1 Jan | V1 Feb | V2 | V2 cap | Monthly V1 | Monthly V2 |
|---|---|---|---|---|---|---|---|---|
| Fixed | 1.00 | 0.89 | 0.41 | 0.45 | 0.71 | 0.47 | 0.50 | 0.42 |
| V1 Mar | 0.89 | 1.00 | 0.36 | 0.46 | 0.84 | 0.47 | 0.41 | 0.34 |
| V1 Jan | 0.41 | 0.36 | 1.00 | 0.44 | 0.32 | 0.44 | 0.42 | 0.35 |
| V1 Feb | 0.45 | 0.46 | 0.44 | 1.00 | 0.45 | 0.47 | 0.45 | 0.36 |
| V2 | 0.71 | 0.84 | 0.32 | 0.45 | 1.00 | 0.60 | 0.26 | 0.23 |
| V2 cap | 0.47 | 0.47 | 0.44 | 0.47 | 0.60 | 1.00 | 0.27 | 0.21 |
| Monthly V1 | 0.50 | 0.41 | 0.42 | 0.45 | 0.26 | 0.27 | 1.00 | 0.75 |
| Monthly V2 | 0.42 | 0.34 | 0.35 | 0.36 | 0.23 | 0.21 | 0.75 | 1.00 |

**Running versions together.** *Worst drawdown vs its parts* = the mix's worst drawdown as a % of the weighted sum of its parts' worst drawdowns (100% = no diversification), from 1990 / from 2008:

| Mix (total base $100k) | Calmar 1990+ | Its parts, 1990+: best / average | Calmar 2008+ | Its parts, 2008+: best / average | Worst drawdown vs its parts | Longest below old high, 1990+ / 2008+ |
|---|---|---|---|---|---|---|
| Version 1 on all three quarterly calendars (1/3 each) | 0.22 | 0.27 / 0.19 | 0.49 | 0.39 / 0.29 | 80% / 53% | 3.3 / 1.3 yrs |
| Version 1 + monthly version 1 (1/2 each) | 0.18 | 0.27 / 0.21 | 0.52 | 0.45 / 0.42 | 97% / 81% | 1.6 / 1.5 yrs |
| Version 1 + monthly version 2 (1/2 each) | 0.28 | 0.27 / 0.23 | 0.35 | 0.39 / 0.34 | 75% / 90% | 1.6 / 1.5 yrs |
| Version 1 + version 2 with delta cap (1/2 each) | 0.25 | 0.27 / 0.20 | 0.40 | 0.39 / 0.36 | 71% / 90% | 3.3 / 1.8 yrs |
| Monthly version 1 + monthly version 2 (1/2 each) | 0.21 | 0.19 / 0.16 | 0.39 | 0.45 / 0.37 | 78% / 91% | 1.3 / 0.8 yrs |
| Version 1 ladder (1/6 each calendar) + monthly version 2 (1/2) | 0.28 | 0.27 / 0.19 | 0.41 | 0.39 / 0.29 | 65% / 67% | 1.7 / 1.5 yrs |

* **Catching up shortens recovery a lot.** Fixed size stayed below its March 2000 high for 9.6 years (until Oct 2009); version 1 for 3.4 years (until Aug 2003). Since 2008 the longest stretch on the Mar/Jun/Sep/Dec calendar was about 2 years (2011-13), with or without catching up.
* **Monthly versions recover fastest:** longest stretch below the high 1.3 years for both since 1990, typical drawdown over in about 5 months, only 1 longer than a year. The price is deeper drawdowns ($57,190 for monthly version 2) and larger sizes.
* **Two rules on the same puts barely diversify:** monthly P&L correlation 0.84 (version 1 and 2, same calendar), 0.75 (the two monthly versions), 0.89 (version 1 and fixed size). **Different roll dates do:** 0.36-0.46 between version 1 on different calendars, 0.34 between version 1 and monthly version 2.
* **Spreading version 1 over the three calendars** gives up the lucky Mar/Jun/Sep/Dec result from 1990 (Calmar 0.22 against 0.27) but is better than the average calendar (0.19), and from 2008 it beats every single calendar (0.49 against 0.39). Its worst drawdown is 80% / 53% of the parts'.
* **Best mix tested: half version 1 spread over the three quarterly calendars, half monthly version 2.** Calmar 0.28 from 1990 and 0.41 from 2008, at or above its best part in both; worst drawdown 65% / 67% of its parts'; longest stretch below the old high 1.7 years from 1990 (version 1 alone 3.4).
* Files: [`results/mix_recovery.csv`](../results/mix_recovery.csv), [`results/mix_combinations.csv`](../results/mix_combinations.csv), [`results/mix_correlation.csv`](../results/mix_correlation.csv), [`results/mix_weekly_pnl.csv`](../results/mix_weekly_pnl.csv).

### 9.8 The same strategy on the S&P 500 (ES options), and a maximum size

Same engine, rules, hedge and $100k base notional; only the inputs change. Underlying = S&P 500 (the ES future is SPX x exp((r - q) T), q = trailing 12-month dividend yield from the S&P 500 total-return index); implied vol from VIX (VXO before 1990) instead of VXN, with the same ATM-vs-index fit (ATM about 0.89 x VIX) and skew; commission $2.50 per ES option, slippage 0.5 vol pt and 1 bp per futures side as for NQ. There is no free SPX ATM vol index to refit the ATM level on, so read the *implied vol -10%* columns as part of the result.

**One period at fixed size** (average over every roll from 1990):

| Fixed size, ATM put, -5% hedge, from 1990 | NDX quarterly | SPX quarterly | NDX monthly | SPX monthly |
|---|---|---|---|---|
| Implied vol at entry | 24.7% | 18.3% | 22.7% | 16.7% |
| Premium, % of notional | 4.77% | 3.51% | 2.53% | 1.85% |
| P&L per period after hedge and costs | 1.00% | 1.02% | 0.23% | 0.45% |
| P&L per year per $100k | $4,006 | $4,084 | $2,777 | $5,428 |
| Ends in the money | 30% | 28% | 36% | 37% |
| -5% hedge switched on | 45% | 34% | 28% | 16% |
| Worst period | -8.2% | -7.2% | -8.3% | -9.2% |
| Index move per period, std dev | 12.9% | 8.3% | 6.9% | 4.8% |
| P&L per unit of index move | 0.08 | 0.12 | 0.03 | 0.09 |

**The versions on both indexes**: 48 quarterly tests (three roll calendars x every second start year 1990-2020) and 16 monthly tests; the implied vol -10% columns use starts 2008 and 1990 on every calendar:

| Version (ATM put, -5% hedge unless noted) | Calmar median, NDX / SPX | Calmar worst, NDX / SPX | Worst day, NDX / SPX | Max size, NDX / SPX | Implied vol -10%: worst day, NDX / SPX | ... max size |
|---|---|---|---|---|---|---|
| quarterly, fixed size | 0.20 / 0.28 | 0.09 / 0.13 | -$29,770 / -$27,168 | 1x / 1x | -$45,253 / -$31,792 | 1x / 1x |
| quarterly, catch up at the next trade | 0.19 / 0.27 | 0.06 / 0.01 | -$131,230 / -$587,273 | 18x / 109x | -$472,510 / -$1,715,449 | 67x / 341x |
| quarterly, catch up after an up quarter | 0.26 / 0.29 | 0.12 / 0.03 | -$48,189 / -$211,738 | 11x / 43x | -$282,810 / -$640,032 | 45x / 139x |
| quarterly, sell only after an up quarter, catch up then | 0.22 / 0.26 | 0.02 / 0.03 | -$259,738 / -$205,827 | 36x / 42x | -$746,204 / -$462,629 | 116x / 101x |
| quarterly, sell only after an up quarter, catch up then, delta cap | 0.18 / 0.24 | 0.10 / 0.06 | -$49,735 / -$92,317 | 6x / 11x | -$60,882 / -$196,137 | 7x / 23x |
| monthly, fixed size | 0.13 / 0.28 | 0.03 / 0.15 | -$64,508 / -$29,122 | 1x / 1x | -$97,826 / -$38,652 | 1x / 1x |
| monthly, catch up after an up month | 0.31 / 0.25 | 0.14 / 0.21 | -$80,169 / -$44,547 | 16x / 14x | -$98,742 / -$60,256 | 27x / 19x |
| monthly, sell only after an up month, catch up then | 0.23 / 0.11 | 0.18 / 0.11 | -$56,906 / -$71,260 | 23x / 31x | -$77,984 / -$100,211 | 34x / 46x |

**Recovery times on SPX** (same books as section 9.7):

| SPX version (one book, $100k base) | Calmar 1990+ / 2008+ | Worst drawdown 1990+ / 2008+ | Longest below old high, 1990+ | Longest, 2008+ | Drawdowns > $10k: median length |
|---|---|---|---|---|---|
| Fixed size, quarterly | 0.19 / 0.38 | $21,766 / $14,897 | 2.5 yrs (Jul 2007 to Jan 2010) | 2.0 yrs | 26 months |
| Version 1: quarterly, catch up after an up quarter | 0.03 / 0.53 | $212,605 / $14,897 | 3.6 yrs (Feb 2000 to Sep 2003) | 1.2 yrs | 9 months |
| Version 1 on Jan/Apr/Jul/Oct | 0.30 / 0.35 | $21,929 / $19,571 | 1.5 yrs (Aug 2000 to Mar 2002) | 1.0 yrs | 11 months |
| Version 1 on Feb/May/Aug/Nov | 0.10 / 0.22 | $69,706 / $33,868 | 2.9 yrs (Aug 2000 to Aug 2003) | 1.5 yrs | 15 months |
| Version 2: quarterly, sell only after an up quarter | 0.03 / 0.52 | $207,680 / $13,879 | 3.6 yrs (Feb 2000 to Sep 2003) | 1.3 yrs | 13 months |
| Version 2 with the delta cap | 0.06 / 0.30 | $93,950 / $21,834 | 3.6 yrs (Jan 2000 to Aug 2003) | 1.2 yrs | 9 months |
| Monthly version 1: catch up after an up month | 0.23 / 0.29 | $44,818 / $38,959 | 1.0 yrs (May 2008 to May 2009) | 1.0 yrs | 4 months |
| Monthly version 2: sell only after an up month | 0.11 / 0.17 | $72,695 / $54,373 | 1.0 yrs (May 2008 to May 2009) | 1.0 yrs | 5 months |

**Running SPX versions together** (from 1990 / from 2008):

| SPX mix (total base $100k) | Calmar 1990+ (best part) | Calmar 2008+ (best part) | Worst drawdown vs its parts | Longest below old high |
|---|---|---|---|---|
| Version 1 on all three quarterly calendars (1/3 each) | 0.08 (0.30) | 0.57 (0.53) | 77% / 57% | 3.6 / 1.1 yrs |
| Version 1 + monthly version 1 (1/2 each) | 0.09 (0.23) | 0.41 (0.53) | 75% / 87% | 3.6 / 1.0 yrs |
| Version 1 + monthly version 2 (1/2 each) | 0.08 (0.11) | 0.27 (0.53) | 68% / 92% | 3.6 / 1.0 yrs |
| Version 1 + version 2 with delta cap (1/2 each) | 0.05 (0.06) | 0.52 (0.53) | 81% / 75% | 3.7 / 1.2 yrs |
| Monthly version 1 + monthly version 2 (1/2 each) | 0.23 (0.23) | 0.27 (0.29) | 70% / 81% | 1.0 / 1.0 yrs |
| Version 1 ladder (1/6 each calendar) + monthly version 2 (1/2) | 0.18 (0.30) | 0.28 (0.53) | 47% / 77% | 1.9 / 1.1 yrs |
| Fixed size quarterly + monthly version 1 (1/2 each) | 0.26 (0.23) | 0.36 (0.38) | 83% / 87% | 1.9 / 1.0 yrs |
| Version 1 ladder (1/6 each calendar) + monthly version 1 (1/2) | 0.21 (0.30) | 0.36 (0.53) | 54% / 83% | 1.9 / 1.1 yrs |

**NDX and SPX books side by side** (from 1990 / from 2008):

| NDX book + SPX book (1/2 each, total base $100k) | Monthly P&L correlation of the two halves | Calmar 1990+ (NDX half, SPX half) | Calmar 2008+ (NDX half, SPX half) | Worst drawdown vs its parts | Longest below old high |
|---|---|---|---|---|---|
| NDX fixed size + SPX fixed size | 0.75 / 0.89 | 0.22 (0.16, 0.19) | 0.39 (0.40, 0.38) | 76% / 100% | 4.4 / 1.9 yrs |
| NDX version 1 + SPX version 1 | 0.40 / 0.86 | 0.06 (0.27, 0.03) | 0.56 (0.39, 0.53) | 96% / 81% | 3.6 / 1.3 yrs |
| NDX monthly version 1 + SPX monthly version 1 | 0.56 / 0.66 | 0.23 (0.14, 0.23) | 0.46 (0.45, 0.29) | 75% / 77% | 1.2 / 0.9 yrs |
| NDX version 1 + SPX monthly version 1 | 0.33 / 0.49 | 0.32 (0.27, 0.23) | 0.42 (0.39, 0.29) | 76% / 77% | 1.6 / 1.2 yrs |
| NDX best mix (version 1 ladder + monthly version 2) + SPX monthly version 1 | 0.51 / 0.60 | 0.37 (0.28, 0.23) | 0.47 (0.41, 0.29) | 68% / 70% | 1.6 / 0.9 yrs |

**A maximum size for the catch-up trade** (capital needed = worst cumulated loss + 10% margin on the largest position; same tests as above):

| Version | Max size | NDX: Calmar median (worst) | NDX: worst day | NDX: capital needed | NDX: worst day, implied vol -10% | SPX: Calmar median (worst) | SPX: worst day | SPX: capital needed | SPX: worst day, implied vol -10% |
|---|---|---|---|---|---|---|---|---|---|
| Version 1, quarterly | 1x (= fixed size) | 0.20 (0.09) | -$29,770 | $39,770 | -$45,253 | 0.28 (0.13) | -$27,168 | $37,168 | -$31,792 |
| Version 1, quarterly | 3x | 0.26 (0.09) | -$47,600 | $75,527 | -$106,229 | 0.29 (0.11) | -$50,249 | $80,249 | -$64,892 |
| Version 1, quarterly | 5x | 0.26 (0.07) | -$68,718 | $117,489 | -$152,140 | 0.29 (0.08) | -$76,814 | $126,814 | -$98,936 |
| Version 1, quarterly | 8x | 0.26 (0.12) | -$48,189 | $118,791 | -$199,951 | 0.29 (0.05) | -$108,980 | $188,980 | -$145,337 |
| Version 1, quarterly | none | 0.26 (0.12) | -$48,189 | $142,997 | -$282,810 | 0.29 (0.03) | -$211,738 | $642,258 | -$640,032 |
| Monthly version 1 | 1x (= fixed size) | 0.13 (0.03) | -$64,508 | $74,508 | -$97,826 | 0.28 (0.15) | -$29,122 | $39,122 | -$38,652 |
| Monthly version 1 | 3x | 0.21 (0.07) | -$80,053 | $105,071 | -$144,733 | 0.28 (0.19) | -$38,806 | $68,806 | -$84,771 |
| Monthly version 1 | 5x | 0.23 (0.07) | -$104,730 | $151,915 | -$173,011 | 0.28 (0.18) | -$48,327 | $98,327 | -$136,440 |
| Monthly version 1 | 8x | 0.29 (0.13) | -$77,817 | $157,817 | -$250,868 | 0.25 (0.20) | -$44,758 | $124,758 | -$75,118 |
| Monthly version 1 | none | 0.31 (0.14) | -$80,169 | $195,794 | -$98,742 | 0.25 (0.21) | -$44,547 | $182,046 | -$60,256 |
| Monthly version 2 | 1x (= fixed size) | 0.17 (0.10) | -$25,840 | $35,840 | -$38,936 | 0.10 (0.05) | -$26,601 | $36,601 | -$36,958 |
| Monthly version 2 | 3x | 0.20 (0.10) | -$68,864 | $98,864 | -$100,725 | 0.09 (0.08) | -$56,805 | $86,805 | -$95,045 |
| Monthly version 2 | 5x | 0.19 (0.08) | -$103,919 | $153,919 | -$127,411 | 0.08 (0.07) | -$84,941 | $134,941 | -$135,117 |
| Monthly version 2 | 8x | 0.21 (0.09) | -$102,007 | $182,007 | -$170,046 | 0.06 (0.05) | -$123,289 | $203,289 | -$209,739 |
| Monthly version 2 | none | 0.23 (0.18) | -$56,906 | $265,386 | -$77,984 | 0.11 (0.11) | -$71,260 | $380,235 | -$100,211 |

* **Per $100k the SPX put earns about the same as the NDX put, with less risk.** Its premium is smaller (3.5% against 4.8% a quarter), but the S&P moves less (std dev of the quarterly move 8.3% against 12.9%) and the -5% hedge switches on in 34% of quarters against 45%: $4,084 a year at fixed size against $4,006, 1.6x as much per unit of index move. Monthly the gap is larger: $5,428 a year on SPX against $2,777.
* **Fixed size is better on SPX:** median Calmar 0.28 against 0.20 quarterly, 0.28 against 0.13 monthly.
* **Catching up quarterly is more dangerous on SPX.** The smaller premium needs a larger size to win back the same loss. Version 1 has the same median Calmar as fixed size (0.29; it beat fixed size in 25 of 48 tests), but on Mar/Jun/Sep/Dec from 1990 a chain of up quarters followed by new losses in 2000-03 pushed it to 43x in Jun 2003: the hedge lost $133,483 and $163,927 in the quarters from Dec 2002 and Mar 2003 when the S&P fell through the trigger and came back, and the worst day was -$211,738 ([`results/spx_v1_2000_03.csv`](../results/spx_v1_2000_03.csv)).
* **The best SPX version is monthly version 1** (sell every month, catch up after an up month): median Calmar 0.25, worst 0.21 (the best worst case of every version on either index), worst day -$44,547, at most 14x; better than fixed size in 12 of 16 tests; longest stretch below the high 1.0 years. Monthly version 2 (sell only after an up month) does badly on SPX (median 0.11).
* **Same rule on both indexes diversifies little since 2008**: monthly P&L correlation 0.89 at fixed size, 0.86 for version 1 (0.75 and 0.40 from 1990). **Best combination tested:** the NDX best mix from section 9.7 plus SPX monthly version 1, half each: Calmar 0.37 from 1990 and 0.47 from 2008, longest stretch below the high 1.6 years.
* **A 3x cap on quarterly version 1 keeps the median result and removes most of the stress tail.** Median Calmar 0.26 (uncapped 0.26) on NDX and 0.29 (0.29) on SPX; worst test 0.09 (0.12) on NDX and 0.11 (0.03) on SPX; capital needed $75,527 instead of $142,997 (NDX) and $80,249 instead of $642,258 (SPX); with implied vol 10% lower the worst day is -$106,229 instead of -$282,810 (NDX) and -$64,892 instead of -$640,032 (SPX).
* **On the monthly versions a cap is mixed.** A capped catch-up takes several months, so a loss can still be open when the next one comes. NDX monthly version 1: median Calmar 0.21 with a 3x cap against 0.31 uncapped, with no smaller worst day (-$80,053 against -$80,169). SPX monthly version 1: a 3x cap keeps its Calmar (0.28 against 0.25) and needs $68,806 instead of $182,046, but with implied vol 10% lower its worst day is -$84,771 against -$60,256 uncapped (2 tests only).
* Files: [`results/spx_vs_ndx_periods.csv`](../results/spx_vs_ndx_periods.csv), [`results/spx_robustness.csv`](../results/spx_robustness.csv), [`results/spx_start_years.csv`](../results/spx_start_years.csv), [`results/spx_recovery.csv`](../results/spx_recovery.csv), [`results/spx_combinations.csv`](../results/spx_combinations.csv), [`results/spx_correlation.csv`](../results/spx_correlation.csv), [`results/ndx_spx_together.csv`](../results/ndx_spx_together.csv), [`results/size_caps.csv`](../results/size_caps.csv), [`results/size_caps_by_test.csv`](../results/size_caps_by_test.csv).

### 9.9 Hedge trigger: does SPX need -2% or -3% instead of -5%?

The S&P moves about a third less than the Nasdaq-100 (section 9.8), so a 5% fall is a bigger event on SPX. Tested: the delta hedge switched on when the future closes t% below the strike and kept to expiry, for t = 0% (as soon as the put is in the money), 2%, 3%, 4%, 5% (the rule so far) and 7%, and no hedge; on both indexes, same tests as section 9.8.

**SPX, one period at a time at fixed size, from 1990** (Mar/Jun/Sep/Dec and monthly rolls; hedge P&L includes its trading cost):

| Trigger | Quarterly: P&L per year per $100k | ... quarters hedged | ... hedge P&L per year | ... hedged quarters where the put expired worthless | ... worst quarter | Monthly: P&L per year | ... months hedged | ... worst month |
|---|---|---|---|---|---|---|---|---|
| no hedge | $6,291 | 0% | $0 |  | -26.0% | $6,023 | 0% | -29.4% |
| at the strike (0%) | $1,870 | 92% | -$4,422 | 69% | -5.0% | $1,018 | 84% | -3.9% |
| -2% | $1,515 | 69% | -$4,776 | 61% | -5.0% | $2,168 | 45% | -5.4% |
| -3% | $3,285 | 52% | -$3,007 | 51% | -5.0% | $4,505 | 29% | -5.4% |
| -4% | $3,968 | 40% | -$2,323 | 43% | -7.2% | $5,241 | 21% | -5.9% |
| -5% | $4,084 | 34% | -$2,207 | 40% | -7.2% | $5,428 | 16% | -9.2% |
| -7% | $5,261 | 23% | -$1,031 | 24% | -9.6% | $5,819 | 8% | -9.9% |

**SPX: Calmar median (worst test)**, 48 quarterly / 16 monthly tests:

| Trigger | Quarterly, fixed size | Version 1 | Version 1 capped at 3x | Monthly, fixed size | Monthly version 1 |
|---|---|---|---|---|---|
| no hedge | 0.15 (0.12) | 0.19 (0.09) | 0.18 (0.07) | 0.14 (0.10) | 0.22 (0.16) |
| at the strike (0%) | 0.17 (0.08) | 0.11 (0.08) | 0.11 (0.06) | 0.08 (0.04) | 0.05 (0.03) |
| -2% | 0.19 (0.06) | 0.12 (0.01) | 0.13 (0.04) | 0.10 (0.04) | 0.14 (0.06) |
| -3% | 0.28 (0.16) | 0.22 (0.06) | 0.22 (0.12) | 0.33 (0.13) | 0.06 (0.05) |
| -4% | 0.24 (0.13) | 0.23 (0.04) | 0.23 (0.11) | 0.40 (0.15) | 0.22 (0.20) |
| -5% | 0.28 (0.13) | 0.29 (0.03) | 0.29 (0.11) | 0.28 (0.15) | 0.25 (0.21) |
| -7% | 0.23 (0.13) | 0.26 (0.09) | 0.26 (0.15) | 0.20 (0.15) | 0.13 (0.12) |

**SPX: worst day / largest size**:

| Trigger | Quarterly, fixed size | Version 1 | Version 1 capped at 3x | Monthly, fixed size | Monthly version 1 |
|---|---|---|---|---|---|
| no hedge | -$44,036 / 1x | -$101,072 / 17x | -$95,894 / 3x | -$42,361 / 1x | -$61,892 / 17x |
| at the strike (0%) | -$13,062 / 1x | -$22,792 / 4x | -$22,792 / 3x | -$21,906 / 1x | -$104,511 / 25x |
| -2% | -$18,796 / 1x | -$248,513 / 39x | -$43,410 / 3x | -$31,468 / 1x | -$111,989 / 38x |
| -3% | -$16,550 / 1x | -$80,087 / 17x | -$36,522 / 3x | -$26,102 / 1x | -$156,608 / 75x |
| -4% | -$20,916 / 1x | -$159,772 / 33x | -$47,585 / 3x | -$27,952 / 1x | -$42,934 / 14x |
| -5% | -$27,168 / 1x | -$211,738 / 43x | -$50,249 / 3x | -$29,122 / 1x | -$44,547 / 14x |
| -7% | -$34,246 / 1x | -$82,257 / 16x | -$43,987 / 3x | -$29,723 / 1x | -$82,533 / 14x |

**SPX with implied vol 10% lower: Calmar median (worst test)**, starts 2008 and 1990:

| Trigger | Quarterly, fixed size | Version 1 | Version 1 capped at 3x | Monthly, fixed size | Monthly version 1 |
|---|---|---|---|---|---|
| no hedge | 0.12 (0.10) | 0.15 (0.06) | 0.14 (0.06) | 0.08 (0.07) | 0.14 (0.13) |
| at the strike (0%) | 0.02 (-0.01) | 0.02 (0.01) | 0.02 (0.01) | -0.03 (-0.03) | 0.02 (0.00) |
| -2% | 0.07 (0.00) | 0.05 (0.00) | 0.08 (-0.00) | 0.01 (-0.00) | 0.06 (0.01) |
| -3% | 0.11 (0.07) | 0.10 (0.02) | 0.12 (0.05) | 0.12 (0.06) | 0.02 (0.02) |
| -4% | 0.09 (0.07) | 0.13 (0.01) | 0.11 (0.06) | 0.16 (0.08) | 0.12 (0.12) |
| -5% | 0.17 (0.09) | 0.15 (0.01) | 0.18 (0.06) | 0.13 (0.08) | 0.15 (0.15) |
| -7% | 0.14 (0.10) | 0.18 (0.06) | 0.19 (0.12) | 0.10 (0.08) | 0.08 (0.08) |

**NDX for comparison: Calmar median (worst test)**, 48 quarterly / 16 monthly tests:

| Trigger | Quarterly, fixed size | Version 1 | Version 1 capped at 3x | Monthly, fixed size | Monthly version 1 |
|---|---|---|---|---|---|
| no hedge | 0.17 (0.05) | 0.17 (0.04) | 0.16 (0.06) | 0.10 (0.05) | 0.15 (0.09) |
| at the strike (0%) | 0.08 (0.02) | 0.07 (0.01) | 0.05 (0.02) | -0.01 (-0.02) | 0.04 (0.02) |
| -2% | 0.09 (-0.01) | 0.06 (0.02) | 0.07 (0.02) | 0.06 (0.01) | 0.34 (0.07) |
| -3% | 0.13 (0.06) | 0.07 (0.02) | 0.12 (0.03) | 0.14 (0.02) | 0.10 (0.06) |
| -4% | 0.15 (0.05) | 0.23 (0.14) | 0.20 (0.10) | 0.12 (0.02) | 0.41 (0.13) |
| -5% | 0.20 (0.09) | 0.26 (0.12) | 0.26 (0.09) | 0.13 (0.03) | 0.31 (0.14) |
| -7% | 0.22 (0.07) | 0.19 (0.09) | 0.24 (0.10) | 0.16 (0.02) | 0.19 (0.09) |

* **A lower trigger mostly sells dips that come back.** On SPX the -3% hedge switches on in 52% of quarters (-5%: 34%); 76% of those hedges lost money, and in 51% of those quarters the put expired worthless anyway. Hedging costs $3,007 a year per $100k at -3% against $2,207 at -5%; it caps the worst quarter at -5.0% (-5%: -7.2%).
* **On SPX, -2% and hedging at the strike are worse in every version.** Fixed size quarterly: median Calmar 0.19 / 0.17 against 0.28; version 1: 0.12 / 0.11 against 0.29.
* **At fixed size, -3% trades profit for a smaller drawdown.** Quarterly: median Calmar 0.28 (-5%: 0.28), worst test 0.16 (0.13), worst day -$16,550 (-$27,168), median profit $3,711 a year ($4,462). With implied vol 10% lower -3% is worse (0.11 against 0.17). Monthly at fixed size -4% was best: 0.40 (0.15) against 0.28 (0.15) at -5%; the 16 monthly tests are start years on one calendar, so they overlap more than the quarterly ones.
* **The catch-up versions get worse with a lower trigger**, because every hedge loss is added to the loss the next trade must win back. Version 1 capped at 3x: 0.22 at -3%, 0.23 at -4%, 0.29 at -5%. Monthly version 1 at -3%: median 0.06, up to 75x and a worst day of -$156,608 (at -5%: 0.25, 14x, -$44,547).
* **If anything, a wider trigger suits capped version 1 on SPX:** at -7% its median Calmar is 0.26 (-5%: 0.29) but its worst test is 0.15 (0.11), and with implied vol 10% lower its worst day is -$48,852 (-$64,892).
* **No hedge at all** earns the most per period but has the deepest losses (worst quarter -26.0%); its median Calmar is 0.15 at fixed size quarterly against 0.28 with the -5% hedge.
* **NDX:** -5% stays the best or near-best trigger for the quarterly versions (version 1: 0.26; -4%: 0.23; -3%: 0.07).
* **Monthly catch-up results jump between neighbouring triggers** (NDX monthly version 1: 0.34 at -2%, 0.10 at -3%, 0.41 at -4%, 0.31 at -5%): the catch-up size makes the result hang on a few months, so a trigger that wins there is not reliably better. The fixed-size rows are the steadier guide.
* Files: [`results/hedge_trigger.csv`](../results/hedge_trigger.csv), [`results/hedge_trigger_by_test.csv`](../results/hedge_trigger_by_test.csv), [`results/hedge_trigger_periods.csv`](../results/hedge_trigger_periods.csv).

## 10. Combined with the NQ pyramid strategy (one account)

The pyramid study (repo NQPyramidingUP, its chosen version: buy when NQ has recovered 70% of a 5% pullback, add a unit every +1% with a 1% stop on each, sell everything at +20%, and sell 20-delta 7-day calls against every contract) is long only while NQ rallies. After a fall it is stopped out and sits flat, so it needs little capital exactly when the puts here need the most. In one account, one strategy's spare capital can carry the other's need.

Both are measured the same way: US dollars per $100k unit, never reinvested, daily closes, 20 Mar 2008 to 02 Nov 2026 (18.6 years). The puts are the ATM put with the delta hedge from -5% kept to expiry (section 9.2), with the recovery rule or at fixed size. **Calmar** = average profit per year / worst drawdown. **Capital in use** = margin (pyramid: 5.5% of the NQ held, about $3k per MNQ; puts: 10% of the put notional) + the drawdown from the high. In one account the margins add up, but the drawdown is that of the combined P&L.

| Alone, per $100k unit | Profit per year | Worst drawdown | Low point | Calmar | Peak capital in use | Profit / peak capital |
|---|---|---|---|---|---|---|
| Pyramid + weekly calls | $75,535 | -$173,862 | 2025-05-23 | 0.43 | $208,270 | 36% |
| Pyramid, no calls | $59,314 | -$211,200 | 2019-10-09 | 0.28 | $236,707 | 25% |
| Puts, recovery rule (-5% hedge) | $9,831 | -$24,193 | 2016-01-20 | 0.41 | $89,331 | 11% |
| Puts, fixed size (-5% hedge) | $4,988 | -$13,025 | 2009-01-20 | 0.38 | $23,025 | 22% |

The pyramid's figures come from its daily equity curve from 20 Mar 2008, so its worst drawdown here (-$173,862) is a little smaller than in its own intraday report (-$183,452), and Calmar is 0.43 instead of 0.41.

The puts' Calmar differs slightly from section 9.2 (0.42 / 0.40): same worst drawdown, but this window ends on 02 Nov 2026, the pyramid data's last day.

**One pyramid unit plus k put units** (each $100k):

| Mix | Put units | Profit per year | Worst drawdown | Low point | Calmar | Peak capital, one account | Peak capital, two accounts | Profit / peak capital |
|---|---|---|---|---|---|---|---|---|
| Pyramid + weekly calls + puts, recovery rule | 1 | $85,366 | -$181,396 | 2025-05-23 | 0.47 | $242,241 | $297,601 | 35% |
| Pyramid + weekly calls + puts, recovery rule | 2 | $95,197 | -$189,962 | 2025-04-10 | 0.50 | $295,241 | $386,931 | 32% |
| Pyramid + weekly calls + puts, recovery rule | 3 | $105,028 | -$199,658 | 2025-04-10 | 0.53 | $384,123 | $476,262 | 27% |
| Pyramid + weekly calls + puts, recovery rule | 4.75 (best Calmar) | $122,233 | -$217,019 | 2016-05-05 | 0.56 | $540,400 | $632,591 | 23% |
| Pyramid + weekly calls + puts, recovery rule | 7.19 (equal worst drawdown) | $146,185 | -$274,323 | 2016-01-20 | 0.53 | $757,973 | $850,235 | 19% |
| Pyramid + weekly calls + puts, fixed size | 1 | $80,523 | -$182,676 | 2025-05-23 | 0.44 | $226,768 | $231,295 | 36% |
| Pyramid + weekly calls + puts, fixed size | 2 | $85,511 | -$191,491 | 2025-05-23 | 0.45 | $245,266 | $254,320 | 35% |
| Pyramid + weekly calls + puts, fixed size | 3 | $90,499 | -$201,634 | 2025-04-10 | 0.45 | $263,764 | $277,344 | 34% |
| Pyramid + weekly calls + puts, fixed size | 15 (best Calmar) | $150,354 | -$325,887 | 2025-04-10 | 0.46 | $485,740 | $553,642 | 31% |
| Pyramid, no calls + puts, recovery rule | 1 | $69,145 | -$199,861 | 2019-10-08 | 0.35 | $246,361 | $326,037 | 28% |
| Pyramid, no calls + puts, recovery rule | 2 | $78,977 | -$191,025 | 2025-06-20 | 0.41 | $299,824 | $415,368 | 26% |
| Pyramid, no calls + puts, recovery rule | 3 | $88,808 | -$199,542 | 2025-04-10 | 0.45 | $388,622 | $504,698 | 23% |
| Pyramid, no calls + puts, recovery rule | 4.5 (best Calmar) | $103,554 | -$216,398 | 2016-05-05 | 0.48 | $521,820 | $638,694 | 20% |
| Pyramid, no calls + puts, recovery rule | 8.73 (equal worst drawdown) | $145,137 | -$310,844 | 2016-01-20 | 0.47 | $897,413 | $1,016,538 | 16% |
| Pyramid, no calls + puts, fixed size | 1 | $64,302 | -$205,341 | 2019-10-08 | 0.31 | $239,038 | $259,731 | 27% |
| Pyramid, no calls + puts, fixed size | 2 | $69,290 | -$200,229 | 2019-10-08 | 0.35 | $248,557 | $282,756 | 28% |
| Pyramid, no calls + puts, fixed size | 3 | $74,278 | -$201,981 | 2025-06-20 | 0.37 | $267,055 | $305,781 | 28% |
| Pyramid, no calls + puts, fixed size | 15 (best Calmar) | $134,134 | -$325,771 | 2025-04-10 | 0.41 | $489,031 | $582,078 | 27% |

* **Calmar rises with the recovery-rule puts:** 0.43 alone, 0.47 with 1 put unit, 0.50 with 2 and 0.53 with 3, peaking at 0.56 with about 4.75 units. Beyond that the puts dominate and Calmar slides back toward their own 0.41.
* **Fixed-size puts barely move it** (0.44 with 1 unit, at most 0.46). They earn little per unit, and their losses fell in the same 2025 sell-off that produced the pyramid's worst drawdown.
* **Without the weekly calls the gain is bigger:** 0.28 alone, 0.35 with 1 unit, 0.41 with 2, 0.48 at best. That version's worst drawdown (2018-19) had nothing to do with put losses.
* **One account needs less than two separate ones:** at 1 + 2 units, $295,241 at the peak instead of $386,931 (24% less), because the two peaks came at different times.
* **But profit per dollar of capital does not improve.** Profit / peak capital is 36% for the pyramid alone, 35% at 1 + 1, 32% at 1 + 2 and 23% at the best-Calmar mix. The recovery rule's margin is the cost: up to $66,656 per unit in 2016, when it held 6.7x size. With a 6% put margin instead of 10% it is about break-even (37% at 1 + 1, 37% at 1 + 2).

**Does the pyramid free up capital when the market is down?** Daily averages per $100k unit, by how far NDX was below its 52-week high:

| Market | Share of days | Pyramid: NQ held | Pyramid: margin | Puts (recovery): margin | Pyramid: capital in use | Puts (recovery): capital in use |
|---|---|---|---|---|---|---|
| NDX within 5% of its 52-week high | 64% | $556,466 | $30,606 | $13,795 | $75,923 | $15,006 |
| 5-10% below | 16% | $137,286 | $7,551 | $16,208 | $82,550 | $21,162 |
| 10-20% below | 11% | $88,194 | $4,851 | $14,926 | $66,750 | $21,063 |
| more than 20% below | 9% | $149,915 | $8,245 | $20,768 | $23,578 | $28,536 |

![Combined with the pyramid](figures/8_combined_with_pyramid.png)

Worst drawdowns of each strategy, and what the other one did over the same dates:

| Strategy | From | To | NDX | Drawdown | Other strategy, same dates |
|---|---|---|---|---|---|
| Pyramid + weekly calls | 2024-07-10 | 2025-05-23 | +1% | -$173,862 | puts (recovery) -$7,534 |
| Pyramid + weekly calls | 2018-08-31 | 2019-10-09 | +0% | -$172,944 | puts (recovery) +$11,348 |
| Pyramid + weekly calls | 2020-09-02 | 2020-11-02 | -11% | -$167,832 | puts (recovery) +$3,136 |
| Pyramid + weekly calls | 2014-09-18 | 2014-10-15 | -8% | -$130,829 | puts (recovery) -$4,284 |
| Pyramid + weekly calls | 2015-07-20 | 2016-06-27 | -10% | -$125,632 | puts (recovery) -$5,895 |
| Puts, recovery rule | 2015-07-17 | 2016-01-20 | -11% | -$24,193 | pyramid -$95,593 |
| Puts, recovery rule | 2008-06-25 | 2009-01-20 | -41% | -$22,410 | pyramid $0 |
| Puts, recovery rule | 2022-01-03 | 2022-06-17 | -32% | -$17,881 | pyramid $0 |
| Puts, recovery rule | 2010-04-23 | 2010-07-01 | -16% | -$15,338 | pyramid -$114,085 |
| Puts, recovery rule | 2025-02-19 | 2025-04-10 | -17% | -$15,125 | pyramid -$9,703 |

* **Yes for margin.** Near its high the pyramid held $556,466 of NQ on average; 5% or more below it, only $88,194-$149,915. The recovery puts' margin moved the other way. Day by day the two margins were unrelated (correlation 0.04), not opposite.
* **Yes in long bear markets:** in 2 of the puts' 5 worst drawdowns (2008, 2022) the pyramid sat flat and lost nothing.
* **No in choppy corrections:** in Jul 2015-Jan 2016 (pyramid -$95,593), Apr 2010-Jul 2010 (pyramid -$114,085), Feb 2025-Apr 2025 (pyramid -$9,703) both lost at the same time. The pyramid had bought the rally and was stopped out on the way down, just as the puts went in the money. That is the joint risk to plan for.
* In the pyramid's own worst drawdowns (whipsaws near highs) the puts did little either way (-$7,534 to +$11,348).
* Monthly P&L correlation with the pyramid: 0.26 (recovery rule), 0.32 (fixed). Both make money in rising years.

P&L by year, per $100k unit:

| Year | NDX | Pyramid | Puts, recovery | Puts, fixed | Pyramid + 1 put unit (recovery) | Pyramid + 2 put units (recovery) | Pyramid peak margin | Puts (recovery) peak margin |
|---|---|---|---|---|---|---|---|---|
| 2008 (from 20 Mar) | -31% | -$18,518 | -$7,660 | -$4,163 | -$26,178 | -$33,839 | $22,829 | $26,795 |
| 2009 | +54% | $290,072 | $32,682 | $18,184 | $322,754 | $355,437 | $118,165 | $30,853 |
| 2010 | +19% | $49,668 | $7,153 | $540 | $56,821 | $63,974 | $94,356 | $30,433 |
| 2011 | +1% | -$65,576 | $3,099 | $2,625 | -$62,477 | -$59,378 | $28,670 | $24,522 |
| 2012 | +17% | -$15,215 | $9,190 | $1,780 | -$6,025 | $3,166 | $41,281 | $24,522 |
| 2013 | +35% | $155,996 | $15,933 | $11,929 | $171,929 | $187,861 | $116,804 | $21,847 |
| 2014 | +18% | $119,552 | -$841 | -$2,544 | $118,711 | $117,870 | $122,731 | $21,735 |
| 2015 | +8% | -$73,266 | $4,999 | $562 | -$68,267 | -$63,267 | $67,320 | $34,839 |
| 2016 | +6% | $77,170 | $11,522 | $4,367 | $88,692 | $100,215 | $107,124 | $66,656 |
| 2017 | +32% | $58,164 | $9,971 | $9,971 | $68,135 | $78,107 | $80,035 | $10,000 |
| 2018 | -1% | -$97,133 | $4,796 | -$1,540 | -$92,337 | -$87,541 | $80,749 | $24,914 |
| 2019 | +38% | $84,890 | $16,646 | $13,311 | $101,536 | $118,182 | $101,915 | $20,022 |
| 2020 | +48% | $253,831 | $26,568 | $18,361 | $280,399 | $306,968 | $116,072 | $16,952 |
| 2021 | +27% | $187,577 | $15,905 | $14,863 | $203,482 | $219,388 | $124,026 | $14,459 |
| 2022 | -34% | $0 | -$882 | -$8,102 | -$882 | -$1,764 | $0 | $33,550 |
| 2023 | +54% | $149,896 | $13,873 | $7,453 | $163,769 | $177,642 | $111,597 | $20,632 |
| 2024 | +25% | -$68,248 | $12,468 | $6,499 | -$55,780 | -$43,312 | $82,163 | $19,169 |
| 2025 | +20% | $173,584 | $7,752 | $557 | $181,336 | $189,088 | $127,485 | $33,043 |
| 2026 YTD | +11% | $144,027 | -$121 | -$1,780 | $143,906 | $143,786 | $125,525 | $15,088 |

**Takeaway:** add 1-2 recovery-rule put units per pyramid unit. Calmar rises from 0.43 to 0.47-0.50, profit rises by $9,831-$19,662 a year, and the shared account needs 19%-24% less capital than two separate ones. Going to about 4.75 units maximises Calmar (0.56), but needs $540,400 of peak capital per pyramid unit.

Files: [`results/combo_pyramid_mix.csv`](../results/combo_pyramid_mix.csv) (all mixes, 10% and 6% put margin), `combo_pyramid_market_state.csv`, `combo_pyramid_overlap.csv`, `combo_pyramid_by_year.csv`, and [`results/combo_pyramid_daily.csv`](../results/combo_pyramid_daily.csv) (daily P&L and notional of both strategies). Inputs: `data/external/nqpyramidingup/` (see its SOURCE.md). Code: `nqput/combo.py`.

### 10.1 Combined P&L, and how long it stays below an old high

One pyramid unit plus 1 or 2 put units (-5% hedge, recovery rule), in dollars, never reinvested, 20 Mar 2008 to 02 Nov 2026. "Below the old high" means the total P&L is under the highest total reached so far. The stretch ends on the day the P&L is back at that high.

![Combined P&L and time below the old high](figures/9_combined_pnl_drawdowns.png)

|  | Pyramid + weekly calls alone | Pyramid + 1 put unit | Pyramid + 2 put units | Puts alone (1 unit, recovery rule) |
|---|---|---|---|---|
| Total P&L | $1,406,471 | $1,589,527 | $1,772,582 | $183,056 |
| Profit per year | $75,535 | $85,366 | $95,197 | $9,831 |
| Worst drawdown | -$173,862 (May 2025) | -$181,396 (May 2025) | -$189,962 (Apr 2025) | -$24,193 (Jan 2016) |
| Calmar | 0.43 | 0.47 | 0.50 | 0.41 |
| Longest time below an old high | 3.6 years (Apr 2010 to Nov 2013, low -$118,977) | 3.5 years (Apr 2010 to Oct 2013, low -$129,593) | 2.5 years (Apr 2011 to Oct 2013, low -$84,054) | 11 months (Jul 2015 to Jun 2016, low -$24,193) |
| Second longest | 2.3 years (Jul 2015 to Oct 2017, low -$125,632) | 1.8 years (Aug 2018 to Jun 2020, low -$161,779) | 1.7 years (Aug 2018 to May 2020, low -$155,556) | 10 months (Jun 2008 to Apr 2009, low -$22,410) |
| Drawdowns deeper than $25k | 25 | 27 | 32 | 0 |
| ... back at the high within 3 months | 15 | 17 | 19 | 0 |
| ... back in 3 to 12 months | 6 | 6 | 9 | 0 |
| ... back after more than 12 months | 4 | 4 | 4 | 0 |
| Share of days below the old high | 92% | 93% | 92% | 72% |
| Share of days more than $50k below | 37% | 35% | 35% | 0% |
| Share of days more than $100k below | 18% | 19% | 20% | 0% |
| Whole calendar years below the old high | 2011, 2012, 2016, 2019, 2022 | 2011, 2012, 2019 | 2012, 2019 | none |
| Now (02 Nov 2026) | $36,199 below the 29 May 2026 high (5 months) | $41,680 below the 29 May 2026 high (5 months) | $47,162 below the 29 May 2026 high (5 months) | $6,596 below the 07 Oct 2026 high (26 days) |

**Every stretch of 6+ months or $50k+ below the old high, pyramid + 2 put units:**

| Old high | Low | Drawdown | Back at the old high | Time below the high | Falling | Climbing back |
|---|---|---|---|---|---|---|
| 16 May 2008 | 31 Mar 2009 | -$67,540 | 16 Apr 2009 | 11 months | 10 months | 16 days |
| 05 May 2009 | 13 May 2009 | -$111,444 | 01 Jun 2009 | 27 days | 8 days | 19 days |
| 22 Sep 2009 | 02 Oct 2009 | -$83,419 | 13 Oct 2009 | 21 days | 10 days | 11 days |
| 23 Apr 2010 | 01 Jul 2010 | -$144,761 | 20 Apr 2011 | 12 months | 2 months | 10 months |
| 29 Apr 2011 | 19 Dec 2011 | -$84,054 | 17 Oct 2013 | 2.5 years | 8 months | 1.8 years |
| 18 Sep 2014 | 15 Oct 2014 | -$139,396 | 03 Nov 2014 | 2 months | 27 days | 19 days |
| 20 Jul 2015 | 05 May 2016 | -$156,128 | 15 Dec 2016 | 1.4 years | 10 months | 7 months |
| 27 Dec 2016 | 30 Dec 2016 | -$25,293 | 13 Oct 2017 | 10 months | 3 days | 9 months |
| 18 Dec 2017 | 27 Jun 2018 | -$57,117 | 07 Aug 2018 | 8 months | 6 months | 41 days |
| 31 Aug 2018 | 24 Dec 2018 | -$155,556 | 11 May 2020 | 1.7 years | 4 months | 1.4 years |
| 10 Jun 2020 | 12 Jun 2020 | -$60,931 | 22 Jun 2020 | 12 days | 2 days | 10 days |
| 23 Jun 2020 | 26 Jun 2020 | -$57,008 | 01 Jul 2020 | 8 days | 3 days | 5 days |
| 02 Sep 2020 | 02 Nov 2020 | -$161,560 | 28 Dec 2020 | 4 months | 2 months | 2 months |
| 06 Sep 2021 | 04 Oct 2021 | -$122,453 | 29 Oct 2021 | 2 months | 28 days | 25 days |
| 27 Dec 2021 | 17 Jun 2022 | -$37,136 | 28 Jul 2022 | 7 months | 6 months | 41 days |
| 19 Sep 2022 | 02 Feb 2023 | -$15,080 | 31 Mar 2023 | 6 months | 4 months | 2 months |
| 14 Jun 2023 | 26 Jun 2023 | -$20,554 | 13 Dec 2023 | 6 months | 12 days | 6 months |
| 10 Jul 2024 | 10 Apr 2025 | -$189,962 | 08 Oct 2025 | 1.2 years | 9 months | 6 months |
| 29 May 2026 | 02 Nov 2026 | -$47,162 | not yet | 5 months so far | 5 months | at the low now |

<details><summary>The same list for the pyramid alone</summary>

| Old high | Low | Drawdown | Back at the old high | Time below the high | Falling | Climbing back |
|---|---|---|---|---|---|---|
| 16 May 2008 | 31 Mar 2009 | -$45,292 | 09 Apr 2009 | 11 months | 10 months | 9 days |
| 05 May 2009 | 13 May 2009 | -$108,930 | 01 Jun 2009 | 27 days | 8 days | 19 days |
| 22 Sep 2009 | 02 Oct 2009 | -$79,039 | 13 Oct 2009 | 21 days | 10 days | 11 days |
| 23 Apr 2010 | 04 Oct 2010 | -$118,977 | 14 Nov 2013 | 3.6 years | 5 months | 3.1 years |
| 18 Sep 2014 | 15 Oct 2014 | -$130,829 | 31 Oct 2014 | 43 days | 27 days | 16 days |
| 12 Nov 2014 | 08 Jul 2015 | -$52,850 | 20 Jul 2015 | 8 months | 8 months | 12 days |
| 20 Jul 2015 | 27 Jun 2016 | -$125,632 | 31 Oct 2017 | 2.3 years | 11 months | 1.3 years |
| 18 Dec 2017 | 03 Jul 2018 | -$39,637 | 27 Aug 2018 | 8 months | 6 months | 2 months |
| 31 Aug 2018 | 09 Oct 2019 | -$172,944 | 09 Jun 2020 | 1.8 years | 1.1 years | 8 months |
| 10 Jun 2020 | 12 Jun 2020 | -$60,913 | 22 Jun 2020 | 12 days | 2 days | 10 days |
| 23 Jun 2020 | 26 Jun 2020 | -$53,606 | 01 Jul 2020 | 8 days | 3 days | 5 days |
| 02 Sep 2020 | 02 Nov 2020 | -$167,832 | 29 Dec 2020 | 4 months | 2 months | 2 months |
| 06 Sep 2021 | 04 Oct 2021 | -$115,750 | 29 Oct 2021 | 2 months | 28 days | 25 days |
| 07 Dec 2021 | 28 Mar 2023 | -$10,064 | 31 Mar 2023 | 1.3 years | 1.3 years | 3 days |
| 14 Jun 2023 | 06 Dec 2023 | -$21,431 | 13 Dec 2023 | 6 months | 6 months | 7 days |
| 10 Jul 2024 | 23 May 2025 | -$173,862 | 08 Oct 2025 | 1.2 years | 10 months | 5 months |
| 29 May 2026 | 14 Oct 2026 | -$36,199 | not yet | 5 months so far | 5 months | 19 days so far |

</details>

* **The combined P&L is below its old high most of the time** (92% of days, the same as the pyramid alone at 92%). It makes new highs in short bursts during rallies, then gives part back. What matters is how deep and for how long.
* **The puts shorten the long dry spells.** Longest stretch: 2.5 years instead of 3.6 years; second longest 1.7 years instead of 2.3 years. Whole calendar years without getting back to the high: 2012, 2019 instead of 2011, 2012, 2016, 2019, 2022. The puts keep earning in sideways years, when the pyramid is stopped out or flat.
* **Plan for 1 to 2.5 years under water, 4 times in 19 years.** That many of the 32 drawdowns deeper than $25k took more than a year to win back. 19 were back within 3 months, including sharp drops of $100k+ (Sep 2014 -$139,396, Sep 2021 -$122,453, May 2009 -$111,444).
* **More dips, slightly deeper, but shorter dry spells:** worst -$189,962 vs -$173,862, and 32 dips deeper than $25k vs 25. Part of the higher count is long stretches splitting in two: the puts' income lifts the total back to its high in between (April 2011 splits the pyramid's 2010-13 stretch).
* **Now:** $47,162 below the 29 May 2026 high, 5 months into the stretch.

Files: [`results/combo_pyramid_drawdowns.csv`](../results/combo_pyramid_drawdowns.csv) (every stretch below the high, for all four lines), [`results/combo_pyramid_underwater.csv`](../results/combo_pyramid_underwater.csv) (the summary above).

## 11. Limitations

* Premiums are reconstructed from VXN/VIX, not traded quotes. Error is probably ±10% of premium, and larger before 2001 (VXN proxy) and before 1990 (VXO-based). NQ options did not exist before ~1999-2000; earlier years are a hypothetical on the index.
* Settlement uses the expiry-day close. Real quarterly NQ options settle to the Friday-morning SOQ, and early exercise of American-style quarterlies is ignored.
* The skew is a fixed parametric shape. In real crashes the skew and the term structure move, which matters for spread marks and hedge ratios (but not for expiry payoffs).
* Returns are excess of cash: collateral would also earn T-bill interest (~3% avg). Taxes are ignored.
* Margin is approximate. SPAN margin can jump in a crash, and that is exactly when the martingale needs more of it.

## 12. Reproduce

```bash
pip install -r requirements.txt
python run_backtest.py --refresh   # downloads data, ~30 s
```

Outputs: `results/*.csv` (grid of 200+ strategy variants, premium history, sensitivities), `reports/figures/*.png`, and this report.
