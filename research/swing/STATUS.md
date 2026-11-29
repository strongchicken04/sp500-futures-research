# STATUS (updated 2026-11-29 00:20 UTC)

- **Phase:** 1–4 complete; 6 (validation) complete for F001; Phase 5 expansion next.
- **QC runs (SWING project 40156751).** All aggregate-only. Raw outputs: `results/qc_audit_data_raw.txt`,
  `results/qc_batches_raw.txt`, `results/qc_validate_raw.txt`.
  - audit ×2;
  - B001 run 1 INVALID (QC rejected base-62 statistics as "encoded values"; no metrics);
  - B001 p1–p3, B001E p1–p3 (re-evaluation, identical results), B002 p1–p3, B003 p1–p4;
  - F001V p1–p2, NEFF1.
- **Experiment counts.**
  - **2,501 configurations COMPLETED**, of which 8 had zero trades. 0 FAILED. Registry: `registry/experiments.csv`
    (append-only status log).
  - Configurations evaluated on VAL: 72 frozen candidates, plus their groups' grids for PBO.
  - Effective trials, by correlation clustering of DISC streams (> 0.7): 935 (CRY 103, ETF 249, FUT 299, FX 168 at
    universe level; the sum of the group estimates is used).
- **Hypotheses.**
  - 60 registered (+ H061–H071 in Phase 5). In registry IDs, 55 of the first 60 are implemented: H060 was added in
    Phase 5; not implemented are H027, H042, H043, H058, and H052 (BLOCKED). Code labels from H027 on were shifted by
    one against the registry; see `registry/ID_MAPPING.md` (no computation affected).
  - Families covered by executed configurations: A B C D E F G H I J K L M (all 13).
- **Screen (DISC).** 186 / 2,501 pass gate S (180 long, 6 short; ETF 107, CRY 60, FX 10, FUT 9).
- **Validation F001 (VAL).**
  - **0 / 72 pass gate V.** Class 4: 0; class 3: 33; class 2: 39.
  - The binding criterion is DSR (≥ 0.95 required; best 0.23). It stays ≤ 0.21 even with N = 72 (sensitivity file).
- **Main findings so far.**
  1. **Crypto long-only trend timing** (H004, H024, H006, H003, H059) stays positive in 2021–23: sV 1.0–1.5,
     still positive at 3× costs, appraisal vs buy-and-hold ≈ 1. But it rests on 3 instruments and 3 years and is not
     statistically validated.
  2. **ETF short-horizon mean reversion** (H005, H007, H008, H010, H041) is DISC-strong (0.6–0.9) and collapses in VAL
     (−0.4 … +0.18). This is a robust negative result.
  3. **ETF trend / momentum** (H003, H018, H023, H028) gives a modest VAL Sharpe of 0.4–0.5 with low appraisal vs
     buy-and-hold.
  4. **Short-side rules** almost never survive the screen.
- **Next action.**
  - Phase 5 expansion: hourly multi-timeframe (H042, H043, H058), H027 currency XS momentum, perpetuals with funding
    (H060 and crypto shorts; implemented, batch B007), exit-overlay versions, novel hypotheses (≥ 20 % of runs), bringing the configuration count towards
    10,000.
  - Then F002 validation, portfolio construction inside QC, and a one-shot holdout for frozen finalists.
- **Resume:** read `checkpoints/CHECKPOINT_002.md`.
