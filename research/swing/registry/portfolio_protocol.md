# PP-1: finalist selection, portfolio construction and the one-shot holdout

Pre-registered 2026-11-29 ~00:35 UTC.

**What had been seen when this was written.** The F001 validation results. The B004+ screens and the F002 validation
had not been seen. HOLD (2024-01-01 .. 2026-08-27/28) had never been loaded by any SWING run.

## 1. Finalists
1. **Pool.** All validated candidates (F001 + F002) with class ≥ 3 after gate V.
   - This pool is VAL-informed by construction. The holdout below is therefore the only clean test of the portfolio.
2. **One per (registry hypothesis, universe).** Overlay variants (H061 / H072) count as their base hypothesis. Within
   a group, keep the candidate with the highest **DISC** net Sharpe, not the highest VAL Sharpe.
3. **Correlation pruning.**
   - Go through the remaining candidates in descending DISC net Sharpe.
   - Drop a candidate if the correlation of its daily net stream with any already-kept candidate exceeds 0.60, using
     DISC+VAL days on which both exist.
4. **Cap.** At most 12 finalists. If more remain, keep the 12 highest DISC Sharpe.

The finalist list and its hash are written to `registry/frozen/FINAL.json` and committed BEFORE the holdout run.

## 2. Portfolios (weights from DISC data only)
- **P1 equal risk:** each finalist's daily stream is scaled by 1 / (its DISC volatility).
- **P2 shrunk minimum variance:** weights ∝ Σ⁻¹·1 with Σ = 0.5 · DISC covariance + 0.5 · diag(DISC variances).
  Negative weights are set to 0, then the weights are renormalised.
- **Common rules.** Streams with no DISC history (for example perpetuals) take the median scale of the others. Daily
  streams include flat days. Costs are base C1; 2× costs are reported as well.

## 3. Reported per window: DISC, VAL (labelled "VAL-informed") and HOLD
- Net Sharpe at 1× and 2× costs, CAGR, volatility, maximum drawdown, worst month.
- Average and maximum pairwise correlation; drawdown-overlap share (days on which ≥ 2 finalists are in a > 5 %
  drawdown); diversification ratio.
- Leave-one-out ablation: the change in portfolio Sharpe when each finalist is removed.
- Each finalist's own net Sharpe at 1× and 2× costs.

## 4. Holdout decision (gate H, AP-1)
- **Run once.** The holdout run executes once for the frozen finalists and portfolios. No change is permitted after
  it; any later change creates a new version whose holdout is marked contaminated.
- **Portfolio acceptance on HOLD (P1 is primary):** net Sharpe > 0 at base costs AND > 0 at 2× costs.
- **Finalists:**
  - finalists with class 4 (passed V) and HOLD net Sharpe > 0 → "class 4 with holdout support";
  - class-3 finalists stay class 3, with the holdout result recorded.
- **Contamination labels (D-2):**
  - index futures (ES NQ YM RTY), GC, CL, ZN and US equities: "historical replication";
  - ETFs, FX and crypto: "clean holdout" (with the caveat on record).
- **No live use.** Classes 5–6 need prospective data after 2026-08-27, which QC does not yet have. No class
  authorises live trading.

## Execution note (2026-11-29, written before the re-run)
- **Defect in the first holdout run (FINAL_PORT, `results/portfolio_FINAL_PORT.txt`).** It loaded history at the
  algorithm's first data step (2026-07-01). QC `history()` returns nothing after the algorithm's current time, so
  HOLD ended at **2026-07-01** instead of the data end (2026-08-27).
- **Re-run.** FINAL_PORT2 re-runs the SAME frozen finalists and weights rule (FINAL.json sha unchanged) with history
  loaded at the end of the run. It adds diagnostics only:
  - buy-and-hold Sharpe per universe;
  - finalists' appraisal ratios;
  - the P1 appraisal vs its benchmark mix;
  - a TAIL window (2026-07-02 .. 2026-08-27) that the first run never saw.
- **Reporting.** Both runs are reported. The gate-H decision uses the full intended window (FINAL_PORT2 HOLD). No
  specification, finalist or weight changes.

## PP-1b: one-shot holdout for F003 candidate 0 (written 2026-11-29 before any EQ holdout data was loaded)
- **Candidate.** Registry H033 (code H032) on U-EQ: `{"h": "H032", "u": "EQ", "dir": 1, "v": 0.6, "H": 10}`, frozen in
  F003 (commit 93454f9). Validation: Sharpe 1.48, 6/6 years, appraisal 1.06, PBO 0.21; fails only DSR (0.18).
- **Status of the data.** No SWING EQ run has ever loaded 2024-01-01 .. 2026-08-27. However, the period was seen for
  the ETF / crypto finalists (PP-1), and US equities are partially contaminated (D-2). The result is therefore
  labelled **"historical replication", not a clean holdout**.
- **Rule (AP-1 gate H).** HOLD net Sharpe > 0 at base costs; also reported at 2× costs, with the appraisal ratio vs the
  EQ equal-risk buy-and-hold. Because the candidate failed gate V, its class stays 3 whatever the outcome. The result
  is informational, and **no change is permitted after the run**.
- **Engine.** `qc/sw_eq_main.py`, MODE "HOLDEQ": the universe is collected 2005-01-01 .. 2026-08-27; metrics are
  reported per window (DISC, VAL, HOLD).
