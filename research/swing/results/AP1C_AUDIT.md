# Independent methodological audit of amendment AP-1c (2026-11-29)

## Evidence

**QC runs.** All runs are in project 40156751 and are recorded in `results/qc_validate_raw.txt`.
- PYA1: AP-1c re-evaluation, 14/14 configurations exactly reproduced.
- YRS1b: per-year detail.
- YRS2a / YRS2b / YRS3 / YRS4 / YRS5: stratified sample.
- All runs are VALID, and their sha matches the config list.

**Engine.** SWE-1.2, snapshot sha1 in `registry/batches/YRS_engine_sha1.txt`.

**Sample.** Seed 20261129, stored in `registry/batches/AP1C_audit.json`. 294 configurations in total:
- 14 affected configurations;
- 40 each from FUT, ETF, FX, CRY and PERP;
- 30 HR (hourly module), 20 M15 and 30 EQ.

**Local evidence (synthetic, category D, rule mechanics only).** `tests/test_ap1c.py` and
`results/ap1c_synthetic.txt`.

**Tables.** `results/ap1c_audit_tables.txt`, `results/ap1c_audit_detail.csv` and `results/ap1c_audit_years.txt`
(exact per-year numbers).

**Original record.** `results/gateS_AP1_snapshot_SWE11_2026-11-29.csv` is an immutable byte copy of the AP-1
screen. In the live screen `pass` is always AP-1; amendments live only in tag columns.

Only aggregate statistics left QC: per-configuration yearly net return, exposed days and tradable-instrument days.
No security-level data left QC.

## 1. Original results preserved (point 1)
- The original gate-S classification of every configuration is frozen in the snapshot file.
- No `pass` value was or will be changed by AP-1c.
- The 14 affected configurations were AP-1 FAIL (years criterion only) and remain AP-1 FAIL in every record.

## 2. Definitions compared (point 3)
All definitions use the registered 55 % threshold. The window is the engine's DISC window: calendar days on which
any configuration of the run has a tradable instrument.

| Name | Numerator / denominator | Status |
|---|---|---|
| ORIG | positive years / window years | AP-1 as registered |
| AP1C | positive years / years with ≥ 1 exposed day | AP-1c as registered |
| A20 | positive years with ≥ 20 exposed days / years with ≥ 20 exposed days | exposure-threshold variant |
| ELIG | positive eligible years / eligible years | proposed (AP-1d) |

**ELIG eligibility.**
- A year is eligible if it has ≥ 126 window days on which the configuration has at least `m_required` tradable
  instruments.
- A tradable instrument has a bar and a finite volatility weight, i.e. ≥ 252 bars of history.
- `m_required` (`sw_run.m_required`) is 6 for market-neutral `xs_ls` constructions, 2 × top for top-n rankings,
  and 1 otherwise.
- ELIG does **not** depend on the signal, positions or returns. It depends only on data availability.

**Missing data.** A day without a bar or without 252 bars of history is not tradable for that instrument. Years
before an instrument's data start are therefore not eligible.

**Exposure threshold.** AP-1c as registered counts one exposed day as enough. The audit shows this is the defect
(section 5).

**ELIG threshold sensitivity (T = 1 / 63 / 126 / 189 eligible days).**
- The decision is identical for all 14 configurations at every threshold.
- The only exception is the two CRY overlays: their partial first year 2015 (about 100 eligible days) drops out at
  T ≥ 126. Both fail under every threshold.

## 3. Side by side, all 14 affected configurations (point 2)
Exact per-year values are in `results/ap1c_audit_years.txt`.
- SWE-1.1 values are the original screen numbers. The PYA1 columns are the original AP-1c computation.
- SWE-1.2 values come from the leg-size-corrected engine. They are identical to SWE-1.1 for every non-market-neutral
  configuration.

| Experiment | Registry hyp. | Universe | SWE-1.1 S / py | PYA1 pya (n) | SWE-1.2 S | ORIG | AP1C | ELIG (nE) | Other criteria (SWE-1.2) |
|---|---|---|---|---|---|---|---|---|---|
| E-B002-0801 | H029 FX −1 | FX | 0.52 / 0.53 | 0.53 (15) | 0.52 | 8/15 F | 8/15 F | 8/15 F (15) | yes |
| E-B003-0798 | H023 | FUT | 0.59 / 0.42 | 0.80 (10) | 0.59 | 8/19 F | 8/10 P | 8/10 P (10) | yes |
| E-B003-0802 | H023 | FUT | 0.55 / 0.47 | 0.90 (10) | 0.55 | 9/19 F | 9/10 P | 9/10 P (10) | yes |
| E-B003-0937 | H030 | ETF | 0.58 / 0.53 | 0.71 (14) | 0.58 | 10/19 F | 10/14 P | 10/19 F (19) | yes |
| E-B003-0941 | H030 | ETF | 0.52 / 0.53 | 0.71 (14) | 0.52 | 10/19 F | 10/14 P | 10/19 F (19) | yes |
| E-B003-0945 | H030 | ETF | 0.51 / 0.53 | 0.83 (12) | 0.51 | 10/19 F | 10/12 P | 10/19 F (19) | yes |
| E-B005-0806 | H061[H020] | CRY | 1.13 / 0.50 | 0.50 (6) | 1.13 | 3/6 F | 3/6 F | 2/5 F (5) | yes |
| E-B009-0268 | H072[H020] | CRY | 1.15 / 0.50 | 0.50 (6) | 1.15 | 3/6 F | 3/6 F | 2/5 F (5) | yes |
| E-B010-1482 | H061[H064] | FX | 0.65 / 0.53 | 0.53 (15) | 0.65 | 8/15 F | 8/15 F | 8/15 F (15) | yes |
| E-B014-0025 | H076 | FUT | 0.53 / 0.47 | 0.90 (10) | **0.49** | 7/19 F | 7/10 P | 7/10 P (10) | **no** (S < 0.5 after fix) |
| E-B018-0015 | H083 | FUT | 0.74 / 0.53 | 1.00 (10) | 0.66 | 10/19 F | 10/10 P | 10/10 P (10) | yes |
| E-B018-0017 | H083 | FUT | 0.66 / 0.53 | 1.00 (10) | 0.64 | 9/19 F | 9/10 P | 9/10 P (10) | yes |
| E-B018-0019 | H083 | FUT | 0.67 / 0.47 | 0.90 (10) | 0.53 | 8/19 F | 8/10 P | 8/10 P (10) | yes |
| E-B018-0020 | H083 | FUT | 0.50 / 0.42 | 0.80 (10) | **0.47** | 7/19 F | 7/10 P | 7/10 P (10) | **no** (S < 0.5 after fix) |

Legend: P = meets the 55 % threshold, F = does not. "Other criteria" covers S ≥ 0.5, trades ≥ 100, 2× cost S > 0,
plateau ≥ 0.30 and appraisal ≥ 0.30.

## 4. Minimum-history sensitivity (point 4)
This section is descriptive sensitivity analysis, not an acceptance criterion.

All ELIG passes have exactly 10 eligible years (FUT cross-sectional constructions become feasible in 2008). Counts
of configurations passing ELIG with at least m eligible years:

| m | Passing |
|---|---|
| 5 | 7 |
| 8 | 7 |
| 10 | 7 |
| 12 | 0 |

Of these, under SWE-1.2 with all other criteria met: 5, 5, 5, 0. The decision is therefore stable for m ≤ 10, and
any m ≥ 11 rejects all of them. "12 years" cannot be met by any cross-sectional FUT construction in this data set.

## 5. Does the adjustment favour short histories, late listings or asset classes? (points 5 and 6)

**Stratified random sample** (n = 270 untagged configurations, QC runs YRS2a–YRS5):

| Stratum | n | Mean window years | Mean exposed years | Mean eligible years | Uplift AP1C − ORIG | Uplift ELIG − ORIG | FAIL→PASS on years: AP1C / ELIG |
|---|---|---|---|---|---|---|---|
| CRY | 40 | 6.0 | 5.4 | 5.0 | +0.047 | +0.015 | 6 / 6 |
| EQ | 30 | 13.0 | 12.7 | 13.0 | +0.006 | 0.000 | 1 / 0 |
| ETF | 40 | 19.0 | 18.7 | 18.9 | +0.008 | −0.001 | 0 / 0 |
| FUT | 40 | 19.0 | 18.1 | 19.0 | +0.022 | 0.000 | 2 / 0 |
| FX | 40 | 15.0 | 14.1 | 15.0 | +0.033 | 0.000 | 1 / 0 |
| HR | 30 | 7.7 | 7.6 | 7.5 | +0.005 | −0.002 | 0 / 0 |
| M15 | 20 | 8.0 | 8.0 | 8.0 | 0.000 | 0.000 | 0 / 0 |
| PERP | 40 | 2.0 | 1.9 | 2.0 | 0.000 | 0.000 | 0 / 0 |

**Decomposition** (T3, n = 278):
- corr(AP1C uplift, data-inactive years) = **0.18**;
- corr(AP1C uplift, choice-inactive years) = **0.72**;
- 37 sampled configurations have choice-inactive years (2.7 on average).

**Findings**
1. **AP-1c as registered mainly rewards strategies that are flat by choice, not data shortage.** Its uplift tracks
   years in which the instruments were tradable but the strategy held nothing.
   - Example: H030 (VIX-regime event entries, ETF). In 2004–2017 it had 1–163 exposed days a year. AP-1c lifts it
     from 10/19 to 10/14 (0.71 → pass), although every one of the 19 years was tradable. ELIG keeps 10/19 (fail).
   - The same mechanism appears in synthetic case B (`tests/test_ap1c.py`): 4 hand-picked active years give
     AP1C = 1.00 and ELIG = 0.21.
2. **ELIG changes nothing where data are complete.** Within the sample, the ELIG uplift is exactly 0 for EQ, FUT, FX,
   M15 and PERP, and ≈ 0 for ETF and HR.
   - It changes the denominator only where the configuration's data truly start later:
     - cross-sectional FUT constructions that need 6–10 instruments (feasible from 2008);
     - the partial first crypto year 2015 (< 126 tradable days because of the 252-bar warm-up).
   - The CRY effect (6 flips among 40, 2 with S ≥ 0.5) is the one asset-class-specific bias of ELIG. It removes a
     ~4-month first year. It is reported, not hidden; with T = 1 instead of 126 the partial year stays in.
3. **Consistency (point 6).** The same code path (`sw_run.year_table`, `m_required`) was applied to EQ, ETF, FUT,
   FX, CRY, PERP, HR and M15 configurations in QC. The metric is applicable everywhere; no asset class is excluded.
4. **Late-listed securities.**
   - In single-instrument configurations, the engine window already excludes years in which the universe has no
     data (synthetic case A0; engine mask `ACT.max > 0`). The original rule therefore penalises only:
     - configurations that need more instruments than the universe has;
     - configurations that need auxiliary data with a later start (hourly / 15-minute data, carry).
   - Inside U-EQ the universe is point-in-time and the window starts in 2005 for every stock configuration. EQ shows
     no data-inactive years.

## 6. Is the 55 % threshold still meaningful with a smaller denominator? (point 7)
Exact binomial probabilities of meeting ≥ 55 % positive years (`results/ap1c_synthetic.txt`):

| n years | Required | P(pass) null (p = 0.5) | P(pass) at annual SR 0.5 | P(pass) at annual SR 0.75 |
|---|---|---|---|---|
| 5 | 3/5 | 0.500 | 0.825 | 0.920 |
| 6 | 4/6 | 0.344 | 0.728 | 0.866 |
| 8 | 5/8 | 0.363 | 0.790 | 0.916 |
| 10 | 6/10 | 0.377 | 0.835 | 0.946 |
| 12 | 7/12 | 0.387 | 0.868 | 0.965 |
| 19 | 11/19 | 0.324 | 0.902 | 0.985 |

- With 10 instead of 19 years, the criterion is slightly easier to pass by chance (0.377 vs 0.324) and slightly less
  powerful.
- With 5 years it is a coin flip (0.50) and carries almost no information.
- Conclusion: 55 % stays meaningful only with a minimum number of eligible years. With ≥ 8 years the null pass rate
  stays within 0.30–0.39, the same band as the original 19-year case.
- The years criterion is a weak, secondary filter in any case. The Sharpe, plateau, appraisal and gate-V criteria
  carry the evidential weight.

## 7. FAIL→PASS counts and multiple-testing impact (point 8)
**Over the 14 affected configurations**

| Rule | Passes on years | Passes on all gate-S criteria (SWE-1.2) |
|---|---|---|
| ORIG | 0 | 0 |
| AP1C | 10 | 8 |
| A20 | 10 | – |
| ELIG | 7 | **5** (H023 ×2; H083 FUT ×3) |
| ELIG with ≥ 8 years | 7 | 5 |

- **Program-wide:** no other configuration can change, because AP-1c / ELIG can only affect configurations that fail
  on years alone. The audit enumerated that set exhaustively from the screen.
- **Effective trials.** AP-1c and ELIG add no configurations, so N_eff = 3,427 and N_raw are unchanged. The DSR
  benchmark is unchanged too.
  - It is the expected maximum Sharpe of N_eff trials: per-day SR₀ = 0.116, i.e. an **annual Sharpe of 1.84** on
    VAL. Adding 10 or 100 trials leaves it at 1.84.
- **Effect on gate V.** Up to 4 more candidates enter gate V: H083 FUT ×3, plus H023 ×1 because H023 already used 2 of
  its 3 frozen slots. The BH-FDR family grows from 103 to 107 validated candidates.
  - None of the gate-V thresholds changes.

## 8. Tagging and independence of gate V (points 9 and 10)
- Every configuration affected by the years amendment carries the tag `AP-1c` and, if promoted under the
  modification, `AP-1d`. This applies in the screen file (`ap1c`, `pass_ap1c`, `pass_ap1d`), in frozen sets, in
  validation tables and in reports.
- Gate V is unchanged: VAL Sharpe ≥ 0.40, 2× costs > 0, DSR ≥ 0.95 with program N_eff, PBO and the years-in-VAL rule.
- Passing gate S through an amendment is never presented as validation. A VAL result of an AP-1d candidate is
  reported as gate-V evidence only if it passes the unchanged gate V.

## 9. Skeptical assessment (point 11)

**Strongest argument against AP-1c (and any denominator change)**
- The change was conceived after the gate-S outcomes were known, and after seeing that an attractive candidate (H083
  FUT) failed only on this criterion. Registration before recomputation removes the *calculation* degree of
  freedom, not the *selection* degree of freedom: the analyst knew which way the change would push.
- AP-1c as registered is also mechanically biased. It turns "chose not to trade" into "not counted" and rewards
  sparse event strategies (corr 0.72; H030 ETF; synthetic case B).
- A shorter denominator weakens an already weak criterion (binomial table).
- The 126-day and `m_required` choices are further researcher degrees of freedom.

**Strongest argument for an eligibility-based correction**
- The original criterion is not a property of the strategy; it is a property of QC's data coverage.
  - For any cross-sectional FUT construction it is mechanically capped at 10/19 = 0.53 < 0.55. It cannot be met
    even by a strategy that is positive in every feasible year (H083 FUT vol/60: 10 positive of 10).
  - A criterion that no outcome can satisfy does not test the hypothesis.
- ELIG is signal-independent, so it cannot reward inactivity by choice.
- It is computable ex ante from data availability alone and applies uniformly to every universe.
- It changes exactly the cases with real data gaps: zero uplift in complete-data strata.
- It leaves every gate-V safeguard, N_eff and the DSR benchmark untouched.

## 10. Synthetic verification (point 12)
`tests/test_ap1c.py`, local, synthetic data only:

| Case | Setup | ORIG | AP1C | ELIG | As intended |
|---|---|---|---|---|---|
| A | late data start (2011) in a batch whose window starts 1999 | 0.37 F | 1.00 P | 1.00 P | yes |
| A0 | same configuration alone; the engine window starts 2011 | 1.00 | 1.00 | 1.00 | yes (no penalty exists) |
| B | tradable from 1999, trades by choice in 4 positive years | 0.21 F | **1.00 P** | 0.21 F | AP1C wrong, ELIG right |
| C | zero drift, always exposed | 0.47 | 0.47 | 0.47 | identical, as required |
| D | market-neutral needing 6 instruments, 6th listed 2008 | 0.53 F | 1.00 P | 1.00 P (nE = 10) | yes |

## 11. Recommendation

1. **Reject AP-1c as registered** (exposure-based denominator). It rewards strategies that are flat by choice, not data
   shortage. Its PYA1 results stay in the record for transparency, but they confer no status.
2. **Replace it with AP-1d** (eligibility-based, signal-independent):
   - eligible year = ≥ 126 window days with ≥ `m_required` tradable instruments;
   - at least **8 eligible years** required;
   - 55 % threshold unchanged;
   - applied uniformly; candidates tagged `AP-1d`.
   - The 8-year minimum keeps the null pass rate in the original band (section 6). The sensitivity table shows the
     decision is the same for 5–10 years.
   - This is a post-result amendment and is labelled as such. It is a correction of an infeasible criterion, not a
     new evidential claim.
3. **Consequence**
   - AP-1d gate-S passes: H083 FUT (E-B018-0015, -0017, -0019) and H023 FUT (E-B003-0798; 1 slot left, max-3 rule).
   - E-B003-0802 (H023) is excluded only by the max-3 rule.
   - H030 ETF ×3 does **not** pass. Its AP-1c pass came from choice-inactivity.
   - H076 FUT and H083 FUT E-B018-0020 fail other criteria after the leg-size fix.
   - The candidates go to an unchanged gate V on VAL 2018–2023, which includes the 2022 bond sell-off.
   - The VAL report states the AP-1d tag next to every result.
4. **H030 ETF 2012: resolved, no defect** (QC diagnostic run YRSD1, `results/qc_tests_raw.txt`).
   - The whole 2012 return of the three configurations falls on **2012-12-31**: portfolio +300 bp, all 4 index ETFs
     exposed, largest close-to-close move in the universe that day +293 bp (the fiscal-cliff rally).
   - The entry came from a VIX-regime signal at the 2012-12-28 close, so 2012 shows exactly one exposed day.
   - The +3.00 % equals the vol-scaled position (leverage up to 2× in low volatility) times the move. This is a real
     market event, not an accounting artefact.
