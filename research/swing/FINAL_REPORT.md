# SWING: multi-asset systematic swing research. Final report, session 1 (2026-11-28/29)

**Scope.** Research and simulation only. No live orders, no broker connection, no money moved.

**Data hygiene.** All computation ran inside QuantConnect. Only aggregate statistics left QC; there were no data
exports.

**Evidence vocabulary (§3.1).** Nothing in this report is "trading-ready". The best evidence level reached is
*exploratory / promising (class 3) with holdout information*.

## 1. Answer in one paragraph
- **Search.** 72 pre-registered hypotheses were tested across 13 families and 5 universes (futures, ETFs, spot FX,
  crypto spot, crypto perpetuals), long and short, from hourly to weekly bars, as **12,837 configurations** (all
  COMPLETED). The effective number of independent trials is ≈ 3,051.
- **Screen.** 693 configurations passed the DISC screen (≤ 2017; crypto ≤ 2020).
- **Validation.** 93 frozen candidates were validated on 2018–2023 (crypto 2021–2023). **None passed the
  pre-registered validation gate.** The deflated Sharpe ratio is the binding criterion: best 0.22 against a 0.95
  requirement.
- **Holdout.** A pre-registered portfolio of 6 decorrelated class-3 finalists was evaluated once on the untouched
  holdout (2024-01 .. 2026-08). P1 (equal risk) earned a **net Sharpe of 1.13 (0.87 at 2× costs), maximum drawdown
  4.6 %**, so it passes gate H. But its **appraisal ratio vs an equal-risk buy-and-hold mix of the same universes is
  only 0.06** (the benchmark mix earned Sharpe 1.34 over the same period). The holdout result is mostly market
  exposure, not demonstrated skill.
- **Overall.** No validated, diversified, alpha-generating swing portfolio was found. The evidence is a set of
  promising but statistically unproven trend-type rules (crypto and ETFs, long side), plus a strong set of negative
  results.

## 2. What was executed
| Item | Count |
|---|---|
| Hypotheses registered (`registry/hypotheses.csv`) | 72 (60 initial + 12 in Phase 5) |
| Hypotheses with executed configurations | 71 (H052 FX carry BLOCKED: no rate data) |
| Configurations COMPLETED | **12,837** (0 failed; 60 with zero trades, Sharpe undefined) |
| Of which exit-stop overlays (H061 fixed ATR stop, H072 trailing ATR stop on every event hypothesis) | 9,736 (76 %) |
| Effective trials (correlation > 0.7 clustering of DISC streams, summed over groups) | 3,051 (FUT 390, ETF 332, FX 278, CRY 165, PERP 28 at universe level) |
| QC backtests | 69, of which 68 usable; B001 run 1 produced no metrics because QC rejected its statistics (audit 2, screen and re-evaluation 56, validation 3, NEFF 5, SELECT 1, holdout 2) |
| Families (§5 A–M) | all 13 + overlay family |
| Universes | FUT 16, ETF 25, FX 9, CRY 3, PERP 2 (single-stock universe DEFERRED) |
| Directions | long 7,414 · short 5,423 |
| Timeframes | daily 12,651 · weekly + daily 81 · hourly / 4h → daily 105 (15-minute bars not tested) |
| Holding horizons | 1 – 40 sessions plus signal-driven |

**On the 10,000 target.** It was reached mainly through the two pre-registered exit-overlay hypotheses. They are
genuine, distinct exit designs (L21: stops help only under conditional persistence), but they are *variants* of
existing entries. The effective trial count (3,051) is the honest measure of search breadth.

## 3. Discovery screen (DISC, gate S of AP-1 + AP-1a)
- **Pass rate.** 693 / 12,837 (5.4 %). On synthetic random walks the same engine passes the Sharpe criterion for
  1.4–1.7 % of configurations.
- **By universe (configurations / pass):** CRY 1,874 / 398 · ETF 4,279 / 213 · FX 2,386 / 55 · FUT 4,236 / 20 ·
  PERP 62 / 7.
- **By direction:** long 667 passes, short 26. Short-side rules almost never survive.
  - The best shorts were FX range-expansion fades (registry H029, FX, Sharpe 0.75–0.77).
  - Futures overall: only 20 passes.
- **Benchmark context (AP-1a, equal-risk buy-and-hold in DISC):** ETF 0.60, FUT 0.00, FX 0.19, CRY 1.76, PERP 2.1.
  A long-only rule had to beat these through the appraisal criterion.

## 4. Validation (VAL 2018–2023; crypto 2021–2023; perpetuals 2022–2023)
| Frozen set | Candidates | Gate V pass | Class 4 | Class 3 | Class 2 | Program trials used for DSR |
|---|---|---|---|---|---|---|
| F001 (commit 0f06a2d) | 72 | 0 | 0 | 33 | 39 | N_eff 935 |
| F002 (commit 8ac0d75) | 21 | 0 | 0 | 11 | 10 | N_eff 3,051 |

**Strongest VAL performers** (all long, all class 3; `results/validation_F00*.txt`):

| Registry | Universe | Mechanism | VAL Sharpe (1× / 3× costs) | Years + | Appraisal vs BH | PSR(0) | DSR | PBO |
|---|---|---|---|---|---|---|---|---|
| H066 | CRY | multi-horizon trend agreement (10/60/250) | 1.67 / 1.45 | 3/3 | 1.48 | 1.00 | 0.20 | 0.83 |
| H004 | CRY | ADX-confirmed trend | 1.52 / 1.33 | 2/3 | 1.31 | 1.00 | 0.22 | 0.13 |
| H024 | CRY | 1–4-week momentum | 1.44 / 1.13 | 2/3 | 1.23 | 0.99 | 0.19 | 0.62 |
| H042 | CRY | daily trend + 4h breakout | 1.42 / 0.79 | 2/3 | 1.18 | 1.00 | 0.08 | 0.38 |
| H006 | CRY | higher-high / higher-low persistence | 1.31 / 0.79 | 2/3 | 1.04 | 0.99 | 0.13 | 0.18 |
| H018 | ETF | Keltner breakout | 0.52 / 0.41 | 4/6 | 0.28 | – | 0.01 | 0.02 |
| H003 / H023 / H028 | ETF | trend, cross-sectional momentum, volatility-managed TSMOM | 0.48 | 4–5/6 | 0.13–0.20 | – | ≈ 0 | 0.27–0.51 |

- **Single-test vs program-level significance.** PSR(0) ≈ 1 shows that many results would look significant as single
  tests. The DSR, which accounts for 935–3,051 effective trials, removes that significance.
- **Sensitivity (non-binding).** DSR stays ≤ 0.21 even with N = 72 (the VAL candidates only) or with
  universe-specific V[SR].

## 5. Portfolio and holdout (PP-1, `registry/portfolio_protocol.md`, `results/portfolio_FINAL_PORT2.txt`)
- **Finalists.**
  - Pool: 25 candidates (class 3, one per hypothesis × universe, chosen by DISC Sharpe).
  - Correlation pruning (> 0.60 on DISC+VAL) left 6, frozen in commit 433bff6 before the holdout:
    - crypto: H024 momentum, H064 close-location persistence, H029 range-expansion continuation;
    - ETF: H041 weekly trend + daily RSI2 pullback, H028 volatility-managed TSMOM, H046 turn-of-month.
- **Holdout runs.**
  - Run 1 was truncated at 2026-07-01, because QC `history()` stops at the algorithm time.
  - The technical re-run used identical finalists and weights; its execution note was committed before the run.

| Window | P1 S (1× / 2×) | P2 S (1× / 2×) | P1 max DD | Benchmark mix S | P1 appraisal | Average pairwise correlation |
|---|---|---|---|---|---|---|
| DISC | 1.31 / 1.17 | 1.38 / 1.26 | 4.2 % | 0.98 | 0.89 | 0.21 |
| VAL (VAL-informed selection) | 1.00 / 0.78 | 1.26 / 1.02 | 6.1 % | 0.74 | 0.68 | 0.23 |
| **HOLD 2024-01 .. 2026-08** | **1.13 / 0.87** | 0.72 / 0.42 | 4.6 % | 1.34 | **0.06** | 0.27 |

**HOLD per finalist**

| Finalist | Sharpe (1× / 2×) | Appraisal vs own-universe BH |
|---|---|---|
| H024 CRY | 0.65 / 0.43 | 0.42 |
| H064 CRY | 0.57 / 0.35 | 0.38 |
| H029 CRY | −0.07 / −0.30 | −0.33 |
| **H041 ETF** | **2.03 / 1.79** | **1.08** |
| H028 ETF | 1.56 / 1.50 | −0.18 |
| H046 ETF | 0.11 / −0.06 | −1.09 |

Benchmark buy-and-hold Sharpe in HOLD: ETF 1.84, CRY 0.51.

**Gate H (as pre-registered):** P1 passes (S > 0 at 1× and 2×).

**Skeptical review (§23):**
1. HOLD was a strong equity bull market. Equal-risk buy-and-hold of the same universes beat P1 (1.34 vs 1.13), and
   P1's alpha against that mix is ~0.
2. Only one finalist, H041, shows positive alpha in HOLD (appraisal 1.08). It is one rule out of 12,837
   configurations, and in VAL it was weak (Sharpe 0.15, appraisal −0.20).
3. Crypto finalists shrank from VAL (≈ 1.0–1.2) to HOLD (≈ 0.6) and depend on 2–3 highly correlated instruments.
4. The holdout drawdown overlap was high (0.77 on the standardised diagnostic), so diversification is weaker than the
   correlation of 0.27 suggests.
5. **Classification: every finalist stays class 3.** None passed gate V, so "class 4 with holdout support" is not
   available. Class 5–6 requires prospective data after 2026-08-27, which does not exist yet.

## 6. Robust negative results (`negative_results.md`)
- **ETF short-horizon mean reversion** (RSI2, Bollinger, pullback-in-trend, stretch, weekly trend + RSI2) is
  DISC-strong (0.6–0.9) and collapses in VAL (≤ 0.18, several negative). The edge did not persist after 2017.
- **Short side:** almost no rule survives costs and the screen in any universe. Crypto shorts on perpetuals fail even
  after funding income.
- **Futures:** 20 of 4,236 configurations passed the screen; none reached class 3.
- **Volume, price-action, failed-breakout, cross-asset and regime families:** 2–9 screen passes each, with no
  validated survivor.
- **Exit overlays** (H061 / H072): they do not rescue failing entries. Top overlay candidates validated at
  0.5–0.9 VAL Sharpe, below their bases.
- **Hourly multi-timeframe** (H042, H043, H058): positive only on crypto. Futures and FX are negative.

## 7. Process integrity (anti-cheating §24)
**Pre-registration and freezing**
- Hypotheses, the acceptance protocol (AP-1), its amendment (AP-1a, written before any metric was opened), the
  portfolio protocol (PP-1) and every batch were committed before their results. F001, F002 and FINAL were frozen
  before their evaluation runs. Commit hashes are in STATUS.md and the git log.

**Data separation**
- Screening runs never loaded validation or holdout data: history was truncated at the DISC end.
- Holdout data was loaded only by the two portfolio runs.

**Corrections disclosed**
1. QC rejected encoded statistics (B001 run 1).
2. Hypothesis labels were shifted by one from H027 on (`registry/ID_MAPPING.md`); computations were unaffected.
3. Hourly configurations had pre-2010 flat days; fixed before their metrics were opened (B011E).
4. A draft F002 ignored the max-3-per-hypothesis rule; it was discarded before it was committed or run.
5. Holdout run 1 was truncated by the QC history-time limit; a re-run was done with identical specifications.

**Reproducibility**
- B001 re-evaluated under engine SWE-1.1 reproduced SWE-1.0 exactly (0 differences over 572 configurations).
- Look-ahead perturbation tests found 0 violations: locally on all hypotheses, and inside QC on real data, one per
  hypothesis × direction × universe.

## 8. Limitations (`limitations.md`, 18 items)
Key ones:
- Equity borrow and FX financing costs are assumptions.
- The single-stock universe was not built.
- 15-minute bars were not tested.
- The crypto VAL window is short (3 years; perpetuals 2 years).
- The partially contaminated holdout for index futures and US equities is moot here: no futures finalist reached the
  holdout.
- Perpetual funding is aggregated per day.
- Hourly daily-close cut-offs are assumptions.

## 9. Continuation package
- **Resume:** `checkpoints/CHECKPOINT_003.md`.
- **Most useful next steps:**
  1. Prospective shadow tracking of the 6 finalists and of H041 / H066 once QC data extends beyond 2026-08-27.
     Frozen specifications are in `registry/frozen/FINAL.json` and `F00*.json`. This is the only route to class 5.
  2. A beta-neutral test of H041 and the crypto trend rules, i.e. trading the excess over the universe benchmark, to
     separate skill from exposure.
  3. A single-stock universe with point-in-time selection (needed for the cross-sectional reversal and volume
     families).
  4. FX carry, if a rates dataset becomes available (H052).
- **Owner reminder:** no class authorises live trading.

---
# Addendum (2026-11-29, after the owner's QC-execution clarification)

## A1. Execution architecture safeguards (`EXECUTION_SEMANTICS.md`, `results/counters.txt`)
**Where the experiments ran**
- All empirical experiments ran in QuantConnect on QC data: 12,985 configurations, all COMPLETED, all traced to VALID
  QC runs with matching configuration hashes.
- Local code was used only for synthetic, unit, look-ahead and infrastructure tests, and nothing local is counted as
  an experiment.

**Separate counters (QC runs)**

| Category | Runs |
|---|---|
| A. Empirical | screen 57, validation 4, effective-trial (NEFF) 5, finalist selection 1, holdout 3 |
| B. LEAN reconciliation | 23 |
| C. Infrastructure | 3 |
| Invalid / no metrics | 4 |
| D. Local test suites (synthetic only) | 5 |

**Parity.** Identical deterministic synthetic input, locally vs in QC: 150 / 150 configuration records identical,
and stream checksums equal to 13 significant digits (`results/parity_PARITY1.txt`).

**LEAN order-level reconciliation**
- 8 single-instrument cases with real LEAN orders: market-on-open, stop entries, protective stops, futures rolls,
  shorts.
  - Equity, ETF and crypto agree within 0.03 Sharpe (correlation 0.95–1.00).
  - **Futures are optimistic in the engine:** 0.95 vs LEAN 0.82.
- All 6 PP-1 finalists were re-run order-level on their full universes. They agree within about 0.1 Sharpe in every
  window. Online vs offline targets show 0 mismatches over about 400k instrument-days.
- **Effect on conclusions:** none (`results/reconciliation*.txt`).

## A2. Scope gaps closed (all in QC)
**Single-stock universe U-EQ**
- Built with LEAN universe selection: monthly point-in-time top 500 by dollar volume, price ≥ $5, delisted names
  included. 2,114 stocks in DISC; 2,968 for 2005–2026.
- 116 configurations of the registered EQ hypotheses.

**Correction (disclosed in `registry/ID_MAPPING.md`, `EXECUTION_SEMANTICS.md` §8)**
- The first EQ engine collected prices only while a stock was a universe member. Open positions therefore jumped
  data gaps after removal.
- The defect was found by the order-level LEAN confirmation (LEAN VAL Sharpe 0.71 vs 1.48 in the EQ engine).
- Fix: complete histories plus a general simulator guard for gaps > 10 days (no such gaps exist in the
  futures / ETF / FX / crypto data). The B012 / F003 / HOLDEQ1 numbers are superseded.

**Corrected results**
- Screen (B012E2): 20 EQ gate-S passes, all long.
- **Registry H033 (volume dry-up pullback in uptrend):**
  - DISC 0.77 (not 1.49); VAL 0.70, 0.35 at 3× costs, 5/6 years positive; appraisal 0.45; DSR 0.00; PBO 0.39.
  - Order-level LEAN on VAL 2018–23: Sharpe 0.71 vs engine 0.74 (correlation 0.998).
  - EQ holdout (contaminated: looked at under the defect first): Sharpe 0.50 (0.32 at 2× costs), **appraisal −0.34**
    against EQ buy-and-hold Sharpe 1.18.
  - Class 3, no alpha out of sample.
- **F004** (candidates new under the corrected screen: Lehmann reversal ×3, H034 ×1): 0 / 4 pass gate V. VAL Sharpe
  −0.00 … 0.29.

**15-minute timeframe**
- 401,090 regular-session 15-minute bars built in QC from minute data (ES NQ GC CL ZN SPY QQQ IWM, 2010–2017).
- 3 new pre-registered hypotheses (H073 opening-range swing breakout, H074 VWAP reclaim, H075 late-day momentum held
  overnight), 32 configurations.
- **0 gate-S passes:** the best is H074 long, Sharpe 0.58, failing appraisal and plateau.

## A3. Updated totals
| Item | Value |
|---|---|
| Registered hypotheses | 75; 74 executed (H052 FX carry still BLOCKED, no rates data) |
| Configurations completed | 12,985; effective trials ≈ 3,199 |
| Gate S | 713 pass |
| Validated candidates | 100 (F001–F004; F003 re-run as F003R2); **gate V pass 0** |
| Timeframes covered | 15-minute, hourly / 4h, daily, weekly |
| Universes | futures, ETFs, spot FX, crypto spot, perpetuals, single stocks |
| QC runs (`results/counters.txt`) | A empirical: screen 59, validation 7, NEFF 5, selection 1, holdout 5 |
| | B LEAN reconciliation: 27 |
| | C infrastructure: 4 |
| | invalid / no metrics: 5 |

**Conclusion unchanged.** No strategy passes the pre-registered validation gate. The best out-of-sample performers
are long-side trend / pullback rules whose holdout results are explained mostly by market exposure in 2024–26.
Nothing is trading-ready, and no class authorises live trading.

## A4. Open items
1. **Effective trials for the 148 EQ / 15-minute configurations** were added at raw count (conservative).
2. **Prospective tracking** of the frozen finalists needs QC data after 2026-08-27.
3. **H052 FX carry** needs a rates dataset.
4. **Order-level confirmation of H033 EQ:** done (RECEQ1b–4b). The rule does not qualify for prospective tracking
   anyway (no out-of-sample alpha).

## A5. Continued research after the progress audit (2026-11-29)
**Market-neutral / combined long-short constructions (H076–H080)**
- New constructions of existing mechanisms: 130 configurations on ETF / futures / FX / single stocks.
- **0 gate-S passes.**
  - Best: cross-sectional momentum, futures 0.53 / FX 0.54; ETF residual momentum 0.43.
  - On single stocks: market-neutral momentum 0.15, residual momentum 0.07, 52-week-high ranking −0.09.
  - The classic combined long/short TSMOM on 15 futures earns only 0.21 net in 1999–2017.
- This supports the main conclusion: the long-only survivors' performance was largely market exposure.

**Perpetual trend family (H081, both directions, actual funding)**
- 98 configurations. Shorts are all negative in DISC (2020–21).
- 3 long gate-S passes (F005), all failing validation in 2022–23 (VAL Sharpe −0.09 … 0.53, 1/2 years).

**Totals**
- 13,213 configurations; 80 of 81 registered hypotheses have executed configurations (H052 blocked).
- 103 validated candidates; **0 pass gate V**.

## Addendum A6 (2026-11-29): carry, low-risk, seasonality, fundamentals, a sizing defect and the AP-1c audit

All runs in QC project 40156751. Detailed files:
- `results/REPORT_H082_H084_AP1c.md` (interim report);
- `results/AP1C_AUDIT.md` (audit);
- `results/validation_F006.txt`;
- `EXECUTION_SEMANTICS.md` §9 (sizing defect).

**New hypotheses (pre-registered before any run).** Gate-S passes as registered (AP-1):

| Hypothesis | Mechanism | Universe | Configs | Best DISC net Sharpe | Gate S (AP-1) |
|---|---|---|---|---|---|
| H082 futures carry (TS / XS) | M25 | FUT | 8 | XS 0.54 | 0 |
| H083 market-neutral low risk (vol / beta) | M26 | FUT / ETF / EQ | 24 | FUT 0.66, EQ 0.47, ETF 0.40 | 0 |
| H084 calendar-month seasonality | M27 | FUT / ETF / EQ | 18 | FUT 0.17; EQ −0.19 … −0.92 | 0 |
| H085 value (EY / BP / combo) | M28 | EQ | 6 | −0.07 | 0 |
| H086 profitability (GP/A, ROE) | M29 | EQ | 4 | ROE q 0.1: 0.52 (plateau 0.29) | 0 |
| H087 value + momentum | C01 | EQ | 2 | 0.25 | 0 |

**Defect found and fixed (engine SWE-1.2).**
- Market-neutral legs were sized on the full panel count instead of the instruments that could be ranked that day.
  As a result, 29 EQ configurations never traded.
- B014, B015, B017, B018 and B019 were re-evaluated with the same hashes (E3).
- No conclusion changed: no affected configuration passes gate S.

**AP-1c audit.**
- AP-1c (years criterion over exposed years) is **rejected**: it rewards strategies that are flat by choice.
- It is replaced by **AP-1d**: signal-independent data eligibility, at least 8 eligible years, a post-result
  amendment labelled as such.
- AP-1d admits 5 configurations. 4 were frozen (F006, max-3 rule): H083 FUT ×3 and H023 FUT ×1.

**Validation F006** (VAL 2018–2023, unchanged gate V, N_eff 3,129 including H076–H087):

| Candidate | VAL Sharpe | 2× costs | Years + | Appraisal | Class |
|---|---|---|---|---|---|
| H023 FUT top 5, k 120 | 0.19 | 0.14 | 3/6 | −0.06 | 2 |
| H083 FUT vol 60, q 0.33 | −0.29 | −0.33 | 3/6 | −0.14 | 2 |
| H083 FUT vol 250, q 0.33 | −0.23 | −0.26 | 3/6 | −0.10 | 2 |
| H083 FUT beta 60, q 0.33 | −0.40 | −0.44 | 2/6 | −0.25 | 2 |

- Descriptive VAL years for H083 FUT (QC YRSV1): 2021 −6 to −8 %, **2022 −9.5 to −11.1 %**.
- The DISC edge (best year 2008) was the long-bond / short-commodity regime. It reversed in the 2021–22 bond
  sell-off.

**Totals**
- 13,275 configurations; 87 registered hypotheses (H052 blocked); 29 mechanisms plus constructions C01 and X01.
- 107 validated candidates; **0 pass gate V**. Nothing is tradable.

## Addendum A7 (2026-11-29): variance-risk-premium timing (H089); pre-FOMC drift (H088) blocked

**H088 pre-FOMC drift (M30): BLOCKED.**
- The official FOMC calendar (www.federalreserve.gov) is not reachable from this environment's network allowlist.
- The dates were deliberately not reconstructed from memory. No configuration was run.

**H089 variance-risk-premium timing (M31; B021, 36 configurations).**
- Signal: VIX² minus 21-day realised variance of the index, percentile-ranked over 750 days.
- Gate S (AP-1, no amendment): **4 passes**, all on the long side.
  - FUT: p 0.5, H 60: S 0.63, appraisal 0.66; p 0.5, H 5: S 0.59.
  - ETF: p 0.7, H 20: S 0.57; p 0.7, H 5: S 0.53.
- The short-side control is negative throughout (S −0.23 … −0.75), consistent with the mechanism.
- **Validation F007** (VAL 2018–2023, N_eff 3,129 + 36 conservatively): **0/3 pass gate V**.
  - VAL Sharpe 0.30 / 0.22 / 0.13; appraisal −0.00 / −0.30 / −0.09; DSR 0.00.
  - In VAL the timing adds no alpha over holding the index: what remains is beta.

**Totals**
- 13,311 configurations; 89 registered hypotheses (H052 and H088 blocked); 31 mechanisms.
- 110 validated candidates; **0 pass gate V**.

## Addendum A8 (2026-11-29): FX trading-session seasonality (H090, hourly)
- **Mechanism.** M32, after Breedon–Ranaldo 2013: short a pair while its base currency's home session is open, long
  while the quote currency's is open.
- **Setup.** Fixed UTC windows; OANDA hourly bars 2010–2017; B022, 6 configurations.
- **Result: 0/6.**
  - Hypothesised sign: DISC net Sharpe −3.05 … −3.84.
  - Mirror control: −1.42 … −1.81.
  - With equal costs, the gross effect of the hypothesised sign is negative: (net₊ − net₋)/2 < 0. The published
    pattern did not hold in 2010–2017 on these data.
  - 2–4 transactions per day make every variant strongly negative after costs.
- **Totals.** 13,317 configurations; 90 registered hypotheses (2 blocked); 32 mechanisms; 110 validated; **0 pass
  gate V**.

## Addendum A9 (2026-11-29): index-hedged time-series momentum (H091, hedged short side)
- **Construction.** C01 on M01. Each instrument trades its own k-day trend sign. Every open position is hedged by an
  equal-risk opposite position in the index instrument (SPY / ES). B023, 16 configurations.
- **Result: 0/16 pass gate S.**
  - Best: FUT short-hedged (short trend, long ES), DISC net Sharpe 0.29 / 0.40 / 0.43 / 0.45 (k 20 / 60 / 120 / 250),
    appraisal up to 0.45. Below the 0.50 threshold.
  - The equal-risk hedge is not beta-neutral, so part of this is long-ES drift.
  - FUT long-hedged: −0.25 … −0.44. ETF both sides: −0.04 … −0.26.
- **Conclusion.** Hedging the market drift does not reveal a usable short-side trend edge in these universes.
- **Totals.** 13,333 configurations; 91 registered hypotheses (2 blocked); 32 mechanisms plus constructions; 110
  validated; **0 pass gate V**.
