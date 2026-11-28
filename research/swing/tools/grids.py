"""Parameter grids and universes per hypothesis, transcribed from registry/hypotheses.csv (param_space, asset_classes).
Implementation notes that fix details left open in the registry are listed in IMPL_NOTES. They were fixed before any
result was seen. EQ (single-stock universe) and PERP are deferred to later engine versions (see STATUS.md)."""
import itertools

U_SINGLE = {"FUT", "ETF", "FX", "CRY"}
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
}
# direction rules: crypto spot cannot be shorted (shorts belong to the perpetual universe) -> long only;
# H045 is registered long-only.
LONG_ONLY_HYP = {"H045"}
VOLUME_HYP = {"H031", "H032", "H033", "H034", "H056"}     # need volume -> never FX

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
    return out


if __name__ == "__main__":
    from collections import Counter
    cf = configs()
    print(len(cf))
    print(Counter(c["h"] for c in cf))
    print(Counter(c["u"] for c in cf))
