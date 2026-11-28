#!/usr/bin/env python3
"""Ingest one collected batch block: verify the configuration hash, decode the per-config records, write
results/batches/<B>_DISC.csv and append COMPLETED / FAILED rows to registry/experiments.csv.
Usage: ingest.py BATCH RAWFILE"""
import csv, json, re, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qc"))
from sw_lib import decode62

def main():
    B, raw = sys.argv[1], sys.argv[2]
    meta = json.loads((ROOT / "registry" / "batches" / f"{B}.json").read_text())
    text = pathlib.Path(raw).read_text()
    blocks = re.split(r"(?m)^### SWING ", text)
    blk = [b for b in blocks if b.startswith(f"{B} ") or b.startswith(f"{B}_")]
    assert blk, "batch block not found"
    blk = blk[-1]
    head = blk.splitlines()[0]
    stats = dict(re.findall(r"(?m)^(Z\d\d|M [a-z0-9]+|ERR) = (.*)$", blk))
    mb = stats.get("M batch", "")
    ok = "VALID" in head and f"sha {meta['sha']} expect {meta['sha']}" in mb
    recs = "".join(stats[k] for k in sorted(k for k in stats if k.startswith("Z")))
    n = len(meta["configs"])
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out = ROOT / "results" / "batches" / f"{B}_DISC.csv"
    keys = ["s", "s2", "n", "py", "ar", "dd", "ex"]
    pkeys = sorted({k for c in meta["configs"] for k in c} - {"id", "hash", "h", "u", "dir"})
    nfail = 0
    with open(out, "w", newline="") as f, open(ROOT / "registry" / "experiments.csv", "a", newline="") as g:
        w = csv.writer(f); w.writerow(["id", "hash", "h", "u", "dir"] + pkeys + keys)
        e = csv.writer(g)
        for i, c in enumerate(meta["configs"]):
            rec = recs[15 * i:15 * i + 15]
            m = decode62(rec) if (ok and len(rec) == 15) else None
            good = m is not None and m["s"] == m["s"]
            nfail += not good
            w.writerow([c["id"], c["hash"], c["h"], c["u"], c["dir"]] + [c.get(k, "") for k in pkeys] +
                       ([m[k] for k in keys] if m else [""] * len(keys)))
            e.writerow([c["id"], c["h"], "", meta["engine"], c["hash"], f"U-{c['u']}", c["u"], "long" if c["dir"] > 0 else "short",
                        "D", "", "", "", "", "", "DISC", "", "", meta["cost_model"], "", "", "", now,
                        "COMPLETED" if good else "FAILED", str(out.relative_to(ROOT)), "" if good else "no valid record",
                        f"batch {B} status update"])
    print(B, "valid run" if ok else "INVALID RUN", "configs", n, "failed", nfail, "->", out)
    print(mb); [print(k, "=", v) for k, v in stats.items() if not k.startswith("Z") and k != "M batch"]

if __name__ == "__main__":
    main()
