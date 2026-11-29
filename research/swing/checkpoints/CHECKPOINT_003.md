# CHECKPOINT 003 (2026-11-29 ~01:35 UTC): end of session 1

## State
- **All planned phases of the directive executed for this session:**
  - audit;
  - registry (72 hypotheses);
  - engine SWE-1.1;
  - screen of 12,837 configurations;
  - validation of F001 + F002 (93 candidates, 0 pass gate V);
  - PP-1 portfolio (6 finalists) with the one-shot holdout (FINAL_PORT2);
  - final report (`FINAL_REPORT.md`).
- **Holdout is now USED** for the FINAL finalists and portfolios. Any new candidate set needs prospective data
  (after 2026-08-27) for a clean test, or must be labelled "holdout contaminated".
- **No QC run is active.** Night trigger trig_01B4r87kDhBbXX4qsUwAEPse is still disabled.

## Files
| Content | Location |
|---|---|
| Registry | `registry/hypotheses.csv`, `experiments.csv` (append-only status log), `batches/`, `frozen/`, `ID_MAPPING.md`, protocols `acceptance_protocol.md` (AP-1, AP-1a) and `portfolio_protocol.md` (PP-1) |
| Results | `results/screen_DISC.csv` (+ summary), `validation_F001/F002.*`, `portfolio_FINAL_PORT*.txt`, `program_summary.txt`, raw QC outputs `results/qc_*_raw.txt` |
| Engine | `qc/` (`sw_lib`, `sw_sig`, `sw_xs`, `sw_hr`, `sw_run`, `sw_val`, `sw_port`, `sw_main`) |
| Tools | `tools/` (`grids`, `make_batch`, `run_batch.sh`, `ingest`, `screen`, `freeze`, `run_validate.sh`, `validate_report`, `finalize`, `run_port.sh`, `negres`, `final_report`, `id_map`) |
| Tests | `tests/` |

## Resume instructions
1. **New hypotheses:**
   - append rows to `registry/hypotheses.csv`, then commit;
   - add grids by APPENDING to `tools/grids.py` (configuration order is hashed per batch);
   - implement in `qc/sw_sig.py` / `sw_xs.py` / `sw_hr.py` with new code labels and add them to `tools/id_map.py`;
   - run the local tests in `tests/`;
   - `python3 tools/make_batch.py Bxxx LO HI`;
   - `bash tools/run_batch.sh Bxxx`;
   - `python3 tools/screen.py`.
2. **Validation:**
   - `python3 tools/freeze.py F00x` and commit;
   - `bash tools/run_validate.sh F00x NEFFx`;
   - `python3 tools/validate_report.py F00x NEFFx`.
3. **Prospective check (when QC data extends past 2026-08-27):** re-run `qc/build/main_FINAL_PORT2.py` with a
   PROSPECTIVE window added in `sw_main` (frozen specifications unchanged) and report only the post-2026-08-27
   window.
4. **QC rules:** human-readable statistics only; ≤ 44 data statistics; no exports; `history()` cannot pass the
   algorithm time (portfolio runs load at the end).
