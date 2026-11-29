#!/usr/bin/env python3
"""PP-1 finalist selection and portfolio holdout.
  finalize.py pool        -> registry/frozen/POOL.json + SELECT main (pool = class >= 3 after gate V, one per
                             (registry base hypothesis, universe) by DISC Sharpe, ordered by DISC Sharpe)
  finalize.py final RAW   -> parses the SELECT run, writes registry/frozen/FINAL.json + PORTFOLIO main
  finalize.py report RAW  -> parses the PORTFOLIO run, writes results/portfolio_FINAL.txt"""
import csv, glob, hashlib, json, re, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from id_map import reg, CODE2REG


def stats_of(raw, label):
    blocks = re.split(r"(?m)^### SWING ", pathlib.Path(raw).read_text())
    blk = [b for b in blocks if b.startswith(label + " ")][-1]
    return blk.splitlines()[0], dict(re.findall(r"(?m)^([A-Z]\d\d|[KP] [A-Za-z0-9 ]+|M [A-Za-z0-9 ]+|ERR) = (.*)$", blk))


def build(label, mode, frozen):
    sha = hashlib.sha1(json.dumps(frozen, sort_keys=True).encode()).hexdigest()[:12]
    src = (ROOT / "qc" / "sw_main.py").read_text()
    src = src.replace('BATCH = "__BATCH__"', f'BATCH = "{label}"').replace('CFG_SHA = "__SHA__"', f'CFG_SHA = "{sha}"')
    src = src.replace('MODE = "SCREEN"', f'MODE = "{mode}"').replace("FROZEN = []", "FROZEN = " + json.dumps(frozen))
    (ROOT / "qc" / "build" / f"main_{label}.py").write_text(src)
    return sha


def pool():
    cand = {}
    for fz in sorted(glob.glob(str(ROOT / "registry" / "frozen" / "F0*.json"))):
        if fz.endswith("_runs.json"):
            continue
        F = pathlib.Path(fz).stem
        js = json.loads(pathlib.Path(fz).read_text())
        vf = ROOT / "results" / f"validation_{F}.csv"
        if not vf.exists():
            continue
        for r in csv.DictReader(open(vf)):
            if r.get("class") in ("3", "4"):
                c = js["candidates"][int(r["i"])]
                cand[c["hash"]] = {"cfg": c["cfg"], "hash": c["hash"], "sD": float(c["disc"]["s"]), "class": int(r["class"]), "F": F,
                                   "reg": reg(c["cfg"]["h"], c["cfg"].get("base"), c["cfg"].get("ver"))}
    best = {}
    for c in cand.values():
        base = CODE2REG[c["cfg"].get("base") or c["cfg"]["h"]]
        key = (base, c["cfg"]["u"])
        if key not in best or c["sD"] > best[key]["sD"]:
            best[key] = c
    P = sorted(best.values(), key=lambda c: -c["sD"])
    frozen = [c["cfg"] for c in P]
    sha = build("POOL_SELECT", "SELECT", frozen)
    (ROOT / "registry" / "frozen" / "POOL.json").write_text(json.dumps({"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rule": "PP-1 section 1 steps 1-2", "sha": sha, "pool": P}, indent=1))
    print("pool", len(P), "from", len(cand), "class>=3 candidates; sha", sha)
    for c in P:
        print(f"  {c['reg']:12s} {c['cfg']['u']:4s} {c['cfg']['dir']:+d} sD {c['sD']:.2f} class {c['class']} {c['F']}")


def final(raw):
    P = json.loads((ROOT / "registry" / "frozen" / "POOL.json").read_text())
    head, st = stats_of(raw, "POOL_SELECT")
    assert "VALID" in head and f"sha {P['sha']} expect {P['sha']}" in st.get("M batch", ""), (head, st.get("M batch"))
    kept = [int(x) for x in st["K kept"].split(",") if x != ""]
    fin = [P["pool"][i] for i in kept]
    frozen = [c["cfg"] for c in fin]
    sha = build("FINAL_PORT", "PORTFOLIO", frozen)
    (ROOT / "registry" / "frozen" / "FINAL.json").write_text(json.dumps({"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rule": "PP-1 sections 1.3-1.4 (corr > 0.60 pruning on DISC+VAL, cap 12)", "sha": sha, "finalists": fin}, indent=1))
    print("finalists", len(fin), "sha", sha)
    for c in fin:
        print(f"  {c['reg']:12s} {c['cfg']['u']:4s} {c['cfg']['dir']:+d} sD {c['sD']:.2f} class {c['class']}")


def report(raw, label="FINAL_PORT"):
    FN = json.loads((ROOT / "registry" / "frozen" / "FINAL.json").read_text())
    head, st = stats_of(raw, label)
    ok = "VALID" in head and f"sha {FN['sha']} expect {FN['sha']}" in st.get("M batch", "")
    L = [f"PORTFOLIO HOLDOUT (PP-1) - run {'VALID' if ok else 'INVALID'}: {head}", st.get("M batch", ""), st.get("M time", ""),
         st.get("ERR", ""), "", "Finalists (index: registry id, universe, direction, params, class):"]
    for i, c in enumerate(FN["finalists"]):
        L.append(f"  {i}: {c['reg']} {c['cfg']['u']} {c['cfg']['dir']:+d} " +
                 ";".join(f"{k}={v}" for k, v in c['cfg'].items() if k not in ('h', 'u', 'dir')) + f" | class {c['class']} | DISC S {c['sD']:.2f}")
    L.append("")
    for k in sorted(k for k in st if k.startswith("P ")):
        L.append(f"{k}: {st[k]}")
    (ROOT / "results" / f"portfolio_{label}.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if sys.argv[1] == "rebuild":           # same frozen finalists, rebuilt main (technical re-run), label argv[2]
        FN = json.loads((ROOT / "registry" / "frozen" / "FINAL.json").read_text())
        print(build(sys.argv[2], "PORTFOLIO", [c["cfg"] for c in FN["finalists"]]), FN["sha"]); sys.exit()
    {"pool": lambda: pool(), "final": lambda: final(sys.argv[2]),
     "report": lambda: report(sys.argv[2], *(sys.argv[3:4]))}[sys.argv[1]]()
