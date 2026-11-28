# Extreme upside: dynamic portfolio allocation experiment (P47)

Question: can a portfolio of up to 16 top-ranked US stocks make money? In particular, does concentrating capital in
the best-ranked 1–3 names beat equal weighting? Measured with frozen scores, after costs, against matched random
portfolios.

No orders. No broker. All security-level work runs inside QuantConnect; only aggregates are exported.

## Files
| File | Content |
|---|---|
| `protocol.md` | pre-registration (commit 210cedf) + amendments |
| `results.md` | full report and answers to the 10 questions |
| `validation.py` | unit tests of the engine: `python3 research/extreme_upside/portfolio_allocation/validation.py` |
| `strategy/quantconnect/inqc/xup_p47_engine.py` | pure numpy engine: schedule, position paths, weights, accounting, leverage / margin, random benchmark, metrics, decomposition, block bootstrap, Holm |
| `strategy/quantconnect/inqc/xup_p47_modes.py` | QC modes P47AUDIT / P47MAIN / P47ROBUST / P47LEV. Cohorts are built from the frozen RF / L2 scores on the canonical panel |
| `strategy/quantconnect/run_p47.sh` | runner → `results/xup_p47_<mode>_raw.txt` (VALID / INVALID verdict per run) |

## Reproduction
```
python3 research/extreme_upside/portfolio_allocation/validation.py      # 9 unit tests, no QC needed
export QC_PROJECT_ID=38061541                                          # QC credentials from the environment
bash strategy/quantconnect/run_p47.sh P47MAIN   v2
bash strategy/quantconnect/run_p47.sh P47ROBUST v1
bash strategy/quantconnect/run_p47.sh P47LEV    v1
bash strategy/quantconnect/run_p47.sh P47AUDIT  v2
```

## Versions
- **Panel:** canonical P47 panel (Amendment 1). 6,030,716 rows / 24,433 primary events; 2,949 securities with data
  (fixed-hash 20 % sample); data end 2026-08-27.
- **Models:**
  - frozen Stage 3 "fullA RF" (TEST split), fingerprint `bfc75e1b046c`;
  - frozen Stage 4.5 L2_FULL (folds a + b), fingerprint `e612f40b28bf`, C = 0.01.
- **Costs:** Stage 4.5 formulas (s30 = 0.9479 %) — 1.048 / 2.396 / 4.344 % round trip.
