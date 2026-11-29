#!/usr/bin/env python3
"""AP-1c independent audit (QC evidence). Aggregates only; all security-level work stays inside QC.
  ap1c_audit.py build   -> registry/batches/AP1C_audit.json + qc/build/main_YRS*.py
                           YRS1  detail: every configuration that meets all gate-S criteria except the years criterion,
                                 in the original SWE-1.1 snapshot (the 14) and in the current SWE-1.2 screen (non-EQ)
                           YRS2a/b stratified random sample (seed 20261129) of daily configurations, 40 per universe:
                                 FUT ETF | FX CRY PERP
                           YRS3  hourly-module sample (30), YRS4 15-minute sample (20), YRS5 EQ (sample 30 + EQ detail)
  ap1c_audit.py parse RAW -> results/ap1c_years.json (per-config summaries + per-year tables)"""
import csv, glob, hashlib, json, random, re, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from grids import configs
from make_batch import cfg_hash
f = lambda x: float(x) if x not in ("", "nan", None) else float("nan")
HR = {"R042", "R043", "R058", "H090"}; M15 = {"H073", "H074", "H075"}


def py_only(path):
    out = []
    for r in csv.DictReader(open(path)):
        s, s2, n, py, a, pl = (f(r[k]) for k in ("s", "s2", "n", "py", "a", "plateau"))
        if s >= 0.5 and n >= 100 and s2 > 0 and a >= 0.3 and pl >= 0.3 and not py >= 0.55:
            out.append(r)
    return out


def build_main(label, cfgs, detail, eq):
    sha = hashlib.sha1(json.dumps(cfgs, sort_keys=True).encode()).hexdigest()[:12]
    src = (ROOT / "qc" / ("sw_eq_main.py" if eq else "sw_main.py")).read_text()
    src = src.replace('BATCH = "__BATCH__"', f'BATCH = "{label}"').replace('CFG_SHA = "__SHA__"', f'CFG_SHA = "{sha}"')
    allc = configs()
    idx = [allc.index(c) for c in cfgs]                      # configs() is append-only: indices are stable
    inj = "from grids import configs as _cfgs\nFROZEN = [_cfgs()[i] for i in " + json.dumps(idx) + "]"
    src = src.replace('MODE = "SCREEN"', 'MODE = "YRS"').replace("FROZEN = []", inj)
    src = src.replace("DETAIL = []", "DETAIL = " + json.dumps(detail))
    (ROOT / "qc" / "build" / f"main_{label}.py").write_text(src)
    return sha


def build():
    hmap = {cfg_hash(c, "SCREEN"): c for c in configs()}
    orig = py_only(ROOT / "results" / "gateS_AP1_snapshot_SWE11_2026-11-29.csv")
    cur = py_only(ROOT / "results" / "screen_DISC.csv")
    tag = {}
    for r in orig:
        tag.setdefault(r["hash"], set()).add("orig14")
    for r in cur:
        tag.setdefault(r["hash"], set()).add("swe12")
    det = [h for h in tag]
    det_ne = [h for h in det if hmap[h]["u"] != "EQ"]
    det_eq = [h for h in det if hmap[h]["u"] == "EQ"]
    rows = list(csv.DictReader(open(ROOT / "results" / "screen_DISC.csv")))
    rnd = random.Random(20261129)
    def sample(pred, n):
        pool = sorted(r["hash"] for r in rows if pred(r) and r["hash"] not in tag and r["hash"] in hmap)
        return rnd.sample(pool, min(n, len(pool)))
    daily = lambda u: (lambda r: r["u"] == u and r["h"] not in HR | M15)
    S = {u: sample(daily(u), 40) for u in ("FUT", "ETF", "FX", "CRY", "PERP")}
    S["HR"] = sample(lambda r: r["h"] in HR, 30)
    S["M15"] = sample(lambda r: r["h"] in M15, 20)
    S["EQ"] = sample(lambda r: r["u"] == "EQ", 30)
    runs = {"YRS1b": (det_ne, list(range(len(det_ne))), False),
            "YRS2a": (S["FUT"] + S["ETF"], [], False), "YRS2b": (S["FX"] + S["CRY"] + S["PERP"], [], False),
            "YRS3": (S["HR"], [], False), "YRS4": (S["M15"], [], False),
            "YRS5": (det_eq + S["EQ"], list(range(len(det_eq))), True)}
    meta = {"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seed": 20261129, "tags": {h: sorted(v) for h, v in tag.items()},
            "strata": {k: v for k, v in S.items()}, "runs": {}}
    for lab, (hs, detail, eq) in runs.items():
        cfgs = [hmap[h] for h in hs]
        sha = build_main(lab, cfgs, detail, eq)
        meta["runs"][lab] = {"hashes": hs, "detail": detail, "eq": eq, "sha": sha}
        print(lab, len(cfgs), "configs, detail", len(detail), "sha", sha)
    (ROOT / "registry" / "batches" / "AP1C_audit.json").write_text(json.dumps(meta, indent=1))


def parse(raw):
    meta = json.loads((ROOT / "registry" / "batches" / "AP1C_audit.json").read_text())
    text = pathlib.Path(raw).read_text()
    out = {"runs": {}, "configs": {}}
    hmap = {cfg_hash(c, "SCREEN"): c for c in configs()}
    for lab, R in meta["runs"].items():
        blks = [b for b in re.split(r"(?m)^### SWING ", text) if b.startswith(lab + " ")]
        if not blks:
            out["runs"][lab] = "missing"; continue
        b = blks[-1]
        st = dict(re.findall(r"(?m)^([A-Z]\d\d|M [A-Za-z0-9 ]+|ERR) = (.*)$", b))
        ok = "| VALID |" in b.splitlines()[0] and f"sha {R['sha']} expect {R['sha']}" in st.get("M batch", "")
        out["runs"][lab] = {"valid": ok, "head": b.splitlines()[0][:120], "err": st.get("ERR", "")}
        ch = [st[k] for k in sorted(k for k in st if re.match(r"Y\d\d", k))]
        sep = ch.index("#") if "#" in ch else len(ch)
        recs = ";".join(ch[:sep]).split(";")
        dets = ";".join(ch[sep + 1:]).split(";") if sep < len(ch) else []
        detd = {}
        for d in dets:
            if ":" not in d:
                continue
            i, body = d.split(":", 1)
            if " " in body:                        # first YRS1 format (one item per config; truncated by QC at 200 chars)
                continue
            detd.setdefault(int(i), []).append(tuple(int(v) for v in body.split(":")))
        for rec in recs:
            if ":" not in rec:
                continue
            i, body = rec.split(":", 1)
            i = int(i)
            h = R["hashes"][i]
            c = {"run": lab, "cfg": hmap[h], "valid_run": ok, "tags": meta["tags"].get(h, [])}
            if body != "NA":
                head, *parts = body.split("|")
                s, py = head.split(",")
                c["s"] = int(s) / 100 if s != "NA" else None
                c["py"] = int(py) / 100
                names = ["Y", "A1", "A20", "E1", "Em"]
                for nm, p in zip(names, parts):
                    n, pos = (int(x) for x in p.split(","))
                    c["n" + nm], c["pos" + nm] = n, pos
            if i in detd:
                c["years"] = detd[i]          # (yy, net return bp, exposed days, days >=1 tradable, days >= m_required tradable)
            out["configs"][h] = c
    (ROOT / "results" / "ap1c_years.json").write_text(json.dumps(out, indent=1))
    print({k: (v if isinstance(v, str) else v["valid"]) for k, v in out["runs"].items()}, "configs", len(out["configs"]))


if __name__ == "__main__":
    {"build": build, "parse": lambda: parse(sys.argv[2])}[sys.argv[1]]()
