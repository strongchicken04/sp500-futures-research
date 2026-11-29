#!/usr/bin/env python3
"""Combine the finalist order-level LEAN runs (whole-period RECF0-3 and segmented RECF4s*/RECF5s*) into one table.
Segments are combined exactly from their sufficient statistics (n, sum L, sum L^2, sum E, sum E^2, sum L*E).
Execution confirmation only (holdout already used): not strategy evidence. Writes results/reconciliation_finalists.txt."""
import json, math, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
raw = (ROOT / "results" / "qc_tests_raw.txt").read_text()
blocks = {b.split(" ")[0]: b for b in re.split(r"(?m)^### SWING ", raw)[1:]}
cases = json.loads((ROOT / "registry" / "recon_finalists.json").read_text())
segs = json.loads((ROOT / "registry" / "recon_finalists_segments.json").read_text())


def stats(b):
    return dict(re.findall(r"(?m)^([RQ] [A-Za-z0-9]+|ERR) = (.*)$", b))


def comb(rows, ann):
    n = sum(r[0] for r in rows)
    if n < 60:
        return None
    sL, sL2, sE, sE2, sLE = (sum(r[i] for r in rows) for i in range(1, 6))
    mL, mE = sL / n, sE / n
    vL, vE = sL2 / n - mL ** 2, sE2 / n - mE ** 2
    cov = sLE / n - mL * mE
    return {"n": n, "SL": mL / math.sqrt(vL) * math.sqrt(ann) if vL > 0 else float("nan"),
            "SE": mE / math.sqrt(vE) * math.sqrt(ann) if vE > 0 else float("nan"),
            "corr": cov / math.sqrt(vL * vE) if vL > 0 and vE > 0 else float("nan"), "sumL": sL, "sumE": sE}


L = ["FINALIST ORDER-LEVEL LEAN BACKTESTS vs ENGINE (execution confirmation; holdout already used; not strategy evidence)",
     "Streams = SUM of instrument streams (each instrument sized on the same constant base); windows DISC / VAL / HOLD.", ""]
for c in cases:
    lab = c["label"]
    ann = 365.0 if c["kind"] == "crypto" else 252.0
    sg = [s["label"] for s in segs if s["segment_of"] == lab]
    head = blocks.get(lab, "").splitlines()[0] if lab in blocks else "missing"
    if sg:
        status = []
        per = {}
        mism = []
        for s in sg:
            b = blocks.get(s)
            if not b:
                status.append(f"{s}: missing"); continue
            h = b.splitlines()[0]
            ok = "| VALID |" in h and "exceeded maximum number of orders" not in b
            status.append(f"{s}: {'OK' if ok else 'INVALID/PARTIAL'}")
            st = stats(b)
            if "R online" in st:
                mism.append(st["R online"].split("|")[0].replace("online(trailing 900 bars)-vs-offline target mismatches", "").strip())
            if not ok:
                continue
            for k, v in st.items():
                if k.startswith("Q "):
                    per.setdefault(k[2:], []).append([float(x) for x in v.split(",")])
        L.append(f"{lab} {c['reg']} {c['cls']} {json.dumps(c['cfg'])} | segmented: " + ", ".join(status))
        L.append(f"   online-vs-offline mismatches per segment: {'; '.join(mism)}")
        for wn in ("DISC", "VAL", "HOLD"):
            r = comb(per.get(wn, []), ann)
            if r:
                L.append(f"   {wn}: Sharpe LEAN {r['SL']:.2f} engine {r['SE']:.2f} | sum LEAN {r['sumL']:.3f} engine {r['sumE']:.3f} | corr {r['corr']:.3f} | days {int(r['n'])}")
    else:
        b = blocks.get(lab, "")
        st = stats(b)
        L.append(f"{lab} {c['reg']} {c['cls']} {json.dumps(c['cfg'])} | {head[head.find('|') + 1:][:60]}")
        if "R online" in st:
            L.append("   " + st["R online"])
        for wn in ("DISC", "VAL", "HOLD"):
            if f"R {wn}" in st:
                L.append(f"   {wn}: {st['R ' + wn]}")
    L.append("")
(ROOT / "results" / "reconciliation_finalists.txt").write_text("\n".join(L) + "\n")
print("\n".join(L))

# ---- U-EQ candidate (H033 EQ): segments RECEQ1b-3b = VAL 2018-2023, RECEQ4b = HOLD 2024-2026 (PP-1b holdout already run)
eq = []
for lab, wn in (("RECEQ1b", "VAL"), ("RECEQ2b", "VAL"), ("RECEQ3b", "VAL"), ("RECEQ4b", "HOLD")):
    b = blocks.get(lab)
    if not b:
        eq.append((lab, wn, None, "missing")); continue
    st = stats(b)
    ok = "| VALID |" in b.splitlines()[0] and "exceeded maximum number of orders" not in b and "Q seg" in st
    eq.append((lab, wn, [float(x) for x in st["Q seg"].split(",")] if ok else None, st.get("R online", "")))
L2 = ["H033 EQ (code H032, v=0.6, H=10) order-level LEAN vs engine, PIT universe top-500:"]
for lab, wn, q, on in eq:
    L2.append(f"   {lab} ({wn}): {on}")
for wn in ("VAL", "HOLD"):
    r = comb([q for _, w, q, _ in eq if w == wn and q], 252.0)
    if r:
        L2.append(f"   {wn}: Sharpe LEAN {r['SL']:.2f} engine {r['SE']:.2f} | sum LEAN {r['sumL']:.3f} engine {r['sumE']:.3f} | corr {r['corr']:.3f} | days {int(r['n'])}")
with open(ROOT / "results" / "reconciliation_finalists.txt", "a") as fh:
    fh.write("\n".join(L2) + "\n")
print("\n".join(L2))
