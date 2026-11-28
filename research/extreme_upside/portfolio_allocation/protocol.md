# Portfolio allocation experiment: pre-registered protocol (P47)

- Pre-registered on 2026-11-28, before any portfolio result was computed.
- Changes after this commit go to "Amendments" with date and reason.
- Decision rules (§12) and primary configurations (§3) are not changed after results are visible.

## 0. Status and exposure
- The 2021–2025 data and 2026 YTD (to 2026-08-27) were examined in Stages 3–4.6. Known facts:
  - top-ranked RF stocks lost on average (Stage 4: median close t+10 −7.1 %, t+20 −12.4 % for the RF top 1 %);
  - L2 timing signals lose after costs at 5 sessions (Stage 4.5 / 4.6).
- This experiment is therefore a **historical replication** of a new portfolio-construction question, not untouched
  out-of-sample confirmation.
- 2026 YTD is a partial-year diagnostic.
- No orders. No broker connection.

## 1. Repository inventory (what is reused, unchanged)
| Item | Source |
|---|---|
| Panel: Stage 4.6 canonical, 6,030,760 rows / 24,429 primary events; S4 / S45 / S46 checks; 20 % fixed-hash sample, 2,949 securities with data; data end 2026-08-27 | `xup_s3_panel_inqc.py` + `xup_s4_core.py` + `xup_s45_core.py` + `xup_s46_core.py` |
| **Score A, RF:** Stage 3 frozen "fullA RF". TEST-split refit (trained ≤ 2020-12-31 − 60 d) scores rows from 2020-11-02 | `_s45_scores()[1]` |
| **Score B, L2:** Stage 4.5 frozen L2_FULL timing model. It exists only inside the S1-P5 (or S2-P5) conditional population, with rows within 10 sessions after a move day excluded. Folds: a (train ≤ 2020-12-31 − 60 d → 2021–22), b (≤ 2022-12-31 − 60 d → 2023–25), c (≤ 2025-12-31 − 60 d → 2026); C = 0.01 | `_s46_groups` / `_s45_models` |
| Universes S1 (raw close ≥ $1, trailing 20-session median $vol ≥ $500k) and S2 (≥ $5, ≥ $1M), trailing rule | `_s45_umask` |
| Raw daily OHLC and adjustment factor (adjusted = raw × AF) per row ≥ 2020-06-01 | S46 wrapper |
| Market calendar = SPY sessions | `self.mdi` |
| Cost formulas (Stage 4.5 Amendment 6, s30 = 0.9479 %) | `COST46` |
| Bootstrap helpers | `_boot_W` |

- The two scores are evaluated **separately** and never combined.
- The Stage 4.6 H-next rule and future event labels are not used.
- Nothing is retrained on test data.
- **Eligibility per scoring system:**
  - RF ranks all universe rows with a TEST-split score.
  - L2 ranks the conditional population rows of that universe (the population the L2 model is defined on), the
    same population as Stage 4.5 / 4.6.

## 2. Portfolio mechanics (fixed)
- **Capital and reporting:** initial equity 8,000 CZK.
  - Returns are computed in USD (QC data are USD).
  - Primary reporting is the FX-neutral equivalent: the CZK equity changes by the USD portfolio return.
  - Unhedged CZK sensitivity uses QC USD/CZK daily data only if QC provides it; no FX rate is invented.
  - Fractional exposure is assumed (CFD-like sizing; integer shares are not modelled).
- **Formation dates:** market sessions m0 + k·H.
  - m0 = first session ≥ 2021-01-01 (main window 2021–2025), or ≥ 2026-01-01 (diagnostic).
  - A cohort is kept only if its exit session ≤ 2025-12-31 (main) or ≤ 2026-08-27 (diagnostic).
- **Cohorts:** non-overlapping.
  - Scores are taken at the close of formation session m.
  - Entry is at the adjusted OPEN of session m+1. The entry row must exist on m+1; otherwise the slot stays in cash.
    Unfilled slots are never replaced by lower ranks.
  - Exit is at the adjusted CLOSE of session m+H. If the security has no row that day, the last available close
    ≤ m+H in the same segment is used (stale price). If the segment ends earlier (delisting or data gap), the exit
    is at the last available close (delisting-price proxy, flagged).
  - The next formation date is m+H. All capital is free again at each formation date: no overlapping capital.
- **Selection:**
  - rank eligible rows by score, descending (ties by md5(security, date));
  - take the top N, N ∈ {3, 5, 8, 12, 16};
  - if fewer than N are eligible, fewer positions are held and the empty slots stay in cash.
- **Budget:** invested capital = u · E_k, u ∈ {100 %, 75 %, 50 %}. Slot weights sum to ≤ 1; unused weight is cash.
  The check Σ capital ≤ u · E_k ≤ E_k is asserted on every cohort.
- **Holding period** H ∈ {10, 20, 40} sessions. **20 is primary.**
- No averaging down, no pyramiding, no overrides, no deposits.

## 3. Allocation schemes (slot templates over N slots, normalised to sum 1; a missing slot = cash)
| Code | Scheme |
|---|---|
| EW | equal |
| LIN | w ∝ 1 / rank |
| R2 | ranks 1–3 weight 2, others 1 |
| R3 | ranks 1–3 weight 3, others 1 |
| T215 | **PRIMARY dynamic:** ranks 1–3 : 4–8 : 9–16 = 2 : 1 : 0.5 |
| T315 | 3 : 1 : 0.5 |
| T210 | 2 : 1 : 0 |
| ILLUS | the illustrative 8,000 CZK plan: ranks 1–3 get 12.5 % of equity each (1,000 CZK at 8,000); the remaining slots share the rest equally (13 × 384.6 CZK at N = 16). For N = 3 the remaining 62.5 % stays in cash |
| PCT | w ∝ score percentile within that date's eligible set (0..1] |
| DEC | w ∝ score decile (1..10) within the eligible set |
| RAW | w ∝ raw score (RF vote fraction / L2 probability; both non-negative). Used as score-magnitude weighting, not as calibrated probabilities |
| IVOL | w ∝ 1 / (ATR/price at t), then each weight capped at 2 × and floored at 0.5 × the equal slot weight (iterative renormalisation); every selected stock keeps exposure |

- For score-dependent schemes, the n available positions get weights summing to n / N.
- For rank templates, the first n slots of the N-slot template are used.

## 4. Returns and costs
- Gross position return r = adjusted close(exit) / adjusted open(entry) − 1. Intraday highs are never exit prices.
- Round-trip cost per position, in % of position capital (Stage 4.5 formulas; they include spread, slippage and
  fees; no broker-specific figures):

  | Scenario | Cost |
  |---|---|
  | optimistic | 1.048 % |
  | **neutral (primary)** | 2.396 % |
  | conservative | 4.344 % |

  Half is charged at entry, half at exit.
- Net return = r − cost.

## 5. Portfolio accounting
- Equity: E_{k+1} = E_k + Σ_j X_j · (r_j − c), with exposure X_j = L · u · E_k · w_j.
- Daily equity inside a cohort (for drawdowns), with P_j(d) = adjusted close of d / entry open:
  E(d) = E_k − Σ X_j · c / 2 + Σ X_j · (P_j(d) − 1) − financing(d).
  The exit cost is charged at the exit close.

## 6. Leverage sensitivity (synthetic, after the unleveraged experiment)
- **Scope:** L ∈ {1, 2, 3}. Exposure L · u · E_k · w_j. This is NOT a reproduction of XTB CFD terms; no
  broker-specific spreads, financing or margin rules are used.
- **Financing:** synthetic 0 / 6 / 10 % p.a. (6 % = reference) on the borrowed part X_j · (1 − 1/L), ACT/360 per
  calendar day.
- **Margin:**
  - initial margin = exposure / L;
  - maintenance (stop-out) when equity < 50 % of the current required margin (Σ X_j · P_j(d) / L) at a daily close;
  - all positions are then liquidated at the **next session's adjusted open** (gap risk included) and the rest of
    the cohort is in cash;
  - equity ≤ 0 = ruin (no negative-balance protection assumed; equity is set to 0 and stays 0).
- **Stress variant:** the maintenance check uses daily LOWS of all positions simultaneously, with liquidation at
  those lows.
- **Reported:**
  - return, max drawdown, closeout frequency;
  - worst single-session loss;
  - worst overnight (close → next open) portfolio loss;
  - block-bootstrap probabilities of the equity ever falling 25 / 50 / 75 / 100 % below 8,000 CZK.

## 7. Benchmarks
1. EW Top 16, EW Top 8, EW Top 3.
2. Dynamic schemes (§3).
3. **Random:** 1,000 deterministic seeds (seed s → `RandomState(4700000 + s)`). N random rows from the same eligible
   set on the same formation dates, with the same slot template (random order), the same entry, exit and costs.
   - Distribution reported as p5 / 25 / 50 / 75 / 95.
   - p-value = share of seeds with total return ≥ the model's.
4. **SPY:** buy-and-hold SPY over the same cohort windows (adjusted, no costs).

## 8. Metrics (each strategy)
**Return and risk:**
- total and annualised return;
- mean and median cohort return;
- median position return;
- win rate and average win / loss (position level, net);
- profit factor (Σ positive net P&L / |Σ negative net P&L|);
- max drawdown (daily path);
- worst cohort;
- CVaR 10 % of cohort returns;
- cohort volatility.

**Exposure and concentration:**
- average invested share and cash share;
- turnover (share of new securities vs the previous cohort);
- average number of positions;
- concentration: the top security's share of total positive P&L.
- Sector is not available consistently in the panel and is not reported (documented).

**Contribution decomposition** (position = security × cohort, CZK P&L):
- the best 1 / 2 / 3 / 5 positions and the rest;
- the share of total positive P&L from the best 1 / 2 / 3 / 5;
- total return re-computed with the best 1 / 3 / 5 positions removed (their capital stays in cash).

## 9. Statistics
- No refitting, so no new walk-forward splits are needed. The frozen models already respect the chronological folds
  with a 60-day purge.
- **Paired differences** (same cohorts) of net cohort returns:
  - circular block bootstrap over cohorts, block 3, 2,000 replicates, seed 4701;
  - security-cluster bootstrap: Poisson weights per security reweight positions within cohorts, 2,000 replicates,
    seed 4702.
- **Comparisons:**
  - each dynamic scheme vs EW at N = 16 (Holm across the 11 schemes);
  - Top 3 vs Top 16 (EW);
  - model vs matched random (percentile p-value).

## 10. Robustness (key strategies: EW 3/8/16, LIN, R2, T215, ILLUS, IVOL, RAW)
- periods 2021–22 / 2023–25; leave-one-year-out; 2026 YTD diagnostic;
- S1 vs S2; RF vs L2;
- H 10 / 40;
- budgets 75 / 50 %;
- optimistic / conservative costs;
- removal of the largest contributors.

## 11. Runs (QC project 38061541)
| Run | Content |
|---|---|
| P47AUDIT | canonical checks, model fingerprints, formation dates, eligible counts, unit-level accounting checks inside QC |
| P47MAIN | S1, H 20, u 100 %, neutral, 1×: full scheme × N grid for RF and L2, random, statistics, decomposition, decision |
| P47ROBUST | §10 |
| P47LEV | §6 |

Raw outputs: `results/xup_p47_<mode>_raw.txt`, VALID / INVALID verdicts, invalid runs kept.

## 12. Pre-registered decision rules (per scoring system; primary configuration S1, H 20, u 100 %, neutral, 1×, N 16)
Primary dynamic strategy = **T215**; benchmark = **EW16**.

**A — PROMISING:** all of:
- (a1) T215 mean net cohort return > 0 AND total net return > 0;
- (a2) T215 beats matched random: p < 0.025 (Bonferroni for the 2 scoring systems);
- (a3) T215 − EW16 mean cohort difference > 0, block-bootstrap 95 % CI lower bound > 0 after Holm (11 schemes),
  and point estimate > 0 in both 2021–22 and 2023–25;
- (a4) T215 total return excluding its best 2 positions > 0;
- (a5) T215 mean net cohort return > 0 in both 2021–22 and 2023–25.

**C — NOT SUPPORTED:** any of:
- T215 total net return ≤ 0 under neutral costs (negative net / disappears after costs);
- matched-random p ≥ 0.10 (no meaningful improvement over random);
- T215 positive only through its best 2 positions (excluding them → ≤ 0);
- T215 mean cohort ≤ 0 in either subperiod while positive overall.

**B — INTERESTING BUT INCONCLUSIVE:** neither A nor C. For example: positive point estimate with CIs overlapping 0,
concentration improving return at a much larger drawdown, or cost sensitivity.

**Overall:**
- A if any scoring system is A;
- else B if any is B;
- else C.

A positive single configuration among the secondary grid does not change the classification.

## Amendments
### Amendment 1 (2026-11-28 ~22:45 UTC, after P47AUDIT v1, before any portfolio result) — fourth QC data revision
- **Observation.** P47AUDIT v1 (backtest 4a6d853d…) used unchanged code. It built **6,030,716 rows / 24,429 → 24,433
  primary events / 3,544 segments**, against the Stage 4.6 canonical 6,030,760 / 24,429 / 3,543. The sample still
  has 2,989 securities, 2,949 with data. The S1-P5 population in 2021–25 now has 49,827 rows (S4.6 49,802).
  - The run is INVALID (count constants) and kept.
- **Change.** The P47 canonical panel is fixed at **6,030,716 rows / 24,433 primary events**
  (`xup_p47_modes.py`). The Stage 4.6 panel cannot be rebuilt, because that would need security IDs, which must not
  leave QC.
- **Models.** The frozen RF and L2 specifications and code are unchanged. Their scores are re-derived
  deterministically on the canonical P47 panel, with the same training windows and hyperparameters (L2 C = 0.01).
  Exact numerical identity with Stage 4.6 scores is impossible after a data revision.
  - New fingerprints: RF TEST split `bfc75e1b046c`, L2 folds a + b `e612f40b28bf`.
  - P47MAIN reports a baseline reproduction line (Stage 4.5 C2 capture, next-open L2 payoff, L2 signal count) to
    show the frozen pipeline behaves as before.
- **Seen before this amendment:** counts and eligibility only (no portfolio return).
- **P47MAIN v1** was already started with the old constants. It will be INVALID by construction and is kept; it
  also serves as a determinism check against v2.
- Nothing else changes.
