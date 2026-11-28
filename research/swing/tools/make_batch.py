#!/usr/bin/env python3
"""Pre-register a batch: freeze its configuration slice, write registry/batches/<B>.json, append QUEUED rows to
registry/experiments.csv and build the QC main file qc/build/main_<B>.py.
Usage: make_batch.py BATCH LO HI [MODE]"""
import csv, hashlib, json, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from grids import configs, IMPL_NOTES

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENGINE = "SWE-1.0"
COST = "C1 (qc/sw_run.py cost_of; costs.md)"
WINDOWS = {"SCREEN": "DISC: FUT/ETF/FX data start..2017-12-31, CRY 2015-01-01..2020-12-31 (history loaded only to these dates)"}

def cfg_hash(c, mode):
    return hashlib.sha1(json.dumps({"cfg": c, "engine": ENGINE, "mode": mode, "cost": COST}, sort_keys=True).encode()).hexdigest()[:16]

def main():
    B, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    mode = sys.argv[4] if len(sys.argv) > 4 else "SCREEN"
    allc = configs()
    cf = allc[lo:hi]
    assert 0 < len(cf) <= 572, "output capacity is 44 chunks x 13 records"
    sha = hashlib.sha1(json.dumps(cf, sort_keys=True).encode()).hexdigest()[:12]
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    bpath = ROOT / "registry" / "batches" / f"{B}.json"
    assert not bpath.exists(), f"{bpath} exists: batches are immutable"
    rows = []
    for i, c in enumerate(cf):
        eid = f"E-{B}-{i:04d}"
        hsh = cfg_hash(c, mode)
        rows.append({"id": eid, "hash": hsh, **c})
    bpath.write_text(json.dumps({"batch": B, "engine": ENGINE, "mode": mode, "slice": [lo, hi], "sha": sha, "created": now,
                                 "windows": WINDOWS[mode], "cost_model": COST, "impl_notes": IMPL_NOTES, "configs": rows}, indent=1))
    with open(ROOT / "registry" / "experiments.csv", "a", newline="") as f:
        w = csv.writer(f)
        for r in rows:
            params = ";".join(f"{k}={v}" for k, v in r.items() if k not in ("id", "hash", "h", "u", "dir"))
            w.writerow([r["id"], r["h"], "", ENGINE, r["hash"], f"U-{r['u']}", r["u"], "long" if r["dir"] > 0 else "short", "D",
                        "", "QuantConnect cloud daily", "QC 2026-11", "", "", "DISC", "", "", COST, "next-open / stop-limit next bar",
                        params, now, "", "QUEUED", f"results/batches/{B}_DISC.csv", "", f"batch {B} sha {sha}"])
    src = (ROOT / "qc" / "sw_main.py").read_text()
    src = src.replace('BATCH = "__BATCH__"', f'BATCH = "{B}"').replace("LO, HI = 0, 0", f"LO, HI = {lo}, {hi}")
    src = src.replace('CFG_SHA = "__SHA__"', f'CFG_SHA = "{sha}"').replace('MODE = "SCREEN"', f'MODE = "{mode}"')
    out = ROOT / "qc" / "build" / f"main_{B}.py"
    out.write_text(src)
    print(B, len(cf), "configs sha", sha, "->", out)

if __name__ == "__main__":
    main()
