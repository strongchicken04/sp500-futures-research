# Implementation label vs registry ID (correction record, 2026-11-29)

## What happened
- **Defect.** During the B004+ preparation, a registry cross-check found that the engine's hypothesis labels from
  H027 onwards were shifted by one against `registry/hypotheses.csv`. The registry contains "H027 currency
  cross-sectional momentum", which the code skipped, so code H027 = registry H028, and so on.
- **Effect.** Each code function implements the mechanism, universe and parameter grid of the registry row it maps
  to; every grid was checked against the registry row. So no computation is wrong: only labels in intermediate
  outputs. Batch files and configuration hashes keep the code labels, because batches are immutable.
- **Fix.** All reports from now on use registry IDs through `tools/id_map.py`.
- **Earlier outputs regenerated** with registry IDs: `results/validation_F001.txt`, `negative_results.md` and
  STATUS.md. Earlier commits contain the code labels.
- **Not implemented** (registry terms): H027 currency XS momentum, H042 and H043 (hourly multi-timeframe), H052 FX
  carry (BLOCKED), H058 (hourly volatility transition).

## Mapping
| code | registry | code | registry |
|---|---|---|---|
| H001–H026 | same | H043 | H044 |
| H027 | H028 | H044 | H045 |
| H028 | H029 | H045 | H046 |
| H029 | H030 | H046 | H047 |
| H030 | H031 | H047 | H048 |
| H031 | H032 | H048 | H049 |
| H032 | H033 | H049 | H050 |
| H033 | H034 | H050 | H051 |
| H034 | H035 | H052 | H053 |
| H035 | H036 | H053 | H054 |
| H036 | H037 | H054 | H055 |
| H037 | H038 | H056, H057, H059, H060 | same |
| H038 | H039 | H061–H071 | same |
| H039 | H040 | | |
| H040 | H041 | | |

H061 is the stop overlay; its base hypothesis is shown in brackets as a registry ID, e.g. H061[H041].

## New code labels (2026-11-29)
Registry hypotheses that were skipped get code labels with an R prefix, so that they cannot collide with the shifted
H labels:

| code | registry |
|---|---|
| R027 | H027 currency cross-sectional momentum |
| R042 | H042 daily trend + 4h breakout |
| R043 | H043 4h structure + 1h confirmation |
| R058 | H058 cross-timeframe volatility transition |

## Correction: hourly-configuration windows (2026-11-29)
**Defect.** B011 (R042, R043, R058) counted instruments as active from their daily warm-up, although hourly data
starts in 2010 (crypto 2015). The years before the hourly data therefore entered the DISC stream as flat days.

**Fix.** Before any B011 metric was opened, the engine was changed: an instrument is active for hourly configurations
only from its first hourly bar. B011 is re-evaluated as B011E (same configurations and hashes). The B011 results are
kept as a record and superseded.

## Correction: U-EQ engine price gaps (2026-11-29, found by the order-level LEAN confirmation)
**Defect**
- `qc/sw_eq_main.py` (B012 screen, F003 validation, PP-1b holdout HOLDEQ1) collected daily bars only while a stock
  was a universe member.
- When a stock left the universe while an engine position was open, its prices stopped and resumed only on
  re-entry. The engine then carried the position across the gap in a single bar, which produced artificial extreme
  daily returns (F003 candidate kurtosis 59).

**How it was found**
- The LEAN order-level runs (RECEQ1b–4b) keep data for held stocks, so they have continuous prices. They gave a VAL
  Sharpe of 0.74 for the same configuration (LEAN 0.71), against 1.48 in F003.

**Fix**
- At the end of each EQ run, every stock that was ever seen gets its COMPLETE daily history. Entries remain gated by
  membership; exits see continuous prices.

**Status of the affected results**
- B012, F003 and HOLDEQ1 are SUPERSEDED but kept as records.
- B012 is re-evaluated as B012E (same configurations and hashes). F003's frozen candidates are re-run on VAL (F003R),
  and the PP-1b candidate on HOLD (HOLDEQ2).
- **The EQ holdout has now been looked at twice** (HOLDEQ1 under the defect, HOLDEQ2 corrected), so it is labelled
  contaminated for EQ. Classes cannot rise on it.
- Any configuration that passes gate S only under B012E becomes a new frozen set (F004) before its validation.
- **Second step (gap guard).** After the complete-history fix, 165 of 2,734 stocks still could not be completed, and
  two F003 candidates still showed extreme kurtosis (212). `sw_lib.simulate` therefore received a general gap guard:
  a gap of more than 10 calendar days between bars is treated as a missing bar, so the position is closed at cost
  and no return is accrued across the gap.
  - The data audit shows no such gaps in any futures / ETF / FX / crypto instrument (g10 = 0 for all 67), so earlier
    non-EQ results are unaffected. PARITY2 re-checks parity.
  - EQ is re-evaluated again: B012E2 (screen), F003R2 (F003 candidates on VAL), F004 validation and HOLDEQ3 (EQ
    holdout, contaminated label).

## Correction: market-neutral leg size (2026-11-29, SWE-1.2)
- H076–H079, H082 (XS), H083 and H084 configurations were evaluated with legs sized on the full panel count, not
  the per-day rankable count (EXECUTION_SEMANTICS.md §9).
- Results from B014, B015, B017, B018 and B019 are superseded by their E3 re-evaluations (same hashes).
- B020 (H085–H087) is run only with the fixed engine.
