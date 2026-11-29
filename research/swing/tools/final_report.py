#!/usr/bin/env python3
"""Aggregate program statistics for the final report: experiment counts by status / family / asset class / direction /
timeframe (registry IDs), screen outcomes, validation classes, portfolio holdout. Writes results/program_summary.txt."""
import csv, glob, json, collections, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from id_map import reg, CODE2REG

H = {r[0]: r for r in csv.reader(open(ROOT / "registry" / "hypotheses.csv")) if r[0].startswith("H")}
exp = list(csv.reader(open(ROOT / "registry" / "experiments.csv")))[1:]
last = {}
for r in exp:
    last[r[0]] = r
st = collections.Counter(r[22] for r in last.values())
scr = list(csv.DictReader(open(ROOT / "results" / "screen_DISC.csv")))
f = lambda x: float(x) if x not in ("", "nan", None) else float("nan")
L = ["SWING PROGRAM SUMMARY (registry IDs)", "",
     f"Experiment registry: {len(last)} unique experiment ids; latest status: " + ", ".join(f"{k} {v}" for k, v in st.most_common()),
     f"Screened configurations with metrics: {len(scr)}; gate-S pass {sum(r['pass'] == '1' for r in scr)}", ""]
fam = collections.Counter(); famp = collections.Counter(); ac = collections.Counter(); acp = collections.Counter()
dr = collections.Counter(); drp = collections.Counter(); tf = collections.Counter()
for r in scr:
    rid = reg(r["h"], r.get("p_base") or None, r.get("p_ver") or None).split("[")[0]
    fm = H[rid][2] if rid in H else "?"
    fam[fm] += 1; famp[fm] += r["pass"] == "1"
    ac[r["u"]] += 1; acp[r["u"]] += r["pass"] == "1"
    d = "long" if r["dir"] == "1" else "short"; dr[d] += 1; drp[d] += r["pass"] == "1"
    tf["15m->daily" if r["h"] in ("H073", "H074", "H075") else "hourly->daily" if r["h"] in ("R042", "R043", "R058", "H090") else "weekly+daily" if r["h"] in ("H040", "H071") else "daily"] += 1
L.append("By family (configs / gate-S pass): " + "; ".join(f"{k} {v}/{famp[k]}" for k, v in sorted(fam.items())))
L.append("By universe: " + "; ".join(f"{k} {v}/{acp[k]}" for k, v in sorted(ac.items())))
L.append("By direction: " + "; ".join(f"{k} {v}/{drp[k]}" for k, v in sorted(dr.items())))
L.append("By timeframe: " + "; ".join(f"{k} {v}" for k, v in sorted(tf.items())))
hyps_tested = sorted({reg(r["h"], r.get("p_base") or None, r.get("p_ver") or None).split("[")[0] for r in scr})
L.append(f"Registry hypotheses with executed configurations: {len(hyps_tested)} of {len(H)} registered")
L.append("")
for fn in sorted(glob.glob(str(ROOT / "results" / "validation_F*.txt"))):
    L += [pathlib.Path(fn).name + ":"] + [x for x in pathlib.Path(fn).read_text().splitlines()[1:6]] + [""]
pf = ROOT / "results" / "portfolio_FINAL.txt"
if pf.exists():
    L += ["portfolio_FINAL.txt:"] + pf.read_text().splitlines()
(ROOT / "results" / "program_summary.txt").write_text("\n".join(L) + "\n")
print("\n".join(L))
