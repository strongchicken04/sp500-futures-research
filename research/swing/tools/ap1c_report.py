#!/usr/bin/env python3
"""AP-1c audit tables from QC outputs (results/ap1c_years.json from YRS runs, PYA1, the immutable AP-1 snapshot and
the current screen). Writes results/ap1c_audit_tables.txt and results/ap1c_audit_detail.csv.
Year-criterion definitions (all with the registered 55 % threshold):
  ORIG  positive years / window years                                         (AP-1)
  AP1C  positive years / years with >= 1 exposed day                           (AP-1c as registered)
  A20   positive years with >= 20 exposed days / years with >= 20 exposed days (exposure-threshold variant)
  ELIG  positive eligible years / eligible years; eligible = >= 126 window days on which the configuration has
        >= m_required tradable instruments (sw_run.m_required: 6 market-neutral, 2 x top for top-n rankings, else 1)
        (signal-independent)"""
import csv, json, sys, pathlib, statistics as stt
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from id_map import reg
MN = {"H076", "H077", "H078", "H079", "H083", "H084", "H085", "H086", "H087"}
f = lambda x: float(x) if x not in ("", "nan", None) else float("nan")


def is_mn(c):
    return c["h"] in MN or (c["h"] == "H082" and c.get("mode") == "XS")


def rules(c):
    e = "Em"
    def r(n, p):
        return (p / n if n else float("nan")), n, p
    return {"ORIG": r(c["nY"], c["posY"]), "AP1C": r(c["nA1"], c["posA1"]), "A20": r(c["nA20"], c["posA20"]), "ELIG": r(c["n" + e], c["pos" + e]), "elig_col": e}


def main():
    Y = json.loads((ROOT / "results" / "ap1c_years.json").read_text())
    snap = {r["hash"]: r for r in csv.DictReader(open(ROOT / "results" / "gateS_AP1_snapshot_SWE11_2026-11-29.csv"))}
    cur = {r["hash"]: r for r in csv.DictReader(open(ROOT / "results" / "screen_DISC.csv"))}
    pya = {}
    for fn in sorted((ROOT / "results").glob("pya_*.csv")):
        for q in csv.DictReader(open(fn)):
            pya[q["id"]] = q
    L = ["AP-1c AUDIT TABLES (QC evidence: runs YRS1-YRS5 in results/qc_validate_raw.txt; PYA1; snapshot; screen)", ""]
    L.append("Run validity: " + ", ".join(f"{k} {'VALID' if isinstance(v, dict) and v['valid'] else v if isinstance(v, str) else 'INVALID'}" for k, v in Y["runs"].items()))
    L.append("")
    # ---- T1: affected configurations side by side
    L.append("T1. Configurations meeting every gate-S criterion except the years criterion (tags: orig14 = SWE-1.1 snapshot, swe12 = current screen)")
    hdr = ["id", "reg", "u", "dir", "params", "tags", "SWE11_S", "SWE11_py", "SWE11_gateS", "PYA1_pya", "PYA1_nya", "SWE12_S", "ORIG", "AP1C", "A20", "ELIG",
           "nY", "nA1", "nE", "pass_ORIG", "pass_AP1C", "pass_A20", "pass_ELIG", "ELIG>=5", "ELIG>=8", "ELIG>=10", "ELIG>=12", "other_crit_SWE12"]
    rows = []
    for h, c in Y["configs"].items():
        if not c.get("tags") or "nY" not in c:
            continue
        s0 = snap.get(h, {}); s1 = cur.get(h, {})
        R = rules(c)
        cfg = c["cfg"]
        oth = ""
        if s1:
            s, s2, n, a, pl = (f(s1[k]) for k in ("s", "s2", "n", "a", "plateau"))
            oth = "yes" if (s >= 0.5 and n >= 100 and s2 > 0 and a >= 0.3 and pl >= 0.3) else "no"
        nE = R["ELIG"][1]
        el = R["ELIG"][0]
        row = {"id": s0.get("id") or s1.get("id"), "reg": reg(cfg["h"], cfg.get("base"), cfg.get("ver")), "u": cfg["u"], "dir": cfg["dir"],
               "params": ";".join(f"{k}={v}" for k, v in cfg.items() if k not in ("h", "u", "dir")), "tags": "+".join(c["tags"]),
               "SWE11_S": s0.get("s", ""), "SWE11_py": s0.get("py", ""), "SWE11_gateS": s0.get("pass", ""),
               "PYA1_pya": pya.get(s0.get("id", ""), {}).get("pya", ""), "PYA1_nya": pya.get(s0.get("id", ""), {}).get("nya", ""),
               "SWE12_S": c.get("s"), "ORIG": round(R["ORIG"][0], 3), "AP1C": round(R["AP1C"][0], 3), "A20": round(R["A20"][0], 3), "ELIG": round(el, 3),
               "nY": R["ORIG"][1], "nA1": R["AP1C"][1], "nE": nE,
               "pass_ORIG": int(R["ORIG"][0] >= 0.55), "pass_AP1C": int(R["AP1C"][0] >= 0.55), "pass_A20": int(R["A20"][0] >= 0.55), "pass_ELIG": int(el >= 0.55),
               **{f"ELIG>={m}": int(el >= 0.55 and nE >= m) for m in (5, 8, 10, 12)}, "other_crit_SWE12": oth}
        rows.append(row)
    rows.sort(key=lambda r: (r["u"], r["reg"], r["id"] or ""))
    with open(ROOT / "results" / "ap1c_audit_detail.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=hdr); w.writeheader(); w.writerows(rows)
    L.append(" | ".join(hdr))
    for r in rows:
        L.append(" | ".join(str(r[k]) for k in hdr))
    L.append("")
    tot = lambda k: sum(r[k] for r in rows)
    L.append(f"Counts over {len(rows)} configurations: pass years ORIG {tot('pass_ORIG')}, AP1C {tot('pass_AP1C')}, A20 {tot('pass_A20')}, ELIG {tot('pass_ELIG')}; "
             f"ELIG with >= 5/8/10/12 eligible years: {tot('ELIG>=5')}/{tot('ELIG>=8')}/{tot('ELIG>=10')}/{tot('ELIG>=12')}")
    full = [r for r in rows if r["other_crit_SWE12"] == "yes"]
    L.append(f"Of these, meeting every other gate-S criterion under SWE-1.2: {len(full)}; of which pass years ORIG {sum(r['pass_ORIG'] for r in full)}, "
             f"AP1C {sum(r['pass_AP1C'] for r in full)}, ELIG {sum(r['pass_ELIG'] for r in full)}, ELIG>=10 {sum(r['ELIG>=10'] for r in full)}")
    L.append("")
    # ---- T2: bias by stratum (random sample, untagged)
    L.append("T2. Stratified random sample (seed 20261129, untagged configurations): who gains from each denominator?")
    L.append("stratum | n | mean nY | mean nA1 | mean nE | data-inactive yrs (nY-nE)/nY | choice-inactive yrs (nE-nA1)/nY | uplift AP1C-ORIG | uplift ELIG-ORIG | flips FAIL->PASS AP1C / ELIG | flips with S>=0.5 AP1C / ELIG")
    strata = {}
    for h, c in Y["configs"].items():
        if c.get("tags") or "nY" not in c:
            continue
        st = "HR" if c["cfg"]["h"] in ("R042", "R043", "R058") else "M15" if c["cfg"]["h"] in ("H073", "H074", "H075") else c["cfg"]["u"]
        strata.setdefault(st, []).append(c)
    allc = []
    for st, cs in sorted(strata.items()):
        X = []
        for c in cs:
            R = rules(c)
            if not c["nY"]:
                continue
            X.append((c, R))
        allc += X
        if not X:
            continue
        mean = lambda v: stt.mean(v) if v else float("nan")
        ny = [R["ORIG"][1] for _, R in X]; na = [R["AP1C"][1] for _, R in X]; ne = [R["ELIG"][1] for _, R in X]
        dI = mean([(R["ORIG"][1] - R["ELIG"][1]) / R["ORIG"][1] for _, R in X])
        cI = mean([(R["ELIG"][1] - R["AP1C"][1]) / R["ORIG"][1] for _, R in X])
        upA = [R["AP1C"][0] - R["ORIG"][0] for _, R in X if R["AP1C"][1]]
        upE = [R["ELIG"][0] - R["ORIG"][0] for _, R in X if R["ELIG"][1]]
        fA = sum(R["ORIG"][0] < 0.55 <= R["AP1C"][0] for _, R in X); fE = sum(R["ORIG"][0] < 0.55 <= R["ELIG"][0] for _, R in X)
        gA = sum(R["ORIG"][0] < 0.55 <= R["AP1C"][0] and (c.get("s") or -9) >= 0.5 for c, R in X)
        gE = sum(R["ORIG"][0] < 0.55 <= R["ELIG"][0] and (c.get("s") or -9) >= 0.5 for c, R in X)
        L.append(f"{st} | {len(X)} | {mean(ny):.1f} | {mean(na):.1f} | {mean(ne):.1f} | {dI:.3f} | {cI:+.3f} | {mean(upA):+.3f} | {mean(upE):+.3f} | {fA} / {fE} | {gA} / {gE}")
    L.append("")
    # ---- T3: decomposition of the AP-1c uplift into data-driven and choice-driven inactivity
    dd = [(R["ORIG"][1] - R["ELIG"][1], R["ELIG"][1] - R["AP1C"][1], R["AP1C"][0] - R["ORIG"][0]) for c, R in allc if R["AP1C"][1] and R["ELIG"][1]]
    if len(dd) > 3:
        import numpy as np
        D = np.array(dd, dtype=float)
        cd = np.corrcoef(D[:, 0], D[:, 2])[0, 1] if D[:, 0].std() > 0 else float("nan")
        cc = np.corrcoef(D[:, 1], D[:, 2])[0, 1] if D[:, 1].std() > 0 else float("nan")
        L.append(f"T3. Sample n={len(D)}: corr(AP1C uplift, data-inactive years) {cd:.2f}; corr(AP1C uplift, choice-inactive years) {cc:.2f}; "
                 f"configs with any choice-inactive years {int((D[:, 1] > 0).sum())}; mean choice-inactive years among them {D[D[:, 1] > 0, 1].mean() if (D[:, 1] > 0).any() else 0:.1f}")
    (ROOT / "results" / "ap1c_audit_tables.txt").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
