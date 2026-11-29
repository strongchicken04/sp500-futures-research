# CHECKPOINT 005 (2026-11-29 ~10:05 UTC)

## Since checkpoint 004
- **EQ order-level LEAN confirmation** (RECEQ1b–4b; RECEQ1 invalid because of a code defect). It exposed the EQ
  price-gap defect.
- **Fix:** complete histories in `sw_eq_main` plus the simulator gap guard (`sw_lib.simulate(dates=...)`). PARITY2
  confirms local / QC parity (150 / 150).
- **Re-runs:** B012E, B012E2 (screen); F003R, F003R2 (validation); HOLDEQ2, HOLDEQ3 (EQ holdout, contaminated label);
  F004 (new EQ candidates, 0 / 4).
- **Collector fix:** wait for the final status (statistics can arrive after the `completed` flag). `counters.py`
  de-duplicates re-collections.

## State
- 12,985 configurations; 713 gate S; 100 validated; 0 gate V.
- Maximum class 3; nothing trading-ready.
- No QC run active.

## Resume
As in CHECKPOINT_003 / 004. EQ results of record: `results/batches/B012E2_DISC.csv`,
`results/validation_F003R2.*`, `results/validation_F004.*`, and `results/qc_portfolio_raw.txt` (HOLDEQ3).
