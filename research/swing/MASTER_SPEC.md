# MASTER_SPEC: binding rules (condensed from Master Research Directive v2.0)

The full directive is the owner's message of 2026-11-28 ("MASTER RESEARCH DIRECTIVE — AUTONOMOUS MULTI-ASSET
SYSTEMATIC SWING TRADING RESEARCH …"). This file condenses its binding parts and adds project-specific decisions (D-n).
Section numbers refer to the directive.

## Purpose (§0, §2)
- Find out whether several genuinely distinct systematic swing strategies (long and short, multi-asset, multi-timeframe)
  combine into a robust, net-of-cost, tradable portfolio.
- A negative or inconclusive answer is acceptable. A misleading one is not.

## Evidence vocabulary (§3.1)
Hypothesis → preliminary observation → exploratory finding → validated finding → independently replicated →
prospective evidence → trading-ready. These terms are never interchanged.

## Immutability (§3.4, §7)
- Every hypothesis is pre-registered (`registry/hypotheses.csv`) before validation outcomes are seen.
- Every executed configuration gets an experiment_id and a configuration hash (`registry/experiments.csv`).
  - Statuses: PLANNED / QUEUED / RUNNING / COMPLETED / FAILED / REJECTED / BLOCKED / DEFERRED.
  - Only COMPLETED counts.
- Any change to entry, exit, parameters, universe, timeframe, horizon, sizing, filters, costs, timing or data creates a
  new version. Originals are never overwritten.
- Multiple-testing accounting covers the whole search: FDR / FWER, deflated and probabilistic Sharpe, PBO / CSCV,
  dependence-aware bootstraps. Raw and effective trial counts are both reported.

## Data separation (§7.5, §7.6). Project decision D-1
| Stage | Window | Use |
|---|---|---|
| A / B: discovery and development | data start .. **2017-12-31** | free exploration, parameter grids |
| C: internal validation | **2018-01-01 .. 2023-12-31** | walk-forward, purged, embargo ≥ max holding horizon (≥ 60 calendar days for 40-session holds) |
| D: final historical holdout | **2024-01-01 .. 2026-08-27** (QC data end) | touched only for frozen candidates; any change after inspection marks it contaminated |
| E: prospective | data after 2026-08-27 | as QC extends; frozen specs only |

- **Contamination record (D-2).** The owner's earlier projects inspected these markets:
  - NQ, ES, YM, RTY, GC, CL, ZN intraday 2010–2026 (prop-trading research in `brain/`);
  - US equities daily 2006–2026 (extreme-upside study).

  For those instruments the 2024–2026 holdout is **partially contaminated** (inspected for different questions).
  Results there are labelled "historical replication", not untouched data. ETFs, forex and crypto swing behaviour were
  not studied before; their holdout is treated as clean, with this caveat recorded.

## Look-ahead (§14)
- **Daily signals** use completed bars; earliest fill = next session open (or a later intraday price).
- **Higher-timeframe bars** are used only after they close.
- Automated perturbation tests (future data changed → past signals unchanged) are mandatory for the engine.

## Costs (§16). Project decision D-3
- Scenarios: optimistic / base / conservative (+ severe), per asset class, plus 1× / 1.5× / 2× / 3× multipliers.
- No zero-cost or mid-price fills.
- Short-side costs: borrow for equities; funding for perpetuals (QC data where available, else a labelled assumption
  with sensitivity); roll costs for futures.

## Diversification (§19)
- Daily strategy return streams include flat days.
- Correlation, drawdown overlap, tail co-occurrence, marginal contribution and ablation are all computed.
- Because of the export rule, these are computed inside QC; only aggregates leave it.

## Classification (§26)
Class 0 invalid · 1 rejected · 2 exploratory · 3 promising · 4 historically validated · 5 prospectively supported ·
6 paper-trading ready. **No class authorises live trading.**

## Anti-cheating (§24)
- No fake counts, selective reporting, hidden exclusions, post-result universe changes, hidden tuning, metric
  switching, favourable execution, fabricated robustness, misleading diversification, premature completion, silent
  substitutions, fabricated sources, fabricated continuation or misleading language.

## Environment constraints (Phase 1 findings; details in `data/environment_audit.md`)
- **E-1: QC data export prohibited.** Security-level data cannot leave QC. Every backtest prints aggregate metrics only
  (runtime statistics and logs).
- **E-2: one backtest node** (B-MICRO, 1 CPU, 7.8 GB). Runs are sequential, so research throughput depends on
  evaluating many configurations per run, vectorised inside QC.
- **E-3:** files ≤ 32k characters; QC caps on runtime statistics and log volume per run (measured in Phase 1);
  ObjectStore unavailable in backtests; at most 50 new projects per day.

## Execution requirement (owner clarification 2026-11-29). Binding
- **E-4.** All historical market-data experiments, security-level calculations, strategy backtests and performance
  evaluations run inside QuantConnect / LEAN.
- The local NumPy / pandas code is used only for synthetic-data, unit, look-ahead, mathematical and infrastructure
  tests. Local or synthetic results are never counted as experiments or reported as strategy performance.
- **Separate counters:** `tools/counters.py` → `results/counters.txt`, with category A (empirical QC experiments), B
  (LEAN reconciliation), C (QC infrastructure tests) and D (local tests).
- **Parity:** identical deterministic inputs must give identical outputs locally and in QC (`tools/parity_check.py`).
- **Semantics:** differences between the vectorised in-QC engine and LEAN order-level execution are documented in
  `EXECUTION_SEMANTICS.md`.
- **Promotion rule:** a candidate proposed for class ≥ 4 or for prospective tracking needs a LEAN order-level backtest
  (`qc/sw_recon_main.py` / `sw_recon_multi.py`), and that result is the number of record.
- **Scope:** the original research scope is not reduced for implementation convenience. The open scope gaps
  (single-stock universe, 15-minute bars, FX carry) stay on the plan.
