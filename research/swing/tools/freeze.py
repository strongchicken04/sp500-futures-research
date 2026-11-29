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
    ap1d = "--ap1d" in sys.argv                                # AP-1d (results/AP1C_AUDIT.md): include eligibility passes, tagged
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "screen_DISC.csv")) if r["pass"] == "1" or (ap1d and r.get("pass_ap1d") == "1")]
    prev = set(); used = {}
    for f in [x for x in (ROOT / "registry" / "frozen").glob("F0*.json") if "_" not in x.stem]:
        for c in json.loads(f.read_text())["candidates"]:
            hk = c["cfg"].get("ver") or c["cfg"]["h"]          # registry-level hypothesis (versions count separately)
            prev.add(c["hash"]); used[hk] = used.get(hk, 0) + 1
    rows = [r for r in rows if r["hash"] not in prev]
    byh = {}
    for r in sorted(rows, key=lambda r: -float(r["s"])):      # AP-1: at most 3 per hypothesis over ALL frozen sets
        hk = r.get("p_ver") or r["h"]
        if len(byh.setdefault(hk, [])) + used.get(hk, 0) < 3:
            byh[hk].append(r)
    byh = {h: v for h, v in byh.items() if v}
    hmap = {cfg_hash(c, "SCREEN"): c for c in configs()}
    cands = []
    for h, rs in sorted(byh.items()):
        for r in rs:
            c = hmap[r["hash"]]
            cands.append({"hash": r["hash"], "id": r["id"], "cfg": c, "disc": {k: r[k] for k in ("s", "s2", "n", "py", "a", "plateau")},
                          "tag": "AP-1d" if r["pass"] != "1" else "AP-1"})
    frozen = [c["cfg"] for c in cands]
    sha = hashlib.sha1(json.dumps(frozen, sort_keys=True).encode()).hexdigest()[:12]
    out.write_text(json.dumps({"frozen": F, "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "engine": ENGINE,
                               "rule": "AP-1 gate S + AP-1a" + (" + AP-1d (tagged)" if ap1d else "") + "; max 3 per hypothesis by DISC net Sharpe", "sha": sha,
                               "candidates": cands}, indent=1))
    order = sorted(range(len(frozen)), key=lambda i: (frozen[i]["u"], frozen[i]["h"]))
    parts = [order[i:i + 36] for i in range(0, len(order), 36)]
    src0 = (ROOT / "qc" / ("sw_eq_main.py" if all(c["u"] == "EQ" for c in frozen) else "sw_main.py")).read_text()
    assert all(c["u"] == "EQ" for c in frozen) or not any(c["u"] == "EQ" for c in frozen), "EQ candidates need their own frozen set"
    runs = []
    for j, ii in enumerate(parts, 1):
        fr = [frozen[i] for i in ii]
        psha = hashlib.sha1(json.dumps(fr, sort_keys=True).encode()).hexdigest()[:12]
        src = src0.replace('BATCH = "__BATCH__"', f'BATCH = "{F}V_p{j}"').replace('CFG_SHA = "__SHA__"', f'CFG_SHA = "{psha}"')
        src = src.replace('MODE = "SCREEN"', 'MODE = "VALIDATE"').replace("FROZEN = []", "FROZEN = " + json.dumps(fr))
        (ROOT / "qc" / "build" / f"main_{F}V_p{j}.py").write_text(src)
        runs.append({"label": f"{F}V_p{j}", "cand_index": ii, "sha": psha, "universes": sorted(set(x["u"] for x in fr))})
    (ROOT / "registry" / "frozen" / f"{F}_runs.json").write_text(json.dumps(runs, indent=1))
    print(F, len(cands), "candidates from", len(byh), "hypotheses; sha", sha)
    for c in cands[:200]:
        try:
            print("  ", c["cfg"], c["disc"])
        except BrokenPipeError:
            break

if __name__ == "__main__":
    main()
