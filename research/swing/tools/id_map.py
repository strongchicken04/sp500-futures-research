"""Code label -> registry hypothesis id (registry/hypotheses.csv is authoritative).
Discovered 2026-11-29 ~00:45 UTC: from H027 on, the implementation labels were shifted by one against the registry
(the registry has an extra row 'H027 currency cross-sectional momentum' that the code skipped). Each code function
implements the mechanism and grid of the registry row given here; parameters were checked one by one. Computations
are unaffected; batch configurations and hashes keep their code labels (immutability); all reports translate."""
CODE2REG = {f"H{i:03d}": f"H{i:03d}" for i in range(1, 27)}
CODE2REG.update({"H027": "H028", "H028": "H029", "H029": "H030", "H030": "H031", "H031": "H032", "H032": "H033",
                 "H033": "H034", "H034": "H035", "H035": "H036", "H036": "H037", "H037": "H038", "H038": "H039",
                 "H039": "H040", "H040": "H041", "H043": "H044", "H044": "H045", "H045": "H046", "H046": "H047",
                 "H047": "H048", "H048": "H049", "H049": "H050", "H050": "H051", "H052": "H053", "H053": "H054",
                 "H054": "H055", "H056": "H056", "H057": "H057", "H059": "H059", "H060": "H060"})
CODE2REG.update({f"H{i:03d}": f"H{i:03d}" for i in range(61, 91)})
CODE2REG.update({"R027": "H027", "R042": "H042", "R043": "H043", "R058": "H058"})
NOT_IMPLEMENTED = {"H042": "daily trend + 4h breakout (hourly data)", "H043": "4h structure + 1h confirmation (hourly data)",
                   "H052": "FX carry: BLOCKED (no rate data)", "H058": "cross-timeframe volatility transition (hourly data)"}

def reg(code, base=None, ver=None):
    if ver:                                   # universe-extension versions registered under their own id (e.g. H081)
        return ver
    r = CODE2REG[code]
    return f"{r}[{CODE2REG[base]}]" if (code in ("H061", "H072") and base) else r
