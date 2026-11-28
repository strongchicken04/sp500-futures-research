# SWING: autonomous multi-asset systematic swing-trading research

**Master directive:** "MASTER RESEARCH DIRECTIVE v2.0" (owner, 2026-11-28). The binding summary is in `MASTER_SPEC.md`.

Research and simulation only. No live orders, no broker connection.

## Directory map
| Path | Content |
|---|---|
| `MASTER_SPEC.md` | binding rules, condensed from the directive (sections referenced as §n) |
| `PLAN.md` | phased research plan and current task queue |
| `STATUS.md` | current progress, actual experiment counts, next action (always up to date) |
| `checkpoints/` | `CHECKPOINT_NNN.md`, immutable once written |
| `registry/experiments.csv` | immutable experiment registry; one row per executed configuration (§7.2) |
| `registry/hypotheses.csv` | pre-registered hypotheses (§7.1) |
| `registry/batches/` | batch pre-registrations (frozen before execution) |
| `literature/sources.md` | verified source database (§6.4) |
| `data/` | data availability matrix and data-quality audit (§8) |
| `qc/` | QuantConnect algorithms (all security-level work stays inside QC) |
| `tools/` | runner / collector / registry tools |
| `results/` | raw QC outputs, aggregates only (`qc_<name>_raw.txt`), never overwritten |
| `negative_results.md` | structured record of failed hypotheses |
| `limitations.md` | known limitations and blockers |

## Hard constraints carried over from the owner's standing rules
- QuantConnect: no data exports (QC flagged earlier order-tag exports as a ToS violation). All security-level
  computation runs inside QC; only aggregate statistics leave it.
- QC credentials come only from the environment and are never printed.
- The earlier extreme-upside research (`research/extreme_upside/`) and the NQ intraday research (`brain/`) are separate
  projects. They are preserved but not assumed relevant.
