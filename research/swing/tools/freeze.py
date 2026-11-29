#!/usr/bin/env python3
"""Freeze gate-S survivors for validation (AP-1): at most 3 configurations per hypothesis, the highest DISC net Sharpe
among configurations passing every gate-S criterion. Writes registry/frozen/<F>.json (immutable) and builds the QC
VALIDATE main file. VAL metrics are computed only after this file is committed.
Usage: freeze.py F001"""
import csv, json, hashlib, sys, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from grids import configs
from make_batch import cfg_hash, ENGINE
ROOT = pathlib.Path(__file__).resolve().parents[1]

def main():
    F = sys.argv[1]
    out = ROOT / "registry" / "frozen" / f"{F}.json"
    assert not out.exists(), "frozen files are immutable"
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "screen_DISC.csv")) if r["pass"] == "1"]
    prev = set()
    for f in (ROOT / "registry" / "frozen").glob("F*.json"):
        prev |= {c["hash"] for c in json.loads(f.read_text())["candidates"]}
    rows = [r for r in rows if r["hash"] not in prev]
    byh = {}
    for r in sorted(rows, key=lambda r: -float(r["s"])):
        if len(byh.setdefault(r["h"], [])) < 3:
            byh[r["h"]].append(r)
    hmap = {cfg_hash(c, "SCREEN"): c for c in configs()}
    cands = []
    for h, rs in sorted(byh.items()):
        for r in rs:
            c = hmap[r["hash"]]
            cands.append({"hash": r["hash"], "id": r["id"], "cfg": c, "disc": {k: r[k] for k in ("s", "s2", "n", "py", "a", "plateau")}})
    frozen = [c["cfg"] for c in cands]
    sha = hashlib.sha1(json.dumps(frozen, sort_keys=True).encode()).hexdigest()[:12]
    out.write_text(json.dumps({"frozen": F, "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "engine": ENGINE,
                               "rule": "AP-1 gate S + AP-1a; max 3 per hypothesis by DISC net Sharpe", "sha": sha,
                               "candidates": cands}, indent=1))
    src = (ROOT / "qc" / "sw_main.py").read_text()
    src = src.replace('BATCH = "__BATCH__"', f'BATCH = "{F}V"').replace('CFG_SHA = "__SHA__"', f'CFG_SHA = "{sha}"')
    src = src.replace('MODE = "SCREEN"', 'MODE = "VALIDATE"').replace("FROZEN = []", "FROZEN = " + json.dumps(frozen))
    (ROOT / "qc" / "build" / f"main_{F}V.py").write_text(src)
    print(F, len(cands), "candidates from", len(byh), "hypotheses; sha", sha)
    for c in cands:
        print("  ", c["cfg"], c["disc"])

if __name__ == "__main__":
    main()
