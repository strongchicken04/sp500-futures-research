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
