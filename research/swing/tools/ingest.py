#!/usr/bin/env python3
"""Ingest one collected batch block: verify the configuration hash, decode the per-config records, write
results/batches/<B>_DISC.csv and append COMPLETED / FAILED rows to registry/experiments.csv.
Usage: ingest.py BATCH RAWFILE"""
import csv, json, re, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qc"))
from sw_lib import decode_txt

def main():
    B, raw = sys.argv[1], sys.argv[2]
    meta = json.loads((ROOT / "registry" / "batches" / f"{B}.json").read_text())
    text = pathlib.Path(raw).read_text()
    blocks = re.split(r"(?m)^### SWING ", text)
    rev = next((a for a in sys.argv[3:] if a.startswith("reeval")), None)     # reeval -> E, reeval2 -> E2
    reeval = rev is not None
    norows = "norows" in sys.argv[3:]          # rebuild the results CSV only (no registry rows)
    allruns = json.loads((ROOT / "registry" / "batches" / f"{B}_runs.json").read_text())
    want = B + ("E" + rev[6:] if reeval else "")
    runs = [r for r in allruns if r.get("label", B) == want][-1]["parts"]
    lo0 = meta["slice"][0]
    recs = [None] * len(meta["configs"])
    ok = True
    info = []
    for lab, a, z, sha in runs:
        blk = [b for b in blocks if b.startswith(f"{lab} ")]
        if not blk:
            ok = False; info.append(f"{lab}: missing"); continue
        blk = blk[-1]
        stats = dict(re.findall(r"(?m)^(Z\d\d|M [a-z0-9]+|ERR) = (.*)$", blk))
        rr = ";".join(stats[k] for k in sorted(k for k in stats if k.startswith("Z"))).split(";")
        good = "VALID" in blk.splitlines()[0] and f"sha {sha} expect {sha}" in stats.get("M batch", "") and len(rr) == z - a
        info.append(f"{lab}: {'OK' if good else 'BAD'} recs {len(rr)}/{z - a} | {stats.get('M time', '')} | {stats.get('ERR', '')}")
        if good:
            for i, r in enumerate(rr):
                recs[a - lo0 + i] = r
        ok &= good
    n = len(meta["configs"])
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out = ROOT / "results" / "batches" / f"{want}_DISC.csv"
    keys = ["s", "s2", "n", "py", "ar", "dd", "a"]
    pkeys = sorted({k for c in meta["configs"] for k in c} - {"id", "hash", "h", "u", "dir"})
    nfail = 0
    with open(out, "w", newline="") as f, open(ROOT / "registry" / ("experiments.csv" if not norows else "experiments_rebuild_scratch.csv"), "a", newline="") as g:
        w = csv.writer(f); w.writerow(["id", "hash", "h", "u", "dir"] + ["p_" + k for k in pkeys] + keys)
        e = csv.writer(g)
        for i, c in enumerate(meta["configs"]):
            rec = recs[i]
            m = decode_txt(rec) if rec else None
            good = m is not None and (m["s"] == m["s"] or m["n"] == 0)     # zero-trade configs are COMPLETED
            nfail += not good
            w.writerow([c["id"], c["hash"], c["h"], c["u"], c["dir"]] + [c.get(k, "") for k in pkeys] +
                       ([m.get(k, "") for k in keys] if m else [""] * len(keys)))
            if reeval or norows:
                continue
            e.writerow([c["id"], c["h"], "", meta["engine"], c["hash"], f"U-{c['u']}", c["u"], "long" if c["dir"] > 0 else "short",
                        "D", "", "", "", "", "", "DISC", "", "", meta["cost_model"], "", "", "", now,
                        "COMPLETED" if good else "FAILED", str(out.relative_to(ROOT)), "" if good else "no valid record",
                        f"batch {B} status update"])
    print(B, "all parts valid" if ok else "SOME PARTS INVALID", "configs", n, "failed", nfail, "->", out)
    print("\n".join(info))

if __name__ == "__main__":
    main()
