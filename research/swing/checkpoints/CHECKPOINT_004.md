# CHECKPOINT 004 (2026-11-29 ~06:40 UTC)

## Since checkpoint 003
- **QC-execution safeguards** (owner clarification):
  - E-4 rule in MASTER_SPEC; `EXECUTION_SEMANTICS.md`;
  - `tools/counters.py` (categories A–D);
  - PARITY1 (150 / 150 identical);
  - REC1–REC8 LEAN order-level reconciliation;
  - finalist order-level runs RECF0–RECF5 (segmented under the 10,000-order cap, combined by
    `tools/recon_combine.py`).
- **U-EQ single-stock universe** (`qc/sw_eq_main.py`, LEAN universe selection): B012 screen; F003 validation; PP-1b
  holdout for H033 EQ (HOLDEQ1).
- **15-minute module** (`qc/sw_m15.py`, M15 universe in `sw_main`): H073–H075 registered; B013 screen.
- **Incidents** (disclosed in EXECUTION_SEMANTICS §7): upload-list import failures (RECF4, B012 attempt 1; both
  INVALID and re-run); RECF5 order-cap partial run; the collector now flags both.

## State
- 12,985 configurations COMPLETED; 701 gate S; 96 validated; 0 gate V; holdout used for FINAL (PP-1) and for H033 EQ
  (PP-1b).
- No QC run active.

## Resume
See CHECKPOINT_003 (instructions unchanged) plus:
- `tools/run_recon.sh LABEL...` runs order-level LEAN cases (`qc/build/main_REC*.py`).
- EQ batches use the `sw_eq_main.py` template automatically (`make_batch.py` / `freeze.py`).
- Uploads are the glob of `qc/sw_*.py`. Never hard-code module lists.
