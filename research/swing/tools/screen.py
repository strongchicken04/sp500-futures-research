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
files = sorted(glob.glob(str(ROOT / "results" / "batches" / "B*_DISC.csv")), key=lambda f: (pathlib.Path(f).stem.replace("E_", "_~"),))
for f in files:
    for r in csv.DictReader(open(f)):
        byhash[r["hash"]] = r
rows = list(byhash.values())
for r in rows:
    for k in ("s", "s2", "n", "py", "ar", "dd", "a"):
        r[k] = float(r[k]) if r.get(k) not in ("", None) else np.nan
groups = {}
for r in rows:
    groups.setdefault((r["h"], r["u"], r["dir"]), []).append(r)

def gidx(h, k, v):
    vals = G[h][0][k]
    for i, x in enumerate(vals):
        if str(x) == str(v) or (isinstance(x, (int, float)) and not isinstance(x, bool) and _f(v) == float(x)):
            return i
    raise KeyError((h, k, v))

def _f(v):
    try:
        return float(v)
    except ValueError:
        return None

out = []
for (h, u, dr), rs in groups.items():
    keys = list(G[h][0])
    pos = [tuple(gidx(h, k, r["p_" + k]) for k in keys) for r in rs]
    for r, p in zip(rs, pos):
        nb = [q["s"] for q, pp in zip(rs, pos) if pp != p and all(abs(a - b) <= 1 for a, b in zip(p, pp))]
        r["plateau"] = float(np.nanmedian(nb)) if nb else np.nan
        r["n_nb"] = len(nb)
        crit = {"S>=0.5": r["s"] >= 0.5, "trades>=100": r["n"] >= 100, "years>=55%": r["py"] >= 0.55,
                "S2x>0": r["s2"] > 0, "plateau>=0.3": (r["plateau"] >= 0.3) if nb else False,
                "appraisal>=0.3": r["a"] >= 0.3}
        r["pass"] = int(all(crit.values()))
        r["n_crit"] = sum(crit.values())
        out.append(r)
fields = ["id", "hash", "h", "u", "dir"] + sorted(k for k in {k for r in out for k in r} if k.startswith("p_")) + ["s", "s2", "n", "py", "ar", "dd", "a", "plateau", "n_nb", "n_crit", "pass"]
with open(ROOT / "results" / "screen_DISC.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader(); w.writerows(out)
S = np.array([r["s"] for r in out])
print(f"configs {len(out)}  valid {np.isfinite(S).sum()}  median S {np.nanmedian(S):.3f}  share S>=0.5 {np.nanmean(S >= 0.5):.3f}  gate-S pass {sum(r['pass'] for r in out)}")
print("by hypothesis/universe/dir: n, best S, median S, pass")
for key in sorted(groups):
    rs = groups[key]; s = np.array([r["s"] for r in rs])
    print(f"  {key[0]} {key[1]:3s} {int(key[2]):+d}: n {len(rs):3d} best {np.nanmax(s):5.2f} med {np.nanmedian(s):5.2f} pass {sum(r['pass'] for r in rs)}")
