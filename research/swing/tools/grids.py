"""Parameter grids and universes per hypothesis, transcribed from registry/hypotheses.csv (param_space, asset_classes).
Implementation notes that fix details left open in the registry are listed in IMPL_NOTES. They were fixed before any
result was seen. EQ (single-stock universe) and PERP are deferred to later engine versions (see STATUS.md)."""
import itertools

U_SINGLE = {"FUT", "ETF", "FX", "CRY", "PERP"}
G = {
    "H001": ({"k": [20, 40, 60, 120, 250]}, "FUT ETF FX CRY"),
    "H002": ({"f": [5, 10, 20, 50], "s": [50, 100, 200]}, "FUT ETF FX CRY"),
    "H003": ({"n": [20, 50, 100, 200], "m": [5, 20]}, "FUT ETF FX CRY"),
    "H004": ({"a": [20, 25, 30], "H": [10, 20, 40]}, "FUT ETF FX CRY"),
    "H005": ({"k": [2, 3, 5], "x": [1, 1.5, 2], "H": [5, 10]}, "FUT ETF FX CRY"),
    "H006": ({"n": [10, 20], "c": [6, 8, 12], "H": [5, 10, 20]}, "FUT ETF FX CRY"),
    "H007": ({"p": [2, 3, 5], "t": [5, 10, 20], "H": [3, 5]}, "ETF FUT CRY"),
    "H008": ({"n": [10, 20], "z": [1.5, 2, 2.5], "H": [5, 10]}, "ETF FUT FX CRY"),
    "H010": ({"n": [5, 10, 20], "s": [1, 2, 3], "H": [5, 10]}, "ETF FUT CRY"),
    "H011": ({"n": [3, 4, 5], "H": [3, 5]}, "ETF FUT CRY"),
    "H012": ({"q": [0.1, 0.2, 0.3], "H": [1, 2, 3]}, "ETF FUT"),
    "H013": ({"k": [1.5, 2, 3], "H": [1, 3, 5, 10]}, "ETF FUT FX CRY"),
    "H014": ({"n": [20, 55, 100], "m": [10, 20]}, "FUT ETF FX CRY"),
    "H015": ({"p": [10, 20], "n": [10, 20], "H": [10, 20]}, "FUT ETF FX CRY"),
    "H016": ({"n": [4, 7], "H": [1, 3, 5, 10]}, "FUT ETF CRY"),
    "H017": ({"p": [0.95, 0.98, 1.0], "H": [10, 20, 40]}, "ETF FUT"),
    "H018": ({"n": [20, 50], "k": [1.5, 2, 3]}, "FUT ETF FX CRY"),
    "H019": ({"n": [10, 20, 55], "H": [3, 5, 10]}, "FUT ETF FX CRY"),
    "H020": ({"H": [2, 3, 5, 10], "tf": [0, 1]}, "FUT ETF FX CRY"),
    "H021": ({"k": [3, 4], "H": [3, 5, 10]}, "FUT ETF FX CRY"),
    "H022": ({"H": [1, 2, 3, 5]}, "ETF FUT"),
    "H024": ({"k": [7, 14, 21, 28], "H": [7, 14]}, "CRY"),
    "H025": ({"k": [10, 20, 40], "H": [5, 10, 20]}, "FUT ETF CRY"),
    "H028": ({"k": [1.5, 2, 2.5], "H": [1, 3, 5, 10]}, "FUT ETF FX CRY"),
    "H031": ({"v": [2, 3], "H": [1, 3, 5, 10]}, "ETF FUT CRY"),
    "H032": ({"v": [0.6, 0.8], "H": [5, 10]}, "ETF FUT CRY"),
    "H033": ({"n": [20, 55], "H": [5, 10]}, "ETF FUT"),
    "H034": ({"v": [1, 1.5, 2], "n": [20, 55], "H": [10, 20]}, "ETF FUT CRY"),
    "H035": ({"n": [10, 20], "H": [1, 3, 5, 10]}, "ETF FUT FX CRY"),
    "H036": ({"H": [1, 3, 5]}, "ETF FUT FX CRY"),
    "H037": ({"k": [2, 3, 5], "H": [10, 20]}, "FUT ETF FX CRY"),
    "H038": ({"m": [3, 5], "H": [3, 5, 10]}, "FUT ETF FX CRY"),
    "H039": ({"w": [0.5, 0.6], "n": [10, 20], "H": [1, 3, 5]}, "FUT ETF FX CRY"),
    "H040": ({"n": [10, 20, 40], "t": [10, 20], "H": [5, 10]}, "FUT ETF CRY"),
    "H043": ({"k": [0.5, 1], "H": [1, 3, 5, 10]}, "ETF FUT"),
    "H044": ({"d": [0, 1, 2, 3, 4, 5, 6]}, "CRY"),
    "H045": ({"k1": [1, 2, 3], "k2": [2, 3, 4]}, "ETF FUT"),
    "H056": ({"k": [1.5, 2], "split": ["lo", "hi"], "H": [1, 3, 5]}, "ETF FUT CRY"),
    "H057": ({"n": [3, 4], "H": [2, 5, 10]}, "FUT ETF CRY"),
    "H059": ({"n": [2, 3, 4, 5], "H": [1, 3, 5], "mode": ["cont", "fade"]}, "FUT ETF CRY FX"),
    # cross-sectional / cross-asset (qc/sw_xs.py, engine SWE-1.1)
    "H009": ({"k": [1, 3, 5], "H": [1, 3, 5]}, "ETF"),
    "H023": ({"k": [20, 60, 120, 250], "s": [0, 5], "top": [3, 5]}, "FUT ETF"),
    "H026": ({"k": [20, 60, 120], "top": [2, 3]}, "ETF"),
    "H027": ({"k": [20, 40, 60, 120, 250], "tv": [10, 15], "lb": [20, 60]}, "FUT ETF"),
    "H029": ({"p": [80, 90], "k": [1, 3], "H": [3, 5, 10]}, "ETF"),
    "H030": ({"r": [1.2, 1.3, 1.5], "H": [5, 10, 20]}, "ETF"),
    "H046": ({"n": [20, 50, 200]}, "ETF FUT"),
    "H047": ({"n": [20, 60], "z": [1.5, 2], "H": [10, 20]}, "ETF"),
    "H048": ({"k": [1, 5, 20], "H": [1, 5, 10]}, "ETF FUT"),
    "H049": ({"n": [20, 50, 100]}, "ETF"),
    "H050": ({"k": [1, 5], "thr": [1, 2], "H": [1, 5, 10]}, "FX"),
    "H052": ({"n": [20, 60], "e": [0.3, 0.4]}, "FUT ETF CRY"),
    "H053": ({"k": [60, 120, 250], "p": [70, 80]}, "FUT ETF"),
    "H054": ({"b": [0.5, 0.6, 0.7], "H": [10, 20]}, "ETF"),
    # Phase 5 (registered fd10fcc)
    "H062": ({"p": [5, 10], "n": [5, 10], "H": [5, 10, 20]}, "FUT ETF FX CRY"),
    "H063": ({"k": [5, 10, 20], "H": [1, 5, 10]}, "FUT ETF"),
    "H064": ({"k": [3, 5, 10], "q": [0.65, 0.75], "H": [3, 5, 10]}, "FUT ETF FX CRY"),
    "H065": ({"H": [1, 3, 5, 10], "g": [0, 0.5]}, "FUT ETF CRY"),
    "H066": ({"hs": [[10, 60, 250], [20, 60, 250], [20, 120, 250]]}, "FUT ETF FX CRY"),
    "H067": ({"dd": [10, 20], "H": [10, 20, 40]}, "FUT ETF FX CRY"),
    "H068": ({"p": [0.6, 0.7], "k": [3, 5]}, "ETF FUT"),
    "H069": ({"H": [5, 10, 20]}, "FUT ETF CRY"),
    "H070": ({"d": [0, 1, 2, 3, 4]}, "ETF FUT"),
    "H071": ({"H": [3, 5, 10]}, "FUT ETF CRY FX"),
}
# direction rules: crypto spot cannot be shorted (shorts belong to the perpetual universe) -> long only;
# H045 is registered long-only.
XS_HYP = {"H091", "H089", "H085", "H086", "H087", "H083", "H084", "H082", "H076", "H077", "H078", "H079", "H080", "R027", "H009", "H023", "H026", "H027", "H029", "H030", "H046", "H047", "H048", "H049", "H050", "H052", "H053", "H054", "H068"}
LONG_ONLY_HYP = {"H045", "H029", "H030", "H046"}
VOLUME_HYP = {"H031", "H032", "H033", "H034", "H056", "H069"}
OVERLAY_BASE_EXCLUDE = {"H001", "H002", "H066"}          # signal-driven (no entry/exit events) -> no stop overlay     # need volume -> never FX

IMPL_NOTES = """
H006: n=10 with c=12 is infeasible and skipped. Swing low/high for the exit uses confirmed fractals with k=3.
H013: shock normalised by the prior day's ATR(20).
H015: compression = 250-day percentile of Bollinger width(20, 2 sd) on the prior bar; the 'ATR stop' is 2 x ATR(14)
      intraday from the signal close.
H017: short mirror = close within (1/p) of the 252-day closing low.
H019/H020: the primary registered direction is short for H019 (failed high) and long for H020; the mirror direction is
      tested as registered. H019 stop = the failed bar's extreme (intraday); H020 exit = close beyond the sweep bar's
      extreme (close-based, as registered).
H021: 'new 20-day low at least k bars after the prior 20-day low', close back above the prior low.
H033: 'volume trend(10) < 0' = 5-day mean volume below the preceding 5-day mean.
H038: limit entry at the gap edge, valid while the close is beyond it; close-stop at the far edge of the gap.
H040: weekly bars = weeks completed BEFORE the current week (strictly no partial-week information).
H044: hold exactly one daily bar starting on weekday d (UTC calendar).
H045: entry at the open after the close with k1 business days left in the month; exit at the open after the k2-th
      trading day of the new month (registry said close of day k2: one-bar difference, applied identically).
H009: 'deciles' = max(1, round(0.1 x N)) names; position held H days, re-ranked every H bars.
H023: weekly rebalance on the first trading day of each ISO week; s = skip of the most recent s bars.
H026: sectors XLK..XLB ranked by k-day return minus SPY's; weekly rebalance.
H027: underlying A1 rule with k from the H001 grid; weight = target vol / realised vol (lookback lb), capped at 3x,
      rebalanced daily with costs. Sharpe is nearly invariant to tv (only the cap binds), registered grid kept.
H029/H030: traded instruments SPY QQQ IWM DIA (H029) and SPY QQQ (H030); VXX short leg not testable in DISC (VXX data
      from 2018).
H046: market-on-close entry and market-on-open exit assumed (cost charged twice per night).
H047: pairs GLD/SLV XLE/USO TLT/IEF SPY/QQQ EEM/FXI HYG/LQD; dir +1 = long-spread entries only, -1 = short-spread only.
H048: signal TLT -> SPY QQQ IWM DIA (ETF), ZN -> ES NQ YM RTY (FUT); dir +1 = long equity after a positive bond
      k-day return, dir -1 = short equity after a negative one.
H049: SPY QQQ IWM DIA long while HYG/LQD > SMA(n) (dir +1) / short while below (dir -1).
H050: CL -> USDCAD (inverse), GC -> AUDUSD; thr in units of the commodity's 250-day sd of k-day returns.
H052: components fixed at H003(n=50, m=20) and H008(n=20, z=2, H=10); ER(n) > e selects trend; holding cap 40.
H053: H023 with s=5, top=3, weekly; active only if the market (SPY / ES) 60-day return > 0 or 20-day vol percentile
      (250) < p.
H054: breadth = share of the ETF universe above SMA200; traded SPY QQQ IWM DIA. FUT version not run (needs the ETF
      panel inside the FUT universe).
All: trades start only after 252 bars of history per instrument (warm-up); fills at the next open (stop/limit entries
      intraday on the next bar); weights = 1 % / 20-day volatility, capped at 2x, fixed for the life of the trade.
"""


def configs(hyps=None):
    out = []
    for h, (grid, unis) in G.items():
        if hyps and h not in hyps:
            continue
        keys = list(grid)
        for u in unis.split():
            if u not in U_SINGLE:
                continue
            if u == "FX" and h in VOLUME_HYP:
                continue
            dirs = [1] if (u == "CRY" or h in LONG_ONLY_HYP) else [1, -1]
            for vals in itertools.product(*[grid[k] for k in keys]):
                p = dict(zip(keys, vals))
                if h == "H006" and p["c"] > p["n"]:
                    continue
                if h == "H002" and p["f"] >= p["s"]:
                    continue
                for dr in dirs:
                    out.append({"h": h, "u": u, "dir": dr, **p})
    # H061: ATR stop overlay on every event-type single-instrument hypothesis of the original registry (H003-H059)
    if not hyps or "H061" in hyps:
        from itertools import product as _p
        SIGLIKE = [h for h in G if h <= "H059" and h not in OVERLAY_BASE_EXCLUDE and h not in XS_HYP]
        for h in SIGLIKE:
            grid, unis = G[h]; keys = list(grid)
            for u in unis.split():
                if u not in U_SINGLE or (u == "FX" and h in VOLUME_HYP):
                    continue
                dirs = [1] if (u == "CRY" or h in LONG_ONLY_HYP) else [1, -1]
                for vals in _p(*[grid[k] for k in keys]):
                    p = dict(zip(keys, vals))
                    if (h == "H006" and p["c"] > p["n"]) or (h == "H002" and p["f"] >= p["s"]):
                        continue
                    for st in (2, 3):
                        for dr in dirs:
                            out.append({"h": "H061", "u": u, "dir": dr, "base": h, **p, "st": st})
    # PERP universe (registered for H024, H044, H060 in the original registry); both directions, funding charged
    PERP_G = [("H024", G["H024"][0]), ("H044", G["H044"][0]), ("H060", {"p": [90, 95], "d": [1, 3], "H": [1, 3, 5, 10]})]
    if not hyps or any(h in hyps for h, _ in PERP_G):
        for h, grid in PERP_G:
            if hyps and h not in hyps:
                continue
            keys = list(grid)
            for vals in itertools.product(*[grid[k] for k in keys]):
                for dr in (1, -1):
                    out.append({"h": h, "u": "PERP", "dir": dr, **dict(zip(keys, vals))})
    # Phase 5b (registered fec7fbf): H072 trailing stop on all event bases; H061 extended to the Phase-5 bases; R027
    EVENT_BASES = [h for h in G if h not in OVERLAY_BASE_EXCLUDE and h not in XS_HYP]
    NEW_BASES = [h for h in EVENT_BASES if h >= "H062"]
    for oh, bases in (("H072", EVENT_BASES), ("H061", NEW_BASES)):
        if hyps and oh not in hyps:
            continue
        for h in bases:
            grid, unis = G[h]; keys = list(grid)
            for u in unis.split():
                if u not in U_SINGLE or (u == "FX" and h in VOLUME_HYP):
                    continue
                dirs = [1] if (u == "CRY" or h in LONG_ONLY_HYP) else [1, -1]
                for vals in itertools.product(*[grid[k] for k in keys]):
                    p = dict(zip(keys, vals))
                    if (h == "H006" and p["c"] > p["n"]) or (h == "H002" and p["f"] >= p["s"]):
                        continue
                    for st in (2, 3):
                        for dr in dirs:
                            out.append({"h": oh, "u": u, "dir": dr, "base": h, **p, "st": st})
    if not hyps or "R027" in hyps:
        for k in (20, 60, 120):
            for top in (2, 3):
                for dr in (1, -1):
                    out.append({"h": "R027", "u": "FX", "dir": dr, "k": k, "top": top})
    # hourly multi-timeframe (registry H042, H043, H058); FUT/FX hourly from 2010, CRY from 2015 (DISC part only)
    HRG = [("R042", {"n": [10, 20], "H": [2, 5, 10]}, "FUT CRY FX"), ("R043", {"H": [1, 3, 5]}, "CRY FX FUT"),
           ("R058", {"r": [1.5, 2], "H": [1, 3, 5], "mode": ["cont", "fade"]}, "FUT CRY FX")]
    for h, grid, unis in HRG:
        if hyps and h not in hyps:
            continue
        keys = list(grid)
        for u in unis.split():
            dirs = [1] if u == "CRY" else [1, -1]
            for vals in itertools.product(*[grid[k] for k in keys]):
                for dr in dirs:
                    out.append({"h": h, "u": u, "dir": dr, **dict(zip(keys, vals))})
    # Single-stock universe U-EQ (registered asset class of these hypotheses; deferred in session 1, built 2026-11-29)
    # code labels: H009 Lehmann reversal, H017 52-week high, H031-H034 volume family (registry H032-H035), H056
    EQG = ["H009", "H017", "H031", "H032", "H033", "H034", "H056"]
    if not hyps or any(h in hyps for h in EQG):
        for h in EQG:
            if hyps and h not in hyps:
                continue
            grid = G[h][0]; keys = list(grid)
            dirs = [1] if h in LONG_ONLY_HYP else [1, -1]
            for vals in itertools.product(*[grid[k] for k in keys]):
                for dr in dirs:
                    out.append({"h": h, "u": "EQ", "dir": dr, **dict(zip(keys, vals))})
    # 15-minute timeframe (registry H073-H075; universe M15 = ES NQ GC CL ZN + SPY QQQ IWM regular session)
    M15G = [("H073", {"m": [30, 60], "H": [1, 3, 5]}), ("H074", {"m": [2, 4], "H": [1, 3, 5]}), ("H075", {"thr": [0, 0.5], "H": [1, 2]})]
    for h, grid in M15G:
        if hyps and h not in hyps:
            continue
        keys = list(grid)
        for vals in itertools.product(*[grid[k] for k in keys]):
            for dr in (1, -1):
                out.append({"h": h, "u": "M15", "dir": dr, **dict(zip(keys, vals))})
    # market-neutral / combined long-short constructions (registry H076-H080); dir = +1 means "the combined portfolio"
    QQ = {"EQ": [0.1, 0.2]}
    MNG = [("H076", {"k": [20, 60, 120, 250], "s": [0, 5]}, "ETF FUT FX"), ("H077", {"k": [1, 3, 5], "H": [1, 3, 5]}, "ETF"),
           ("H078", {"k": [120, 250], "s": [5, 20]}, "ETF"), ("H080", {"k": [20, 60, 120, 250]}, "FUT ETF FX")]
    for h, grid, unis in MNG:
        if hyps and h not in hyps:
            continue
        for u in unis.split():
            g2 = dict(grid)
            if h != "H080":
                g2["q"] = QQ.get(u, [0.2, 0.33])
            keys = list(g2)
            for vals in itertools.product(*[g2[k] for k in keys]):
                out.append({"h": h, "u": u, "dir": 1, **dict(zip(keys, vals))})
    # EQ part kept as a separate block (own batch template)
    MNE = [("H076", {"k": [20, 60, 120, 250], "s": [0, 5], "q": [0.1, 0.2]}), ("H077", {"k": [1, 3, 5], "H": [1, 3, 5], "q": [0.1, 0.2]}),
           ("H078", {"k": [120, 250], "s": [5, 20], "q": [0.1, 0.2]}), ("H079", {"q": [0.1, 0.2]})]
    for h, grid in MNE:
        if hyps and h not in hyps:
            continue
        keys = list(grid)
        for vals in itertools.product(*[grid[k] for k in keys]):
            out.append({"h": h, "u": "EQ", "dir": 1, **dict(zip(keys, vals))})
    # H081: trend family on perpetuals (code labels of the base hypotheses with u = "PERP", both directions)
    if not hyps or "H081" in hyps:
        for h in ("H001", "H003", "H004", "H006", "H025", "H066"):
            grid = G[h][0]; keys = list(grid)
            for vals in itertools.product(*[grid[k] for k in keys]):
                pp = dict(zip(keys, vals))
                if h == "H006" and pp["c"] > pp["n"]:
                    continue
                for dr in (1, -1):
                    out.append({"h": h, "u": "PERP", "dir": dr, "ver": "H081", **pp})
    # H082 futures carry: TS (dir +-1, q = 0) and market-neutral XS (dir +1, q in {0.2, 0.33})
    if not hyps or "H082" in hyps:
        for sm in (1, 20):
            for dr in (1, -1):
                out.append({"h": "H082", "u": "FUT", "dir": dr, "mode": "TS", "sm": sm, "q": 0})
            for q in (0.2, 0.33):
                out.append({"h": "H082", "u": "FUT", "dir": 1, "mode": "XS", "sm": sm, "q": q})
    # H083 market-neutral low-risk and H084 calendar seasonality (combined portfolios, dir = +1); non-EQ first, EQ last
    QN = {"EQ": [0.1, 0.2]}
    for u in ("ETF", "FUT", "EQ"):
        qs = QN.get(u, [0.2, 0.33])
        if not hyps or "H083" in hyps:
            for me in ("vol", "beta"):
                for k in (60, 250):
                    for q in qs:
                        out.append({"h": "H083", "u": u, "dir": 1, "measure": me, "k": k, "q": q})
        if not hyps or "H084" in hyps:
            for Y in (3, 5, 10):
                for q in qs:
                    out.append({"h": "H084", "u": u, "dir": 1, "Y": Y, "q": q})
    # H085 value / H086 profitability / H087 value+momentum: U-EQ only (QC fundamentals), market-neutral, monthly
    for h, grid in (("H085", {"measure": ["ey", "bp", "combo"]}), ("H086", {"measure": ["gpa", "roe"]}), ("H087", {})):
        if hyps and h not in hyps:
            continue
        for me in grid.get("measure", [None]):
            for q in (0.1, 0.2):
                c = {"h": h, "u": "EQ", "dir": 1, "q": q}
                if me:
                    c["measure"] = me
                out.append(c)
    # H089 variance-risk-premium timing (index ETFs / equity index futures), long and short separately
    if not hyps or "H089" in hyps:
        for u in ("ETF", "FUT"):
            for pp in (0.5, 0.7, 0.8):
                for H in (5, 20, 60):
                    for dr in (1, -1):
                        out.append({"h": "H089", "u": u, "dir": dr, "p": pp, "H": H})
    # H090 FX session seasonality (hourly module, FX only): hypothesised sign and mirror control
    if not hyps or "H090" in hyps:
        for mo in ("both", "home", "foreign"):
            for dr in (1, -1):
                out.append({"h": "H090", "u": "FX", "dir": dr, "mode": mo})
    # H091 index-hedged time-series momentum (ETF hedge SPY, FUT hedge ES), long-hedged and short-hedged separately
    if not hyps or "H091" in hyps:
        for u in ("ETF", "FUT"):
            for k in (20, 60, 120, 250):
                for dr in (1, -1):
                    out.append({"h": "H091", "u": u, "dir": dr, "k": k})
    return out


if __name__ == "__main__":
    from collections import Counter
    cf = configs()
    print(len(cf))
    print(Counter(c["h"] for c in cf))
    print(Counter(c["u"] for c in cf))
