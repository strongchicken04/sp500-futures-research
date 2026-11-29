#!/usr/bin/env python3
"""Separate counters (owner requirement 2026-11-29): empirical QC/LEAN research experiments vs execution
reconciliation tests vs QC infrastructure tests vs local synthetic/unit tests. Recomputed from the registry and the
raw QC outputs; writes results/counters.txt.

Rules:
- Only configurations evaluated in QC on real market data, with a VALID run whose configuration hash matches, count as
  empirical experiments (registry/experiments.csv).
- Reconciliation runs (REC*) use real data and real LEAN orders, but they test execution semantics: never strategy
  evidence.
- Infrastructure runs (audit, PARITY*, failed output-channel runs) are never experiments.
- Local tests run only on synthetic data and are never counted as experiments or used as performance evidence."""
import csv, re, json, glob, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[1]


def blocks(fn):
    p = ROOT / "results" / fn
    if not p.exists():
        return []
    out = {}
    for b in re.split(r"(?m)^### SWING ", p.read_text())[1:]:
        h = b.splitlines()[0]
        if "exceeded maximum number of orders" in b and "| VALID |" in h:
            h = h.replace("| VALID |", "| PARTIAL (order cap) |")
        if "| stocks 0" in b and "| VALID |" in h:          # RECEQ1: comparison never recorded (code defect)
            h = h.replace("| VALID |", "| INVALID (no comparison) |")
        m = re.search(r"backtest ([0-9a-f]+)", h)
        out[m.group(1) if m else h] = h          # one entry per QC backtest: a later re-collection supersedes
    return list(out.values())


exp = list(csv.reader(open(ROOT / "registry" / "experiments.csv")))[1:]
last = {}
for r in exp:
    last[r[0]] = r
status = collections.Counter(r[22] for r in last.values())
cat = collections.Counter()
runs = {"empirical_screen": 0, "empirical_validation": 0, "empirical_neff": 0, "empirical_reeval_ap1c": 0, "empirical_portfolio_select": 0,
        "empirical_holdout": 0, "reconciliation": 0, "infrastructure": 0, "invalid_or_no_metrics": 0}
for fn in ("qc_audit_data_raw.txt", "qc_batches_raw.txt", "qc_validate_raw.txt", "qc_portfolio_raw.txt", "qc_tests_raw.txt"):
    for h in blocks(fn):
        lab = h.split(" ")[0]
        valid = "| VALID |" in h
        if not valid and not lab.startswith("audit"):
            runs["invalid_or_no_metrics"] += 1          # import failures, rejected statistics, order-cap partial runs
            continue
        if lab.startswith("audit"):
            runs["infrastructure"] += 1
        elif lab == "B001":
            runs["invalid_or_no_metrics"] += 1          # statistics rejected by QC (encoded values), collected as VALID
        elif re.match(r"B\d{3}", lab):
            runs["empirical_screen"] += valid
        elif re.match(r"F\d{3}(R\d?)?V", lab):
            runs["empirical_validation"] += valid
        elif lab.startswith(("PYA", "YRS")):
            runs["empirical_reeval_ap1c"] += valid         # AP-1c re-evaluation of existing configs (no new configs)
        elif lab.startswith("NEFF"):
            runs["empirical_neff"] += valid
        elif lab == "POOL_SELECT":
            runs["empirical_portfolio_select"] += valid
        elif lab.startswith(("FINAL_PORT", "HOLDEQ")):
            runs["empirical_holdout"] += valid
        elif lab.startswith("REC"):
            runs["reconciliation"] += valid
        elif lab.startswith("PARITY"):
            runs["infrastructure"] += valid
val = 0
for fz in glob.glob(str(ROOT / "registry" / "frozen" / "F0*.json")):
    if "_" not in pathlib.Path(fz).stem:
        val += len(json.loads(pathlib.Path(fz).read_text())["candidates"])
fin = json.loads((ROOT / "registry" / "frozen" / "FINAL.json").read_text())["finalists"] if (ROOT / "registry" / "frozen" / "FINAL.json").exists() else []
local = sorted(pathlib.Path(p).name for p in glob.glob(str(ROOT / "tests" / "test_*.py")))
L = ["COUNTERS (recomputed by tools/counters.py)", "",
     "A. EMPIRICAL RESEARCH EXPERIMENTS: QuantConnect cloud, real market data",
     f"   registered configurations: {len(last)}; latest status {dict(status)} (only COMPLETED count)",
     f"   frozen candidates evaluated on VAL: {val}; finalists evaluated on the holdout: {len(fin)}",
     f"   QC runs: screen {runs['empirical_screen']}, validation {runs['empirical_validation']}, effective-trial (NEFF) {runs['empirical_neff']}, "
     f"finalist selection {runs['empirical_portfolio_select']}, holdout {runs['empirical_holdout']}, AP-1c re-evaluation {runs['empirical_reeval_ap1c']}",
     "",
     "B. EXECUTION RECONCILIATION TESTS: QuantConnect / LEAN, real data, real LEAN orders; NOT strategy evidence",
     f"   QC runs: {runs['reconciliation']} (cases in registry/recon_cases.json; results in results/reconciliation.txt)",
     "",
     "C. QC INFRASTRUCTURE TESTS: no strategy evidence",
     f"   QC runs: {runs['infrastructure']} (data audits, PARITY synthetic-input parity); invalid / no-metrics runs: {runs['invalid_or_no_metrics']}",
     "",
     "D. LOCAL TESTS: synthetic data only; never experiments, never performance evidence",
     f"   test files: {', '.join(local)}",
     "   content: simulator accounting cases, look-ahead perturbation tests for every hypothesis family,",
     "   synthetic null distributions, validation-statistics checks, hourly module checks. Nothing local is written",
     "   to registry/experiments.csv."]
(ROOT / "results" / "counters.txt").write_text("\n".join(L) + "\n")
print("\n".join(L))
