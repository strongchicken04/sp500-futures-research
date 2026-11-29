#!/usr/bin/env python3
"""Gate V (AP-1) for a frozen set: parses the VALIDATE runs (V/W statistics) and the NEFF run, computes the deflated
Sharpe ratio and BH-FDR, assigns classes and writes results/validation_<F>.csv + a text summary.
Usage: validate_report.py F001 [NEFF_LABEL]"""
import csv, json, math, re, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from id_map import reg
EG = 0.5772156649


def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def nppf(p):
    # Acklam's rational approximation (sufficient for DSR thresholds)
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00]
    pl = 0.02425
    if p < pl:
        q = math.sqrt(-2 * math.log(p)); return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > 1 - pl:
        q = math.sqrt(-2 * math.log(1 - p)); return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5; r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def dsr(sr_ann, ann, T, skew, kurt, N, var_sr_pp):
    """Bailey & Lopez de Prado (2014): probability that the true SR exceeds the expected maximum of N trials"""
    sr = sr_ann / math.sqrt(ann)
    sr0 = math.sqrt(var_sr_pp) * ((1 - EG) * nppf(1 - 1.0 / N) + EG * nppf(1 - 1.0 / (N * math.e)))
    den = 1 - skew * sr + (kurt - 1) / 4.0 * sr * sr
    return ncdf((sr - sr0) * math.sqrt(T - 1) / math.sqrt(max(den, 1e-9))), sr0 * math.sqrt(ann)


def psr(sr_ann, ann, T, skew, kurt, sr0_ann=0.0):
    """probabilistic Sharpe ratio P(true SR > sr0) (Bailey & Lopez de Prado)"""
    sr = sr_ann / math.sqrt(ann); s0 = sr0_ann / math.sqrt(ann)
    den = 1 - skew * sr + (kurt - 1) / 4.0 * sr * sr
    return ncdf((sr - s0) * math.sqrt(T - 1) / math.sqrt(max(den, 1e-9)))


def bh(pvals, q=0.10):
    idx = [i for i, p in enumerate(pvals) if p == p]
    srt = sorted(idx, key=lambda i: pvals[i])
    m = len(srt); k = 0
    for r, i in enumerate(srt, 1):
        if pvals[i] <= q * r / m:
            k = r
    keep = set(srt[:k])
    return [i in keep for i in range(len(pvals))]


def stats_of(raw, label):
    blocks = re.split(r"(?m)^### SWING ", pathlib.Path(raw).read_text())
    blk = [b for b in blocks if b.startswith(label + " ")][-1]
    return blk.splitlines()[0], dict(re.findall(r"(?m)^([A-Z]\d\d|M [A-Za-z0-9 ]+|ERR) = (.*)$", blk))


def main():
    F = sys.argv[1]; NL = sys.argv[2] if len(sys.argv) > 2 else "NEFF1"
    raw = ROOT / "results" / "qc_validate_raw.txt"
    fz = json.loads((ROOT / "registry" / "frozen" / f"{F}.json").read_text())
    runs = json.loads((ROOT / "registry" / "frozen" / f"{F}_runs.json").read_text())
    cands = fz["candidates"]
    vrec, grec, meta = {}, {}, []
    for r in runs:
        head, st = stats_of(raw, r["label"])
        ok = "VALID" in head and f"sha {r['sha']} expect {r['sha']}" in st.get("M batch", "")
        meta.append(f"{r['label']}: {'OK' if ok else 'INVALID'} | {st.get('M batch', '')} | {st.get('M time', '')} | " +
                    " | ".join(v for k, v in st.items() if k.startswith("M u")) + (" | ERR " + st["ERR"] if "ERR" in st else ""))
        if not ok:
            continue
        for k in sorted(k for k in st if k[0] == "V"):
            for rec in st[k].split(";"):
                j, vals = rec.split(":", 1)
                vrec[r["cand_index"][int(j)]] = vals.split(",")
        for k in sorted(k for k in st if k[0] == "W"):
            for rec in st[k].split(";"):
                key, vals = rec.split(":")
                grec[key] = vals.split(",")
    # effective trials (program-wide) from the NEFF run
    blocks = re.split(r"(?m)^### SWING ", raw.read_text())
    labs = sorted({b.split(" ")[0] for b in blocks if b.startswith(NL + " ") or b.startswith(NL + "_")})
    neff, st = {}, {}
    for lab in labs:
        head, st1 = stats_of(raw, lab)
        st.update({f"{k} {lab}" if k.startswith("M u") else k: v for k, v in st1.items() if k.startswith("M u")})
        for k in sorted(k for k in st1 if k[0] == "N"):
            for rec in st1[k].split(";"):
                key, v = rec.rsplit(":", 1); a, b_ = v.split("/"); neff[key] = (int(a), int(b_))
    N_eff = sum(v[0] for v in neff.values()); N_raw = sum(v[1] for v in neff.values())
    extra = int(sys.argv[3]) if len(sys.argv) > 3 else 0      # configurations screened after the NEFF run, added at raw count
    N_eff += extra; N_raw += extra
    uni_all = " | ".join(v for k, v in st.items() if k.startswith("M u"))
    # variance of per-period DISC Sharpe across all screened configurations
    scr = [r for r in csv.DictReader(open(ROOT / "results" / "screen_DISC.csv")) if r["s"] not in ("", "nan")]
    ANN = {"CRY": 365.4, "FX": 312.8}
    sr_pp = np.array([float(r["s"]) / math.sqrt(ANN.get(r["u"], 252.0)) for r in scr])
    var_pp = float(np.var(sr_pp))
    rows = []
    for i, c in enumerate(cands):
        cf = c["cfg"]; v = vrec.get(i)
        key = f"{cf['h']}{'/' + cf['base'] if cf.get('base') else ''}{cf['u']}{'+' if cf['dir'] > 0 else '-'}"
        g = grec.get(key, ["nan"] * 5)
        row = {"i": i, "hash": c["hash"], "reg": reg(cf["h"], cf.get("base"), cf.get("ver")), "h": cf["h"], "u": cf["u"], "dir": cf["dir"],
               "params": ";".join(f"{k}={x}" for k, x in cf.items() if k not in ("h", "u", "dir")),
               "sD": c["disc"]["s"], "pbo": float(g[0]), "neff_group": g[3] if len(g) > 3 else "", "K_group": g[4] if len(g) > 4 else ""}
        if v is None or v[0] == "NA":
            row["status"] = "NO VAL RESULT"; rows.append(row); continue
        fv = lambda x: float("nan") if x == "NA" else float(x)
        sV, s15, s2, s3 = (fv(x) for x in v[:4]); py, ny = (int(x) for x in v[4].split("/"))
        nV, aV, sDchk, sk, ku, p, mx, sx = int(v[5]), fv(v[6]), fv(v[7]), fv(v[8]), fv(v[9]), fv(v[10]), fv(v[11]), fv(v[12])
        ann = ANN.get(cf["u"], 252.0); T = int(round(ann * ny))
        d_eff, sr0_eff = dsr(sV, ann, T, sk, ku, max(N_eff, 2), var_pp) if sV == sV else (float("nan"), float("nan"))
        d_raw, sr0_raw = dsr(sV, ann, T, sk, ku, max(N_raw, 2), var_pp) if sV == sV else (float("nan"), float("nan"))
        need_y = 4 if ny >= 6 else math.ceil(ny * 2 / 3)
        crit = {"SV>=0.40": sV >= 0.40, "SV2x>0": s2 > 0, "DSR>=0.95": d_eff >= 0.95, "PBO<=0.30": row["pbo"] <= 0.30,
                f"years>={need_y}/{ny}": py >= need_y, "maxshare<=0.5": (mx <= 0.5) if mx == mx else False, "ex-best>0": sx > 0}
        row.update({"sV": sV, "sV1.5": s15, "sV2": s2, "sV3": s3, "yearsV": f"{py}/{ny}", "nV": nV, "aV": aV, "sD_check": sDchk,
                    "skew": sk, "kurt": ku, "p_boot": p, "maxshare": mx, "s_exbest": sx, "DSR_eff": d_eff, "SR0_eff": sr0_eff,
                    "DSR_raw": d_raw, "PSR0": psr(sV, ann, T, sk, ku) if sV == sV else float("nan"), "n_crit": sum(crit.values()), "failed": ";".join(k for k, x in crit.items() if not x)})
        row["gateV"] = all(crit.values())
        rows.append(row)
    fdr = bh([r.get("p_boot", float("nan")) for r in rows])
    for r, f in zip(rows, fdr):
        r["fdr10"] = f
        if "sV" not in r:
            r["class"] = 0; continue
        if r["gateV"] and f:
            r["class"] = 4
        elif r["n_crit"] >= 5:
            r["class"] = 3
        else:
            r["class"] = 2
    out = ROOT / "results" / f"validation_{F}.csv"
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    lines = ["Hypothesis IDs are registry IDs (tools/id_map.py; configurations keep code labels, see registry/ID_MAPPING.md)",
             f"VALIDATION {F}: {len(cands)} frozen candidates; N_eff (program, NEFF run) {N_eff}, N_raw {N_raw}; var(SR per period, DISC) {var_pp:.6f}",
             "runs: " + " || ".join(meta), "NEFF: " + uni_all,
             f"gate V pass: {sum(1 for r in rows if r.get('gateV'))}; class 4: {sum(1 for r in rows if r.get('class') == 4)}; "
             f"class 3: {sum(1 for r in rows if r.get('class') == 3)}; class 2: {sum(1 for r in rows if r.get('class') == 2)}", ""]
    hdr = f"{'reg':11s} {'u':4s} {'d':>2s} {'params':28s} {'sD':>5s} {'sV':>6s} {'sV2':>6s} {'sV3':>6s} {'yrs':>5s} {'nV':>5s} {'aV':>5s} {'p':>7s} {'PSR0':>5s} {'DSR':>5s} {'PBO':>5s} {'mxsh':>5s} {'exb':>5s} cls failed"
    lines.append(hdr)
    for r in sorted(rows, key=lambda r: -(r.get("sV") if r.get("sV") == r.get("sV") and "sV" in r else -9)):
        if "sV" not in r:
            lines.append(f"{r['reg']:11s} {r['u']:4s} {r['dir']:+d} {r['params'][:28]:28s} NO VAL RESULT"); continue
        lines.append(f"{r['reg']:11s} {r['u']:4s} {r['dir']:+d} {r['params'][:28]:28s} {float(r['sD']):5.2f} {r['sV']:6.2f} {r['sV2']:6.2f} {r['sV3']:6.2f} "
                     f"{r['yearsV']:>5s} {r['nV']:5d} {r['aV']:5.2f} {r['p_boot']:7.4f} {r['PSR0']:5.2f} {r['DSR_eff']:5.2f} {r['pbo']:5.2f} {r['maxshare']:5.2f} "
                     f"{r['s_exbest']:5.2f} {r['class']}   {r['failed']}")
    (ROOT / "results" / f"validation_{F}.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
