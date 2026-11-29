# CHECKPOINT 002 (2026-11-29 00:20 UTC)

## Done since checkpoint 001
- Phase 2: AP-1 acceptance protocol plus amendment AP-1a (appraisal vs equal-risk buy-and-hold; written before
  opening any metric), and 60 pre-registered hypotheses (`registry/hypotheses.csv`).
- Phase 3: engine SWE-1.1.
  - Modules: `qc/sw_lib.py` (simulator, indicators, metrics), `sw_sig.py` (40 single-instrument hypotheses), `sw_xs.py`
    (14 cross-sectional / cross-asset), `sw_run.py` (universe runner, benchmark, validation), `sw_val.py` (CSCV PBO,
    bootstrap, effective trials) and `sw_main.py` (QC driver with SCREEN / VALIDATE / NEFF modes).
  - Local tests in `tests/` (`test_engine.py`, `test_xs.py`, `test_val.py`): simulator accounting, look-ahead
    perturbation (102 local tests plus one per hypothesis × direction inside QC on real data: 0 violations), null
    distributions.
  - Cost model C1 (`costs.md`).
- Phase 4: screen of 2,501 configurations on DISC only. History is loaded only up to the DISC end, so VAL and HOLD data
  never enter a screening run.
- Phase 6 (first pass): F001 frozen (72 candidates, commit 0f06a2d) BEFORE validation; validated on VAL; 0 pass gate V.

## Counts
| Item | Count |
|---|---|
| Hypotheses registered / implemented | 60 / 54 |
| Configurations completed | 2,501 (8 with zero trades) |
| Failed | 0 |
| Gate S pass | 186 |
| Frozen / validated | 72 / 72 |
| Gate V pass | 0 |
| Class 3 / class 2 | 33 / 39 |
| Holdout | untouched |

## Resume instructions
1. `cd research/swing`. Engine files: `qc/`; tools: `tools/` (`make_batch.py`, `run_batch.sh`, `ingest.py`,
   `screen.py`, `freeze.py`, `validate_report.py`).
2. **New batch:**
   - add the grid to `tools/grids.py`, appending only (configuration order is part of each batch's hash);
   - `python3 tools/make_batch.py B00x LO HI`;
   - `bash tools/run_batch.sh B00x`;
   - `python3 tools/screen.py`.
3. **Validation:**
   - `python3 tools/freeze.py F00x` (commit before running);
   - split the candidates into runs of ≤ 36 (see `registry/frozen/F001_runs.json`);
   - run the mains with `sw_val.py` included;
   - `python3 tools/validate_report.py F00x NEFFx`.
4. **QC output rules:** human-readable statistics only (no encoded strings), ≤ 44 data statistics per run, no logs
   (10 KB/day), no data exports.
5. **Holdout:** never loaded so far. Only for a frozen final set, once.
