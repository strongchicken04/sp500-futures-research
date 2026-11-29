#!/usr/bin/env python3
"""AP-1c: re-evaluate in QC the configurations that meet every gate-S criterion except the years criterion.
  pya.py build LABEL   -> registry/batches/<LABEL>_pya.json + qc/build/main_<LABEL>.py (mode PYA, explicit configs)
  pya.py parse LABEL RAW -> checks exact reproduction of the screen statistics, writes results/pya_<LABEL>.csv"""
import csv, glob, hashlib, json, math, re, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
f = lambda x: float(x) if x not in ("", "nan", None) else float("nan")


def affected(exclude_eq=True):
    out = []
    for r in csv.DictReader(open(ROOT / "results" / "screen_DISC.csv")):
        s, s2, n, py, a, pl = (f(r[k]) for k in ("s", "s2", "n", "py", "a", "plateau"))
        if s >= 0.5 and n >= 100 and s2 > 0 and a >= 0.3 and pl >= 0.3 and not py >= 0.55:
            if exclude_eq and r["u"] == "EQ":
                continue
            out.append(r)
    return out


def cfg_by_id():
    m = {}
    for b in glob.glob(str(ROOT / "registry" / "batches" / "B[0-9][0-9][0-9].json")):
        for c in json.loads(pathlib.Path(b).read_text())["configs"]:
            m[c["id"]] = c
    return m


def build(label):
    rows = affected()
    m = cfg_by_id()
    items = []
    for r in rows:
        c = dict(m[r["id"]]); cid = c.pop("id"); hs = c.pop("hash")
        items.append({"id": cid, "hash": hs, "cfg": c, "screen": {k: r[k] for k in ("s", "s2", "n", "py", "ar", "dd")}})
    frozen = [it["cfg"] for it in items]
    sha = hashlib.sha1(json.dumps(frozen, sort_keys=True).encode()).hexdigest()[:12]
    src = (ROOT / "qc" / "sw_main.py").read_text()
    src = src.replace('BATCH = "__BATCH__"', f'BATCH = "{label}"').replace('CFG_SHA = "__SHA__"', f'CFG_SHA = "{sha}"')
    src = src.replace('MODE = "SCREEN"', 'MODE = "PYA"').replace("FROZEN = []", "FROZEN = " + json.dumps(frozen))
    (ROOT / "qc" / "build" / f"main_{label}.py").write_text(src)
    (ROOT / "registry" / "batches" / f"{label}_pya.json").write_text(json.dumps({"label": label, "rule": "AP-1c",
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sha": sha, "items": items}, indent=1))
    print(label, len(items), "configs sha", sha)


def parse(label, raw):
    P = json.loads((ROOT / "registry" / "batches" / f"{label}_pya.json").read_text())
    blk = [b for b in re.split(r"(?m)^### SWING ", pathlib.Path(raw).read_text()) if b.startswith(label + " ")][-1]
    st = dict(re.findall(r"(?m)^([A-Z]\d\d|M [A-Za-z0-9 ]+|ERR) = (.*)$", blk))
    head = blk.splitlines()[0]
    ok = "VALID" in head and f"sha {P['sha']} expect {P['sha']}" in st.get("M batch", "")
    recs = ";".join(st[k] for k in sorted(k for k in st if re.match(r"Z\d\d", k))).split(";")
    L = []
    for it, rec in zip(P["items"], recs):
        v = rec.split(",")
        scr = [str(int(round(f(it["screen"][k]) * sc))) for k, sc in (("s", 100), ("s2", 100), ("n", 1), ("py", 100))]
        same = v[:4] == scr
        pya, nya = f(v[-2]), int(v[-1])
        L.append({"id": it["id"], "h": it["cfg"]["h"], "u": it["cfg"]["u"], "dir": it["cfg"]["dir"], "s": f(it["screen"]["s"]),
                  "py": f(it["screen"]["py"]), "pya": pya, "nya": nya, "reproduced": int(same), "years_pass_ap1c": int(pya >= 0.55)})
    with open(ROOT / "results" / f"pya_{label}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(L[0])); w.writeheader(); w.writerows(L)
    print("run", "VALID" if ok else "INVALID", head[:90])
    for r in L:
        print(r)
    print("reproduced", sum(r["reproduced"] for r in L), "of", len(L), "| AP-1c years pass", sum(r["years_pass_ap1c"] for r in L))


if __name__ == "__main__":
    {"build": lambda: build(sys.argv[2]), "parse": lambda: parse(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
