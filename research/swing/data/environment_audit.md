# Environment and data audit (Phase 1, 2026-11-28)

Raw outputs: `results/qc_audit_data_raw.txt` (runs audit_data_v1 and audit_data2_v1, both VALID).

## 1. Execution environment
| Item | Finding | Evidence |
|---|---|---|
| QuantConnect REST API | works (credentials from the environment; never printed) | deploy, compile, backtest and read calls succeed |
| Project | **SWING_RESEARCH = 40156751** (fixed in `tools/run_qc.sh`). Project 40156834 was created by mistake during audit 2 (the deploy script creates a new project when no ID is given); unused afterwards | deploy logs |
| Backtest nodes | **1 × B-MICRO** (1 CPU, 7.8 GB RAM). Runs are strictly sequential | `projects/nodes/read` |
| Research node | R-MICRO (2 GB), notebooks only; not drivable through the API | node listing |
| Local LEAN | not available (no Docker or LEAN CLI data) | container |
| Local market data | **none**. Earlier exported QC bar files are not in this clone, and QC flagged exports as a ToS violation | repo inventory, `brain/STATE.md` |
| Run time | a daily-data audit over 67 instruments with history requests took **18 s** of backtest time. Deploy + compile + queue + collect is about 1–2 min per run | audit 2 |
| **Output channel: runtime statistics** | **≤ ~50 custom statistics per backtest; each value truncated to 200 characters** (400 / 1,000 / 3,000-character probes all returned 200) | CAP probes |
| **Output channel: logs** | **10 KB per backtest and 10 KB total per day** (QC message on audit 1). Logs are a scarce resource: at most one log-heavy run per day | audit 1 log |
| Output channel: charts | custom-chart values are down-sampled to a single point in this setup. Not usable for bulk aggregates | `backtests/chart/read` |
| ObjectStore | unavailable from backtests (InvalidOperationException, Stage 4.6) | S46SHADOW |
| Projects | ≤ 50 new projects per day | earlier QC message |
| File size | project files ≤ 32k characters | earlier QC limits |

**Consequence (design decision D-4).**
- Each research batch is one QC backtest that loads data once and evaluates hundreds of configurations, vectorised.
- It emits compact aggregate metric tuples through about 48 runtime statistics (≈ 9.6 KB per run).
- Logs are reserved for one diagnostic run per day.
- Throughput target: about 300–450 configurations per run, so 10,000 configurations need about 25–35 runs. This is
  feasible because daily-data runs take minutes.

## 2. Data availability matrix (QC cloud, as audited)
"Hour / minute" = bar counts in probe windows: hour bars in March 2010 and March 2025; minute bars on 2018-03-06 and
2025-03-04.

| Class | Instruments audited | Daily coverage | Intraday | Volume | Quality flags |
|---|---|---|---|---|---|
| US ETFs / equities (AlgoSeek, adjusted) | SPY QQQ IWM DIA, 9 SPDR sectors, GLD SLV USO UNG TLT IEF SHY HYG LQD EEM EFA FXI, TQQQ SQQQ SPXL UVXY VXX, AAPL MSFT | from 1998 (SPY, DIA, AAPL, MSFT), 1998-12 (sectors), 2002–2007 (bond / commodity ETFs), 2010 (leveraged), 2011 / 2018 (UVXY / VXX); all to 2026-08-27 | hour and minute: 2008 → (leveraged ETFs from launch) | yes | 0 duplicates, max gap 4–7 days; UVXY: 15 % zero-volume days, 38 daily jumps > 25 % (reverse splits / volatility product) |
| US equity universe | Stage 1–2 audits: 6,700–10,700 securities a day 2006–2026, delisted names present (survivorship OK), point-in-time market cap; ETF/fund classification imported (Stage 2 option A) | 2006–2026 | minute available | yes | see `research/extreme_upside/stage1/2` reports |
| Index futures (continuous, back-adjusted ratio, open-interest roll) | ES NQ YM RTY | ES 1998, NQ 1999, YM 2007, RTY 2017-07 → 2026-08-27 | ES / NQ / YM hour and minute from ≤ 2008; RTY from 2017 | yes; zero-volume share on ES 19 %, NQ 15 % in early years | no jumps > 25 % |
| Metals | GC SI HG | GC **2012-11**, SI 2011-02, HG 2011-04 | from 2011–2012 | yes | SI 2 jumps > 25 % |
| Energy | CL NG | 2007 | hour and minute 2010 → | yes | CL 2 jumps > 25 % (2020 negative-price period, check rolls), NG 1 |
| Rates | ZN ZB | 2007 | 2010 → | yes | clean |
| FX futures | 6E 6J | 2007 | 2010 → | yes (22 % zero-volume days early) | clean |
| Grains | ZC ZS ZW | 2007 | 2010 → | yes | clean |
| Spot FX (OANDA, quote bars) | EURUSD GBPUSD USDJPY AUDUSD USDCAD USDCHF NZDUSD EURJPY EURGBP **USDCZK** | 2002 (USDCZK 2004-10) → 2026-08-27 | hour and minute 2010 → | **no volume** | clean; quote data → bid / ask spreads measurable |
| Crypto spot | BTCUSD (Coinbase 2015-01), ETHUSD (2016-06), SOLUSD (2021-06); BTCUSDT / ETHUSDT (Binance 2018-05) | to 2026-08-28 (7 days a week) | hour 2025 OK; minute Coinbase 2018 OK, Binance from about 2019+ | yes | ETH 9 jumps > 25 % |
| Crypto perpetuals (Binance) | BTCUSDT-PERP (2019-10), ETHUSDT-PERP (2019-11) | to 2026-08-28 | hour / minute 2025 OK | yes | **funding (MarginInterestRate) available from 2019-09 / 2019-11** |
| Indices | SPX (1998), VIX (2003-07) | → 2026-08-27 | hour and minute | no volume | VIX 59 daily moves > 25 % (genuine) |

**Not audited yet / known gaps.**
- Point-in-time index constituents for ETFs.
- Equity borrow rates: no QC dataset in use. Short-side equity costs will be labelled assumptions with sensitivity.
- Futures contract-level bid/ask history.
- Sector classifications.
- Macro and rates data (Treasury yields need a dataset subscription; an alternative proxy is the ZN / ZB / SHY / IEF
  prices).

## 3. Contamination record (§7.6)
| Data | Previously examined | Last date examined | Status for this project |
|---|---|---|---|
| NQ, ES, YM, RTY, GC, CL, ZN intraday | owner's prop research (`brain/`), 2010–2026 | 2026-08 | partially contaminated (different questions; the holdout 2024–2026 is labelled "historical replication") |
| US equities daily (20 % sample) | extreme-upside Stages 1–4.6, 2006–2026 | 2026-08-27 | partially contaminated |
| ETFs daily / intraday, spot FX, crypto, grains, metals swing behaviour | not studied in this repository | — | treated as clean (caveat recorded) |
