# AP-1: standard acceptance protocol (pre-registered 2026-11-28, before any strategy result)

It applies to every hypothesis unless the hypothesis row names a different protocol.

## Windows
| Window | Futures / ETFs / FX / equities | Crypto spot | Crypto perpetuals |
|---|---|---|---|
| DISC (discovery / development) | data start .. 2017-12-31 | 2015-01-01 .. 2020-12-31 | 2019-10-01 .. 2021-12-31 |
| VAL (internal validation) | 2018-01-01 .. 2023-12-31 | 2021-01-01 .. 2023-12-31 | 2022-01-01 .. 2023-12-31 |
| HOLD (final holdout) | 2024-01-01 .. 2026-08-27 | 2024-01-01 .. 2026-08-28 | same |

- Embargo: no position opened in the last H sessions of a window may be scored in the next one.
  Implementation: trades are attributed to the window of their entry, and windows are separated by ≥ max-horizon
  sessions; each window starts flat.
- HOLD is computed only for frozen candidates (`registry/frozen/`); the engine masks it otherwise.

## Primary metric
Annualised **net Sharpe ratio of the daily strategy return stream** (flat days included, base costs), equal risk per
instrument (volatility-scaled positions, 20-day trailing volatility, 1 % daily target per instrument, capped at 2×
notional).

**Secondary metrics:** CAGR, volatility, max drawdown, trades, hit rate, average net per trade, exposure, skew, profit
factor, worst month.

## Gate S: screen (DISC, base costs). All of:
- net Sharpe ≥ 0.50;
- ≥ 100 trades over the instrument set;
- positive net return in ≥ 55 % of DISC calendar years;
- net Sharpe at 2× costs > 0;
- **plateau:** the median net Sharpe of the configuration's parameter neighbours (±1 grid step in each parameter)
  ≥ 0.30.

At most 3 configurations per hypothesis advance (highest DISC net Sharpe among plateau-qualified ones). Their
specifications are frozen in `registry/frozen/` before VAL is computed.

## Gate V: validation (VAL, frozen specification). All of:
- net Sharpe ≥ 0.40 at base costs, and > 0 at 2× costs;
- **Deflated Sharpe Ratio ≥ 0.95**, with trials = the effective number of trials of the whole program so far
  (clustered by hypothesis; raw count also reported) and VAL-window skew / kurtosis;
- **PBO ≤ 0.30** by CSCV on the hypothesis' DISC + VAL configuration-return matrix (16 blocks);
- positive net return in ≥ 4 of 6 VAL years;
- no instrument contributes > 50 % of VAL net P&L;
- the result does not disappear when the best instrument is removed (net Sharpe > 0).

## Gate H: holdout (once per frozen candidate)
- net Sharpe > 0 at base costs;
- reported alongside the VAL Sharpe;
- no re-optimisation after HOLD. Any change → new version; HOLD is marked contaminated for it.

## Classes (§26)
| Result | Class |
|---|---|
| fails S | 1 (rejected); 2 (exploratory) if net Sharpe ≥ 0.3 with a notable mechanism |
| passes S, fails V | 2 or 3 (3 if ≥ 4 of 6 V criteria pass) |
| passes V | 4 (historically validated), pending skeptical review |
| passes V and H | 4 with holdout support (still not prospective) |
| 5 / 6 | require prospective data after 2026-08-27 |

## Multiple testing (§7.7)
- Every executed configuration is counted.
- Effective trials are estimated by clustering configuration return streams (correlation > 0.7 = same cluster) inside
  QC, reported per hypothesis and program-wide.
- BH-FDR at q = 0.10 is applied to Gate-V p-values across candidates (block-bootstrap p-values, block = 20 sessions).

## Amendment AP-1a (2026-11-28 ~23:55 UTC)

**Timing.** Written after the B001 run finished but BEFORE any B001 metric was opened. The trigger was the synthetic null
test of the cross-sectional module (tests/test_xs.py). On driftless-noise data with a small positive drift, long-only
rules on 25 independent instruments reached portfolio Sharpe 0.7–0.9 purely from diversified drift (buy-and-hold of
the same panel ≈ 0.78).

**Rule.** Every configuration is also measured against the **equal-risk buy-and-hold benchmark of its universe**: the
same weighting, permanently long, same costs. The engine (SWE-1.1) reports the **appraisal ratio**: the annualised
intercept of the daily net stream regressed on the benchmark stream, divided by the residual volatility.

**Gate S additionally requires an appraisal ratio ≥ 0.30.** The benchmark Sharpe per universe and window is reported
next to every result. Short and market-neutral configurations are subject to the same rule.

**B001 under SWE-1.0.** It is kept as a record. Its configurations are re-evaluated under SWE-1.1 with identical
signals. This adds no new configurations to the trial count: the same configuration hashes are evaluated once more,
with an extra statistic.

## Amendment AP-1c (2026-11-29, registered BEFORE any active-year statistic was computed)
**Defect.** The gate-S years criterion ("positive net return in ≥ 55 % of DISC calendar years") divides by *all* DISC
calendar years, including years in which a configuration cannot trade because its instruments have no data yet.
- U-FUT: QC continuous futures start ES 1998 and NQ 1999, but YM / CL / NG / ZN / ZB / 6E / 6J / grains start in 2007,
  SI / HG in 2011, GC 2012-11 and RTY 2017-07 (data/environment_audit.md).
- A cross-sectional construction that needs ≥ 2·n_q instruments is therefore flat for 1999–2007. Its years ratio is
  capped at about 10/19 = 0.53 < 0.55, whatever its returns.
- Found on 2026-11-29 while reading B018 (H083 U-FUT: DISC Sharpe 0.45–0.74, years 0.32–0.53).

**Rule.**
- The years criterion is evaluated over **active years**: calendar years with at least one exposed day.
- A positive year requires a position, so positive years are a subset of active years and the new ratio is
  ≥ the old one. The amendment can therefore only change a FAIL into a PASS. It cannot remove an earlier pass.
- **Uniform application.** It applies to every configuration of the program, past and future, that meets all other
  gate-S criteria and fails only the years criterion.
  - At registration these are 14 non-EQ configurations: H083 FUT ×4, H029 ETF ×3, H023 FUT ×2, H028 FX −1,
    H061 CRY, H072 CRY, H061 FX, H076 FUT.
  - EQ configurations from B019 are added by the same rule when that batch is ingested.
- **Execution.** They are re-evaluated in QC (mode PYA: same windows, data ends and engine as SCREEN, plus the
  active-year ratio). The original screen statistics must be reproduced exactly; if not, the run is invalid.
- **Safeguards.** Every candidate that passes only through AP-1c is labelled "AP-1c" in all reports.
- Gate V is unchanged. The DSR uses the program's effective number of trials, so the amendment adds no free pass at
  the binding gate.
- **Max-3 rule.** It still applies per registry hypothesis, counted over all frozen sets.
  - H023 / H029 / H028 / H061 / H072 / H076 already used frozen slots in F001–F004.
  - A hypothesis whose 3 slots are used gets no new candidates from AP-1c.

## Audit outcome: AP-1c REJECTED, replaced by AP-1d (2026-11-29, post-result amendment, labelled as such)
- Audit: `results/AP1C_AUDIT.md`. QC evidence: runs PYA1, YRS1b and YRS2a–YRS5.
- **AP-1c is rejected.** Its exposure-based denominator rewards strategies that are flat by choice: in the
  stratified sample, corr(uplift, choice-inactive years) = 0.72 versus corr(uplift, data-inactive years) = 0.18.
  AP-1c confers no status. Its PYA1 results stay in the record.
- **AP-1d** (signal-independent data eligibility) replaces it.
  - The gate-S years criterion is evaluated over **eligible years**: calendar years of the DISC window with ≥ 126
    days on which the configuration has at least `m_required` tradable instruments (`sw_run.m_required`: 6 for
    market-neutral `xs_ls`, 2 × top for top-n rankings, else 1).
  - A tradable instrument has a bar and ≥ 252 bars of history.
  - At least **8 eligible years** are required. The 55 % threshold is unchanged.
- **Application.** AP-1d is applied uniformly. It can only turn a FAIL into a PASS for configurations that fail on
  years alone.
  - The original AP-1 `pass` is never changed. AP-1d lives in the column `pass_ap1d`, and promoted candidates carry
    the tag `AP-1d` in every record.
- **Gate V** is unchanged. N_eff and the DSR benchmark are unaffected because no configurations are added.
