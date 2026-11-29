# Known limitations and blockers (living)
1. **No QC data export (ToS).** All strategy computation runs inside QC. Correlation and portfolio analysis must also
   run inside QC; only aggregate statistics leave it.
2. **Output bandwidth per backtest is about 10 KB** (≈ 50 runtime statistics × 200 characters); logs 10 KB per day.
   This limits how many configurations a run can report. Compact encoding is required (registry rows are rebuilt
   locally from encoded metrics).
3. **Single backtest node** → sequential runs; no parallel cloud batch.
4. **No equity borrow-rate data** in use. Short equity / ETF costs are labelled assumptions (e.g. 0.5 % / 3 % / 10 %
   p.a. scenarios); hard-to-borrow constraints are not observable.
5. **Continuous futures:** QC back-adjusted (ratio) series. Roll costs must be added explicitly (one extra
   round-trip per roll, approximated from the open-interest roll calendar).
6. **Spot FX:** QC OANDA quote bars (bid / ask available) but no volume → volume families do not apply to FX.
   Rollover / financing is not in the data (labelled assumption).
7. **Crypto spot:** Coinbase / Binance; exchange-specific; 24/7 sessions (daily bars at 00:00 UTC).
8. **No local LEAN or market data** → no fast local iteration; unit tests use synthetic data.
9. **Partially contaminated holdout** for NQ / ES / YM / RTY / GC / CL / ZN and US equities (earlier projects).
10. **Encoded statistics are rejected by QC** ("statistics must be human readable"). Records are therefore plain
    comma-separated numbers: about 7–8 configurations per statistic and ≤ 280 configurations per run.
11. **FX daily bars (OANDA)** include Sunday sessions (≈ 313 bars a year). Indicators count these short sessions as
    bars, and annualisation uses the observed bar count.
12. **Timestamp conventions.**
    - Daily bars: SPY times are not at midnight, so the trading date = the stamp date.
    - Crypto daily bars are stamped at their end (midnight UTC) and shifted to the start date.
    - Hourly runs use the UTC algorithm time zone. A daily bar is treated as known only at conservative cut-offs:
      FUT / FX 22:00 UTC, crypto 24:00 UTC.
    - These cut-offs are assumptions. The hourly look-ahead test perturbs data relative to the same cut-offs, so it
      cannot detect a cut-off that is too early.
13. **Perpetual funding** = QC MarginInterestRate summed per UTC day and charged on each bar's held notional (longs
    pay positive funding). Intraday funding timing within the day is ignored.
14. **Single-stock universe (EQ) DEFERRED.** Point-in-time universe selection inside a history-only batch engine is not
    built. Hypotheses that listed EQ were run on the ETF / futures / crypto universes only.
15. **DSR definition choices.** V[SR] = variance of per-period DISC Sharpe across all screened configurations; trials
    = program-wide effective count (greedy correlation clustering > 0.7 within hypothesis × universe × direction
    groups). These were fixed before the F001 VAL metrics were opened. Sensitivities (universe V[SR], N = number of
    candidates) are reported and are non-binding.
16. **Hypothesis-label correction.** Code labels from H027 on were shifted by one against the registry
    (`registry/ID_MAPPING.md`). Computations were unaffected; reports translate to registry IDs.
17. **Drawdown-overlap diagnostic** in the portfolio report uses standardised streams (1 % daily volatility) and a 5 %
    threshold. It is a relative diagnostic, not a P&L drawdown.
18. **QC data ends 2026-08-27/28.** No prospective (post-holdout) data exists yet, so classes 5–6 are unreachable in
    this session.
