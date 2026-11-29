#!/usr/bin/env python3
"""Gate S (registry/acceptance_protocol.md AP-1) over all ingested DISC results.
Plateau: median net Sharpe of grid neighbours (all configs of the same hypothesis/universe/direction whose every
parameter is within +-1 grid step, excluding the config itself) >= 0.30. Output: results/screen_DISC.csv + summary."""
import csv, glob, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from grids import G
ROOT = pathlib.Path(__file__).resolve().parents[1]

# latest evaluation per configuration hash wins (re-evaluation files B###E add the appraisal ratio)
byhash = {}
def _rev(f):
    st = pathlib.Path(f).stem.split("_")[0]          # B012, B012E, B012E2 -> (12, 0), (12, 1), (12, 2)
    num = int(st[1:4]); tail = st[4:]
    return (num, 0 if tail == "" else 1 if tail == "E" else int(tail[1:] or 1))
files = sorted(glob.glob(str(ROOT / "results" / "batches" / "B*_DISC.csv")), key=_rev)
for f in files:
    for r in csv.DictReader(open(f)):
        byhash[r["hash"]] = r
rows = list(byhash.values())
for r in rows:
    for k in ("s", "s2", "n", "py", "ar", "dd", "a"):
        r[k] = float(r[k]) if r.get(k) not in ("", None) else np.nan
groups = {}
for r in rows:
    groups.setdefault((r["h"] + ("/" + r["p_base"] if r.get("p_base") else ""), r["u"], r["dir"]), []).append(r)

EXTRA_G = {"H060": {"p": [90, 95], "d": [1, 3], "H": [1, 3, 5, 10]}, "R027": {"k": [20, 60, 120], "top": [2, 3]},
           "R042": {"n": [10, 20], "H": [2, 5, 10]}, "R043": {"H": [1, 3, 5]},
           "R058": {"r": [1.5, 2], "H": [1, 3, 5], "mode": ["cont", "fade"]},
           "H080": {"k": [20, 60, 120, 250]}, "H082": {"mode": ["TS", "XS"], "sm": [1, 20], "q": [0, 0.2, 0.33]}, "H089": {"p": [0.5, 0.7, 0.8], "H": [5, 20, 60]}, "H090": {"mode": ["both", "home", "foreign"]}, "H091": {"k": [20, 60, 120, 250]}, "H079": {"q": [0.1, 0.2]},
           "H073": {"m": [30, 60], "H": [1, 3, 5]}, "H074": {"m": [2, 4], "H": [1, 3, 5]}, "H075": {"thr": [0, 0.5], "H": [1, 2]}}

MNQ = {"H085": {"measure": ["ey", "bp", "combo"]}, "H086": {"measure": ["gpa", "roe"]}, "H087": {}, "H083": {"measure": ["vol", "beta"], "k": [60, 250]}, "H084": {"Y": [3, 5, 10]}, "H076": {"k": [20, 60, 120, 250], "s": [0, 5]}, "H077": {"k": [1, 3, 5], "H": [1, 3, 5]}, "H078": {"k": [120, 250], "s": [5, 20]}}

def grid_of(gkey, u=None):
    h, _, base = gkey.partition("/")
    if h in MNQ:
        g = dict(MNQ[h]); g["q"] = [0.1, 0.2] if u == "EQ" else [0.2, 0.33]
        return g
    if base:
        g = dict(G[base][0]); g["st"] = [2, 3]
        return g
    return G[h][0] if h in G else EXTRA_G[h]

def gidx(h, k, v, u=None):
    vals = grid_of(h, u)[k]
    for i, x in enumerate(vals):
        if str(x) == str(v) or (isinstance(x, (int, float)) and not isinstance(x, bool) and _f(v) == float(x)):
            return i
    raise KeyError((h, k, v))

def _f(v):
    try:
        return float(v)
    except ValueError:
        return None

PYA = {}                                   # AP-1c: active-year ratio from QC re-evaluation (only exactly reproduced runs)
for fn in sorted((ROOT / "results").glob("pya_*.csv")):
    for q in csv.DictReader(open(fn)):
        if q["reproduced"] == "1":
            PYA[q["id"]] = (float(q["pya"]), float(q["s"]), float(q["py"]))   # valid only for the engine state it reproduced
AP1D = {}                                  # AP-1d: eligibility-based years criterion (results/ap1c_audit_detail.csv, QC YRS runs)
_ad = ROOT / "results" / "ap1c_audit_detail.csv"
if _ad.exists():
    for q in csv.DictReader(open(_ad)):
        if q["SWE12_S"] not in ("", "None"):
            AP1D[q["id"]] = (int(q["pass_ELIG"]) == 1 and int(q["nE"]) >= 8, float(q["SWE12_S"]))
out = []
for (h, u, dr), rs in groups.items():
    keys = list(grid_of(h, u))
    pos = [tuple(gidx(h, k, r["p_" + k], u) for k in keys) for r in rs]
    for r, p in zip(rs, pos):
        nb = [q["s"] for q, pp in zip(rs, pos) if pp != p and all(abs(a - b) <= 1 for a, b in zip(p, pp))]
        r["plateau"] = float(np.nanmedian(nb)) if nb else np.nan
        r["n_nb"] = len(nb)
        pq = PYA.get(r["id"])
        same = pq is not None and abs(pq[1] - r["s"]) < 1e-9 and abs(pq[2] - r["py"]) < 1e-9
        r["ap1c"] = int(not r["py"] >= 0.55 and same and pq[0] >= 0.55)      # AP-1c tag (audit pending; same engine state only)
        crit = {"S>=0.5": r["s"] >= 0.5, "trades>=100": r["n"] >= 100, "years>=55%": r["py"] >= 0.55,
                "S2x>0": r["s2"] > 0, "plateau>=0.3": (r["plateau"] >= 0.3) if nb else False,
                "appraisal>=0.3": r["a"] >= 0.3}
        r["pass"] = int(all(crit.values()))                 # AP-1 (+AP-1a) as registered: never changed by AP-1c
        r["pass_ap1c"] = int(not r["pass"] and r["ap1c"] and all(v for k, v in crit.items() if k != "years>=55%"))
        ad = AP1D.get(r["id"])                   # only for the engine state the audit evaluated (same S)
        r["pass_ap1d"] = int(not r["pass"] and ad is not None and ad[0] and abs(ad[1] - r["s"]) < 1e-9
                             and all(v for k, v in crit.items() if k != "years>=55%"))
        r["n_crit"] = sum(crit.values())
        out.append(r)
fields = ["id", "hash", "h", "u", "dir"] + sorted(k for k in {k for r in out for k in r} if k.startswith("p_")) + ["s", "s2", "n", "py", "ar", "dd", "a", "plateau", "n_nb", "n_crit", "ap1c", "pass", "pass_ap1c", "pass_ap1d"]
with open(ROOT / "results" / "screen_DISC.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader(); w.writerows(out)
S = np.array([r["s"] for r in out])
print(f"configs {len(out)}  valid {np.isfinite(S).sum()}  median S {np.nanmedian(S):.3f}  share S>=0.5 {np.nanmean(S >= 0.5):.3f}  gate-S pass {sum(r['pass'] for r in out)}")
print("by hypothesis/universe/dir: n, best S, median S, pass")
for key in sorted(groups):
    rs = groups[key]; s = np.array([r["s"] for r in rs])
    print(f"  {key[0]} {key[1]:3s} {int(key[2]):+d}: n {len(rs):3d} best {np.nanmax(s):5.2f} med {np.nanmedian(s):5.2f} pass {sum(r['pass'] for r in rs)}")
