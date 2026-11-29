#!/usr/bin/env python3
"""Compare the QC PARITY run with the identical local computation (infrastructure test, not an experiment).
Usage: parity_check.py RAWFILE LABEL"""
import sys, re, json, hashlib, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qc")); sys.path.insert(0, str(ROOT / "tools"))
from sw_parity import parity_universe, parity_configs, WIN
from sw_run import run_universe
from sw_lib import encode_txt
from grids import configs

raw, label = sys.argv[1], sys.argv[2]
blk = [b for b in re.split(r"(?m)^### SWING ", pathlib.Path(raw).read_text()) if b.startswith(label + " ")][-1]
st = dict(re.findall(r"(?m)^([A-Z]\d\d+|M [a-z]+|ERR) = (.*)$", blk))
insts, aux = parity_universe()
cf = parity_configs(configs)
res, info, (PG, PK, alld, ACT) = run_universe(insts, cf, WIN, aux=aux)
loc = []
for i in range(len(cf)):
    v = res["VAL"]; vs = "NA" if not np.isfinite(v["s"][i]) else str(int(round(v["s"][i] * 100)))
    loc.append(encode_txt(res["DISC"], i) + "|" + vs + "," + str(int(v["n"][i])))
qc = ";".join(st[k] for k in sorted(k for k in st if re.fullmatch(r"Z\d\d", k))).split(";")
sha = hashlib.sha1(json.dumps(cf, sort_keys=True).encode()).hexdigest()[:12]
data_sha = hashlib.sha1(np.concatenate([x["c"] for x in insts]).round(10).tobytes()).hexdigest()[:12]
out = [f"PARITY {label}: QC header {blk.splitlines()[0]}", f"QC  {st.get('M batch')} | {st.get('M ver')}",
       f"LOC PARITY n {len(cf)} cfgsha {sha} datasha {data_sha} | python {sys.version.split()[0]} numpy {np.__version__} pandas {pd.__version__}"]
same = sum(a == b for a, b in zip(loc, qc))
diff = [(i, cf[i]["h"], a, b) for i, (a, b) in enumerate(zip(loc, qc)) if a != b]
out.append(f"records compared {min(len(loc), len(qc))} (local {len(loc)}, QC {len(qc)}): identical {same}, different {len(diff)}")
for d in diff[:20]:
    out.append(f"  diff {d}")
for k in sorted(k for k in st if k.startswith("X")):
    j = int(k[1:]); a = st[k].split(",")
    l = [f"{PG[j].sum():.12e}", f"{(PG[j] ** 2).sum():.12e}", f"{PK[j].sum():.12e}"]
    rel = max(abs(float(x) - float(y)) / max(abs(float(y)), 1e-300) for x, y in zip(a, l))
    out.append(f"stream checksum cfg {j} ({cf[j]['h']}): QC {a} | local {l} | max rel diff {rel:.2e}")
if "ERR" in st:
    out.append("QC ERR " + st["ERR"])
txt = "\n".join(out)
(ROOT / "results" / f"parity_{label}.txt").write_text(txt + "\n")
print(txt)
