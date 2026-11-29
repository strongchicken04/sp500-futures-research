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
