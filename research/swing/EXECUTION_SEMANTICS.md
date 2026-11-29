# Execution architecture and semantics (owner clarification 2026-11-29)

## 1. Where computation runs
| Category | Where | Data | Counts as experiment / evidence? |
|---|---|---|---|
| A. Empirical research experiments (screen, validation, effective trials, finalist selection, holdout) | **QuantConnect cloud** (LEAN Python algorithms in project 40156751) | QC historical market data (history requests inside the algorithm) | **Yes**: the only category recorded in `registry/experiments.csv` |
| B. Execution reconciliation (REC*) | QuantConnect / LEAN, with **real LEAN orders** | QC historical data | No: a test of execution semantics |
| C. Infrastructure tests (data audit, PARITY) | QuantConnect | QC metadata / deterministic synthetic input | No |
| D. Local tests (`tests/*.py`) | local container | **synthetic data only** | **Never**: engine correctness only |

- **Category A in practice.** Every security-level historical calculation behind every reported strategy number was
  executed inside QC on QC data, and only aggregates left QC. This is verified by `tools/counters.py`: all 12,837
  COMPLETED configurations trace to 55 VALID QC run parts with matching configuration hashes.
- **Category D in practice.** The local machine holds no market data and wrote no experiment row.
- **Commitment.** All future security-level historical experiments will also run in QC / LEAN. The local engine is
  used only for synthetic, unit, look-ahead and infrastructure tests. Synthetic results are never reported as strategy
  performance.

## 2. How a QC experiment is computed
- **Pipeline.** The research batches are LEAN algorithms. They load QC history and evaluate many configurations with a
  vectorised daily simulator (`qc/sw_lib.simulate`), whose code runs inside the QC algorithm.
- **Why vectorised.** This is a design choice forced by E-1..E-3 (one backtest node, about 50 output statistics per
  run, no exports). Running 12,837 separate LEAN order-level backtests would take about 12,837 node-runs, and their
  results could not be exported for joint statistics.
- **What it does not use.** The simulator does **not** use LEAN's order, fill, fee or slippage models. Its semantics
  were therefore reconciled against real LEAN orders (section 4).

## 3. Engine vs LEAN: execution semantics
| Aspect | SWING engine (in QC) | LEAN order-level (REC tests) | Effect measured |
|---|---|---|---|
| Decision time | Close of bar t, using bars ≤ t | Same: online recomputation each day from data up to t | **0 target mismatches** online vs offline in all 8 cases (look-ahead check on real data) |
| Equity fills | Next open | `market_on_open_order`, filled at next open | Identical (REC1, 3, 4, 8: correlation ≥ 0.999) |
| Crypto fills | Next daily open (00:00 UTC) | Market order at bar end (24/7: close ≈ next open) | Correlation 0.991; Sharpe equal (REC6) |
| Futures | Back-adjusted (ratio) continuous series; roll cost approximated as rolls/yr × 2 × per-side cost per day held | Mapped front contract, explicit roll trades on symbol-change events, market orders | **Engine more optimistic:** Sharpe 0.95 vs LEAN 0.82; return +26 % of the LEAN return (REC7). Futures had no class-3 survivor, so no conclusion depends on this; it is a caveat on futures screen results |
| Stop entries | Bar t+1 must trade through the level; fill at max(open, level) | `stop_market_order` valid one day, then cancelled | Identical (REC4: correlation 1.000) |
| Protective stops | Intraday at min(open, level); same-bar entry + stop counted as stopped | `stop_market_order` for the target quantity | Correlation 0.954, Sharpe 0.70 vs 0.69; isolated days differ in order sequencing (REC5) |
| Position size | Constant notional fraction of a fixed base for the life of a trade (daily return on that notional) | Fixed share count (weight drifts with price); integer shares / contracts; crypto fractional | Long holds diverge: TSMOM annual return 10.9 % engine vs 13.0 % LEAN; Sharpe 0.99 vs 0.96 (REC2) |
| Compounding | None (additive daily streams) | None in REC (constant base sizing) | – |
| Fees | Per-side bp × notional (`costs.md`) | Custom LEAN fee model with the same bp × fill value | Fees agree within 1–3 % (REC1–6) |
| Slippage | Included in the per-side cost; no separate model | `ConstantSlippageModel(0)` | – |
| Short borrow | 0.5 %/yr charged (assumption) | No borrow fee in LEAN | Engine cost higher (REC8: 0.084 vs 0.069 over 10 yrs) |
| Futures roll cost | Approximated (see above) | Actual roll trades with fees | Engine roll cost 0.011 vs LEAN 0.003 per base (REC7) |
| Perpetual funding | Daily sum of QC MarginInterestRate × held notional | Not reconciled (no LEAN perpetual case) | Open item |
| Margin / leverage | Not modelled (weights ≤ 2× notional; 3× for volatility-managed) | Leverage 10 set to avoid buying-power artefacts | – |
| Indicator initialisation | pandas rolling / ewm with min_periods; trades only after 252 bars per instrument | Same code online | Identical (0 mismatches) |
| Timestamps | Trading date = stamp date (or end-stamp − 1 s at midnight); hourly runs in UTC with daily cut-offs FUT/FX 22:00, CRY 24:00 | LEAN bar end times | Same convention used online and offline |
| Dividends / splits | QC adjusted prices (total return) | LEAN default ADJUSTED normalisation | Consistent |
| Portfolio aggregation | Equal-risk average of instrument streams over the active instruments | Not reconciled at portfolio level (single-instrument cases) | Open item |

## 4. Evidence files
- `results/reconciliation.txt`: REC1–REC8 raw statistics (LEAN vs engine Sharpe, annual return, daily-stream
  correlation, mean and maximum differences, orders vs entries, fees, online / offline mismatches).
- `results/parity_PARITY1.txt`: identical deterministic synthetic input run locally and in QC. 150 / 150
  configuration records are identical, and stream checksums agree to 13 significant digits, despite different library
  versions (QC numpy 1.26.4 / pandas 2.3.3; local numpy 2.4.6 / pandas 3.1.1).
- `results/counters.txt`: separate counters for categories A–D.

## 5. Consequences for reported results
- **Equity, ETF and crypto daily results** reproduce under LEAN orders within small tolerances. Differences are
  driven by weight drift on long holds, and the engine is slightly conservative for longs in rising markets.
- **Futures results are optimistic** relative to LEAN contract-level execution (REC7). Any futures candidate in future
  sessions must be confirmed with an order-level LEAN backtest before it can move above class 3.
- **Promotion rule from now on.** Any candidate proposed for class ≥ 4 or for prospective tracking gets a
  per-candidate LEAN order-level backtest (`qc/sw_recon_main.py`) on its universe. The order-level result, not the
  vectorised one, is the number of record.

## 6. Order-level LEAN backtests of the 6 PP-1 finalists (`results/reconciliation_finalists.txt`)
**Method**
- Each finalist was traded on its full universe with real LEAN orders, 2003–2026 for ETFs and 2016–2026 for crypto.
- Signals were recomputed online each day from the trailing 900 bars.
- Runs over the free-tier cap of 10,000 orders per backtest were split into segments and combined exactly from
  sufficient statistics.
- Holdout was already used by PP-1, so this is execution confirmation, not a new test.

| Finalist | DISC Sharpe LEAN / engine | VAL LEAN / engine | HOLD LEAN / engine | Correlation (min over windows) | Online-vs-offline mismatches |
|---|---|---|---|---|---|
| H024 CRY momentum | 2.13 / 2.28 | 1.06 / 0.96 | 0.75 / 0.68 | 0.978 | 0 / 8,927 |
| H064 CRY close-location persistence | 1.75 / 1.85 | 0.91 / 0.93 | 0.60 / 0.57 | 0.931 | 0 / 8,927 |
| H029 CRY range-expansion continuation | 1.29 / 1.32 | 0.74 / 0.72 | −0.08 / −0.07 | 0.973 | 0 / 8,927 |
| H041 ETF weekly trend + RSI2 pullback | 0.87 / 0.89 | 0.11 / 0.13 | 1.66 / 1.67 | 0.994 | 0 / 141,126 |
| H028 ETF volatility-managed TSMOM (8 segments; 5 % rebalance band in LEAN) | 0.98 / 0.99 | 0.49 / 0.49 | 1.36 / 1.32 | 0.997 | 0 / 141,126 |
| H046 ETF turn-of-month (3 segments) | 0.42 / 0.44 | 0.49 / 0.48 | 0.09 / 0.07 | 0.997 | 0 / 141,126 |

**Conclusion.** For the finalists, the vectorised in-QC engine and LEAN order-level execution agree within about 0.1
Sharpe in every window. The PP-1 conclusions (class 3; holdout mostly beta) do not change.

## 7. Operational incidents (disclosed)
- **Module upload lists** were hard-coded. When the engine gained a new module (`sw_m15`), two runs (RECF4 and B012
  attempt 1) failed at import. They are INVALID, produced no metrics and were re-run. All runners now upload every
  `qc/sw_*.py` module (glob).
- **QC free-tier cap of 10,000 orders per backtest.** RECF5 (whole period) hit it and LEAN stopped it in 2021. The
  collector had marked the run VALID, so it now flags order-cap stops. The case was re-run in 3 segments.
- **Interpretation of `history()`:** it returns nothing after the algorithm's current time (see the holdout re-run
  note in `registry/portfolio_protocol.md`).

## 8. U-EQ order-level confirmation and the EQ price-gap defect
**Order-level LEAN runs for H033 EQ (RECEQ1b–4b)**
- Setup: 2-year segments under the order cap, point-in-time top-500 universe, about 1,000–1,130 stocks per segment.
- Online vs offline targets: 0 mismatches over 1,056,941 stock-days.

| Window | Sharpe LEAN | Sharpe engine | Correlation |
|---|---|---|---|
| VAL 2018–23 | 0.71 | 0.74 | 0.998 |
| HOLD 2024–26 | 0.64 | 0.60 | 0.996 |

RECEQ1 (first attempt) recorded no comparison because of a code defect, so it is INVALID.

**Defect found by these runs**
- The screen / validation EQ engine had reported VAL 1.48 for the same configuration. Cause: price gaps after
  universe removal (`registry/ID_MAPPING.md`, "Correction: U-EQ engine price gaps").
- Fixed by loading complete histories. B012 / F003 / HOLDEQ1 are superseded by B012E / F003R / HOLDEQ2.
- **Lesson:** the order-level LEAN confirmation is not a formality. It caught a data-handling defect that the
  vectorised parity and look-ahead tests could not see, because those tests use the same, gap-affected input.

## 9. Market-neutral portfolio-size defect (found 2026-11-29, engine SWE-1.2)
**Defect.** `sw_xs._nq` sized each leg as q × (number of instruments ever in the panel), not as q × the instruments
that can be ranked that day. Affected hypotheses: H076–H079 (B014, B015), H082 XS (B017), H083 / H084 (B018, B019).
- U-EQ: the panel holds ~2,100 stocks over 2005–2017, but only ~500 are members on any day.
  - q = 0.2 gave 418 names per side, more than half the members, so these configurations **never traded**:
    29 configurations had 0 trades.
  - q = 0.1 gave 209 names per side, i.e. ~42 % of the members per side, not the registered 10 %.
- U-FUT / U-ETF: q was taken from the full 15 / 25 instruments while fewer existed. Cross-sectional FUT portfolios
  therefore stayed flat until enough instruments had data (~2008), which interacts with the AP-1c years problem.

**How it was found.** The B019 EQ configurations with q = 0.2 reported 0 trades.

**Fix (fixed before any corrected number was seen).**
- n per side = max(1, round(q × rankable instruments that day)).
- Days with fewer than 6 rankable instruments (`MN_MIN`) stay flat.
- Days where 2n exceeds the rankable count stay flat.

**Re-evaluation.** Same configuration hashes (no new trials). B014E3, B015E3, B017E3, B018E3 and B019E3 supersede
B014, B015, B017, B018 and B019 in the screen.
- AP-1c results (PYA1) remain valid for the configurations that do not use `xs_ls`: H023, H028, H029, H061, H072.
- For H076 / H083 the corrected re-evaluation decides; the PYA1 active-year ratios are superseded.
