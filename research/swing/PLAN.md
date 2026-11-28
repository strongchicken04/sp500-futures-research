# SWING research plan (living document; changes are logged at the bottom)

## Phases (directive §30)
| Phase | Content | Status |
|---|---|---|
| 1 | Environment and data audit, project skeleton, registry, checkpoint | done (checkpoint 001) |
| 2 | Literature database, hypothesis generation, pre-registration of batches | in progress: 24 sources verified; hypotheses next |
| 3 | Core engine inside QC: data loader (per class), feature library, signal timing, cost models, execution / position accounting, metrics, compact output encoder, look-ahead perturbation tests, registry writer | next |
| 4 | Broad exploration across families A–M, long and short, classes, timeframes, horizons, on Discovery (to 2017-12-31) | |
| 5 | Structured expansion of promising and under-explored families, regime conditioning, cross-asset | |
| 6 | Candidate validation: frozen specs on Validation 2018–2023 (walk-forward), DSR / PSR / PBO / FDR, stability, costs, skeptical review; Holdout 2024–2026-08 once | |
| 7 | Portfolio construction from validated or challenger streams (correlations, drawdown overlap, marginal contribution, ablation) inside QC | |
| 8 | Final audit and report; continuation package | |

## Engine design (decision D-4, driven by environment constraints E-1..E-3)
- **One QC backtest = one batch** = one universe / timeframe × many configurations.
  - Data loaded once with history requests.
  - Features computed vectorised in numpy.
  - Positions by rule: signal at bar close, fill at the next bar open (or a later bar), never at the signal bar's close.
  - Daily mark-to-market P&L per instrument; costs per class and scenario; aggregation to a daily strategy return
    stream (flat days included).
- **Per configuration, the run emits compact metrics** for Discovery and Validation windows separately: annualised
  return, volatility, Sharpe, trades, hit rate, average net per trade, max drawdown, exposure, skew.
  - The Holdout window is masked by default. The flag HOLDOUT=1 is allowed only for frozen candidates listed in
    `registry/frozen/`.
- **Registry:** `tools/registry.py` appends one row per executed configuration (deterministic config hash). Status
  is COMPLETED only after the QC result is collected and parsed.

## Allocation and anti-anchoring rules (§13.3, §23)
- **Phase 4 budget:** at least 10 families, each ≥ 5 % of runs. 20 % of runs are reserved for independent / novel
  hypotheses not derived from leaders.
- Any extra budget for a family is recorded with its reason in this file.

## Change log
- 2026-11-28: plan created (checkpoint 001).
