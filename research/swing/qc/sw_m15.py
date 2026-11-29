# SWING 15-minute module (registry H073, H074, H075). 15m bars of the regular session 09:30-16:00 ET built inside QC
# from minute data; bar times are START times in exchange time (ET). Daily information is used only from dates
# strictly BEFORE the intraday bar's date (completed sessions). Intraday P&L is aggregated to the daily stream by date.
import numpy as np
import pandas as pd
from sw_lib import simulate, sma, lag, rstd, ret, b

MIN = np.timedelta64(1, "m")
RTH0 = 9 * 60 + 30
BARS_DAY = 26


def minute_to_m15(t_start, o, h, l, c, v):
    """t_start: datetime64[m] minute-bar start times (ET). Keeps 09:30-16:00 and aggregates into 15-minute bars."""
    day = t_start.astype("datetime64[D]")
    mins = ((t_start - day.astype("datetime64[m]")) / MIN).astype(int)
    keep = (mins >= RTH0) & (mins < 16 * 60)
    if not keep.any():
        return None
    day, mins = day[keep], mins[keep]
    slot = (mins - RTH0) // 15
    key = day.astype("int64") * 100 + slot
    df = pd.DataFrame({"k": key, "o": o[keep], "h": h[keep], "l": l[keep], "c": c[keep], "v": v[keep]})
    g = df.groupby("k", sort=True).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"))
    k = g.index.values
    d = (k // 100).astype("datetime64[D]")
    t = d.astype("datetime64[m]") + ((k % 100) * 15 + RTH0) * MIN
    return {"t": t, "o": g["o"].values, "h": g["h"].values, "l": g["l"].values, "c": g["c"].values, "v": g["v"].values}


def prev_daily(bar_t, ddates, vals):
    """daily value from the last daily date strictly before the intraday bar's date"""
    day = bar_t.astype("datetime64[D]")
    j = np.searchsorted(ddates, day, side="left") - 1
    return np.where(j >= 0, np.asarray(vals, dtype=float)[np.clip(j, 0, None)], np.nan)


def slot_of(t):
    day = t.astype("datetime64[D]")
    return (((t - day.astype("datetime64[m]")) / MIN).astype(int) - RTH0) // 15


def h073(dd, mb, p):
    t, c = mb["t"], mb["c"]
    s50 = sma(dd["c"], 50)
    up = prev_daily(t, dd["dates"], (dd["c"] > s50).astype(float))
    dn = prev_daily(t, dd["dates"], (dd["c"] < s50).astype(float))
    plow = prev_daily(t, dd["dates"], dd["l"]); phigh = prev_daily(t, dd["dates"], dd["h"])
    day = t.astype("datetime64[D]"); sl = slot_of(t)
    nwin = p["m"] // 15
    df = pd.DataFrame({"d": day, "h": mb["h"], "l": mb["l"], "in": sl < nwin})
    orh = df[df["in"]].groupby("d")["h"].max(); orl = df[df["in"]].groupby("d")["l"].min()
    ORH = pd.Series(day).map(orh).values.astype(float); ORL = pd.Series(day).map(orl).values.astype(float)
    after = sl >= nwin                      # the opening range is complete only after its last bar
    if p["dir"] > 0:
        E = b(up) & after & (c > ORH); sc = plow
    else:
        E = b(dn) & after & (c < ORL); sc = phigh
    return {"E": b(E), "X": np.zeros(len(c), dtype=bool), "H": p["H"] * BARS_DAY, "sc": sc}


def h074(dd, mb, p):
    t, c = mb["t"], mb["c"]
    s50 = sma(dd["c"], 50)
    up = prev_daily(t, dd["dates"], (dd["c"] > s50).astype(float))
    dn = prev_daily(t, dd["dates"], (dd["c"] < s50).astype(float))
    day = t.astype("datetime64[D]")
    tp = (mb["h"] + mb["l"] + c) / 3.0
    v = np.where(mb["v"] > 0, mb["v"], 1.0)
    df = pd.DataFrame({"d": day, "pv": tp * v, "v": v})
    vwap = (df.groupby("d")["pv"].cumsum() / df.groupby("d")["v"].cumsum()).values
    below = c < vwap if p["dir"] > 0 else c > vwap
    run = np.zeros(len(c))
    for i in range(1, len(c)):
        run[i] = run[i - 1] + 1 if (below[i] and day[i] == day[i - 1]) else (1 if below[i] else 0)
    cross = (~below) & (lag(run) >= p["m"]) & np.r_[False, day[1:] == day[:-1]]
    E = cross & b(up if p["dir"] > 0 else dn)
    return {"E": b(E), "X": np.zeros(len(c), dtype=bool), "H": p["H"] * BARS_DAY}


def h075(dd, mb, p):
    t, c = mb["t"], mb["c"]
    pc = prev_daily(t, dd["dates"], dd["c"])
    sd = prev_daily(t, dd["dates"], rstd(ret(dd["c"]), 20))
    r = c / pc - 1.0
    at = slot_of(t) == 24                    # bar 15:30-15:45; entry at the open of the 15:45 bar
    th = p["thr"] * sd
    E = at & ((r > th) if p["dir"] > 0 else (r < -th))
    return {"E": b(E), "X": np.zeros(len(c), dtype=bool), "H": p["H"] * BARS_DAY}


M15 = {"H073": h073, "H074": h074, "H075": h075}


def run_m15(dd, mb, cfg, cost, roll):
    p = {k: v for k, v in cfg.items() if k not in ("h", "u", "id")}
    sp = M15[cfg["h"]](dd, mb, p)
    w = prev_daily(mb["t"], dd["dates"], dd["w"])
    g, k, en, ex = simulate(mb["o"], mb["h"], mb["l"], mb["c"], w, cost, roll / BARS_DAY, E=sp["E"], X=sp["X"], H=sp["H"],
                            stop_close=sp.get("sc"), direction=cfg["dir"])
    day = mb["t"].astype("datetime64[D]")
    idx = np.searchsorted(dd["dates"], day)
    ok = (idx < len(dd["dates"])) & (dd["dates"][np.clip(idx, 0, len(dd["dates"]) - 1)] == day)
    out = []
    for arr in (g, k, en, ex):
        vv = np.zeros(len(dd["dates"]))
        np.add.at(vv, idx[ok], arr[ok])
        out.append(vv)
    out[3] = np.minimum(out[3], 1.0)
    return tuple(out)


def m15_lookahead_test(cfg, dd, mb, cuts=(0.5, 0.8), seed=17):
    rng = np.random.default_rng(seed)
    p = {k: v for k, v in cfg.items() if k not in ("h", "u", "id")}
    s0 = M15[cfg["h"]](dd, mb, p)
    bad = 0
    for cf in cuts:
        tc = mb["t"][int(len(mb["t"]) * cf)]
        m2 = {k: v.copy() for k, v in mb.items()}
        msk = m2["t"] >= tc
        fct = np.exp(rng.normal(0, 0.01, msk.sum()))
        for k in ("o", "h", "l", "c"):
            m2[k][msk] *= fct
        m2["h"] = np.maximum.reduce([m2["h"], m2["o"], m2["c"]]); m2["l"] = np.minimum.reduce([m2["l"], m2["o"], m2["c"]])
        m2["v"][msk] *= np.exp(rng.normal(0, 0.3, msk.sum()))
        d2 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in dd.items() if k != "_m"}
        md = d2["dates"] >= tc.astype("datetime64[D]")           # daily bars of the cut day or later
        fd = np.exp(rng.normal(0, 0.01, md.sum()))
        for k in ("o", "h", "l", "c"):
            d2[k][md] *= fd
        s1 = M15[cfg["h"]](d2, m2, p)
        keep = mb["t"] + 15 * MIN <= tc
        for key in ("E", "X"):
            if not np.array_equal(np.asarray(s0[key], dtype=float)[keep], np.asarray(s1[key], dtype=float)[keep]):
                bad += 1
        if "sc" in s0:
            x = np.nan_to_num(np.asarray(s0["sc"], dtype=float)[keep], nan=-9); y = np.nan_to_num(np.asarray(s1["sc"], dtype=float)[keep], nan=-9)
            bad += int(not np.allclose(x, y))
    return bad
