# SWING hourly / multi-timeframe module (registry H042, H043, H058; code labels R042, R043, R058).
# Hourly bars carry their START time in UTC (algorithm time zone set to UTC in hourly runs). A daily bar dated t is
# treated as known only from t + CUTOFF[class] hours UTC (conservative session ends), so intraday bars never see a
# daily value before it is complete. Intraday P&L is aggregated to UTC calendar days for the daily stream.
import numpy as np
import pandas as pd
from sw_lib import simulate, sma, ema, rstd, lag, atr, swing_points, b, rmax

CUTOFF = {"FUT": 22, "FX": 22, "CRY": 24, "ETF": 21}
HOUR = np.timedelta64(1, "h")


def to_bars(t, o, h, l, c, hours):
    """aggregate hourly bars (start times t) into `hours`-hour buckets aligned to UTC midnight"""
    if hours == 1:
        return {"t": t, "o": o, "h": h, "l": l, "c": c}
    key = t.astype("datetime64[h]").astype("int64") // hours
    df = pd.DataFrame({"k": key, "o": o, "h": h, "l": l, "c": c})
    g = df.groupby("k", sort=True)
    out = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    tt = (out.index.values * hours).astype("datetime64[h]")
    return {"t": tt, "o": out["o"].values, "h": out["h"].values, "l": out["l"].values, "c": out["c"].values,
            "end": tt + hours * HOUR}


def daily_on(bar_start, ddates, dvals, cutoff_h):
    """value of a daily series (dated ddates) usable at each intraday bar start: last t with t + cutoff <= start"""
    avail = ddates.astype("datetime64[h]") + cutoff_h * HOUR
    j = np.searchsorted(avail, bar_start.astype("datetime64[h]"), side="right") - 1
    return np.where(j >= 0, np.asarray(dvals, dtype=float)[np.clip(j, 0, None)], np.nan)


def completed_on(fine_start, coarse_end, vals):
    """value of a coarser-bar series usable at each finer bar start: last coarse bar with end <= start"""
    j = np.searchsorted(coarse_end.astype("datetime64[h]"), fine_start.astype("datetime64[h]"), side="right") - 1
    return np.where(j >= 0, np.asarray(vals, dtype=float)[np.clip(j, 0, None)], np.nan)


def bars_per_day(t):
    d = t.astype("datetime64[D]")
    return max(1, int(np.median(np.unique(d, return_counts=True)[1])))


def r042(dd, hb, p):
    """daily close > SMA50 (completed day) and 4h close > prior n-bar 4h high -> next 4h open; exit time H days or
    4h close < 4h SMA20 (short mirror)"""
    b4 = to_bars(hb["t"], hb["o"], hb["h"], hb["l"], hb["c"], 4)
    s50 = sma(dd["c"], 50)
    up = daily_on(b4["t"], dd["dates"], (dd["c"] > s50).astype(float), CUTOFF[dd["cls"]])
    dn = daily_on(b4["t"], dd["dates"], (dd["c"] < s50).astype(float), CUTOFF[dd["cls"]])
    c4 = b4["c"]
    hh = lag(pd.Series(b4["h"]).rolling(p["n"], min_periods=p["n"]).max().values)
    ll = lag(pd.Series(b4["l"]).rolling(p["n"], min_periods=p["n"]).min().values)
    m20 = sma(c4, 20)
    if p["dir"] > 0:
        E = b(up) & (c4 > hh); X = c4 < m20
    else:
        E = b(dn) & (c4 < ll); X = c4 > m20
    return b4, {"E": b(E), "X": b(X), "H": p["H"] * bars_per_day(b4["t"])}


def r043(dd, hb, p):
    """4h close above EMA50 of 4h closes (last COMPLETED 4h bar) and 1h close breaks the last confirmed 1h swing high
    (fractal k=2) -> next 1h open; exit time H days (short mirror)"""
    b4 = to_bars(hb["t"], hb["o"], hb["h"], hb["l"], hb["c"], 4)
    e50 = ema(b4["c"], 50)
    tr = completed_on(hb["t"], b4["end"], np.sign(b4["c"] - e50))
    sh, sl = swing_points(hb["h"], hb["l"], 2)
    c = hb["c"]
    if p["dir"] > 0:
        E = (tr > 0) & (c > sh) & (lag(c) <= lag(sh))
    else:
        E = (tr < 0) & (c < sl) & (lag(c) >= lag(sl))
    b1 = {"t": hb["t"], "o": hb["o"], "h": hb["h"], "l": hb["l"], "c": c}
    return b1, {"E": b(E), "X": np.zeros(len(c), dtype=bool), "H": p["H"] * bars_per_day(hb["t"])}


def rv24_daily(dd, hb):
    """realised volatility of the 24 hourly log returns ending at or before each daily bar's cutoff"""
    lr = np.diff(np.log(hb["c"]), prepend=np.nan)
    rv = np.sqrt(pd.Series(lr ** 2).rolling(24, min_periods=20).sum().values)
    end = (hb["t"] + HOUR).astype("datetime64[h]")
    avail = dd["dates"].astype("datetime64[h]") + CUTOFF[dd["cls"]] * HOUR
    j = np.searchsorted(end, avail, side="right") - 1
    return np.where(j >= 0, rv[np.clip(j, 0, None)], np.nan)


def r058(dd, hb, p):
    """daily signal: hourly RV(24) / prior-day ATR(20)% > r; cont = trade in the direction of the day's return,
    fade = against it; daily bars, next open, time exit H"""
    rv = rv24_daily(dd, hb)
    c = dd["c"]
    a = lag(atr(dd["h"], dd["l"], c, 20) / c)
    ratio = rv / a
    r1 = c / lag(c) - 1
    big = ratio > p["r"]
    want_up = (r1 > 0) if p["mode"] == "cont" else (r1 < 0)
    E = big & (want_up if p["dir"] > 0 else ~want_up & np.isfinite(r1))
    return None, {"E": b(E), "X": np.zeros(len(c), dtype=bool), "H": p["H"]}


HOME = {"EUR": "EU", "GBP": "EU", "CHF": "EU", "USD": "US", "CAD": "US", "JPY": "AS", "AUD": "AS", "NZD": "AS"}
SESS = {"AS": (0, 6), "EU": (7, 12), "US": (13, 20)}          # hours (UTC bar START) in [a, b): fixed, no DST adjustment


def h090(dd, hb, p):
    """FX session seasonality (registry H090): position for the NEXT hourly bar from the calendar only. mode both: short
    while the base currency's home session is open and long while the quote currency's is open; home: short leg only;
    foreign: long leg only. Pairs whose legs share a home session stay flat."""
    t = dd["t"]
    bs, qs = HOME.get(t[:3]), HOME.get(t[3:6])
    n = len(hb["t"])
    S = np.zeros(n)
    b1 = {"t": hb["t"], "o": hb["o"], "h": hb["h"], "l": hb["l"], "c": hb["c"]}
    if bs is None or qs is None or bs == qs:
        return b1, {"S": S, "E": np.zeros(n, dtype=bool), "X": np.zeros(n, dtype=bool)}
    hr = hb["t"].astype("datetime64[h]").astype("int64") % 24
    nxt = np.r_[hr[1:], -1]                                    # start hour of the next bar (the bar the position is held in)
    inb = (nxt >= SESS[bs][0]) & (nxt < SESS[bs][1])
    inq = (nxt >= SESS[qs][0]) & (nxt < SESS[qs][1])
    if p["mode"] in ("both", "home"):
        S = np.where(inb, -1.0, S)
    if p["mode"] in ("both", "foreign"):
        S = np.where(inq, 1.0, S)
    S = S * p["dir"]
    return b1, {"S": S, "E": S != 0, "X": np.zeros(n, dtype=bool)}


HR = {"R042": r042, "R043": r043, "R058": r058, "H090": h090}


def run_hr(dd, hb, cfg, cost, roll):
    """simulate one config on one instrument; returns daily arrays aligned to dd['dates'] (UTC calendar days)"""
    p = {k: v for k, v in cfg.items() if k not in ("h", "u", "id")}
    bars, sp = HR[cfg["h"]](dd, hb, p)
    if bars is None:                     # daily-bar strategy with an hourly feature
        return simulate(dd["o"], dd["h"], dd["l"], dd["c"], dd["w"], cost, roll, E=sp["E"], X=sp["X"], H=sp["H"],
                        direction=cfg["dir"])
    w = daily_on(bars["t"], dd["dates"], dd["w"], CUTOFF[dd["cls"]])
    if sp.get("S") is not None:          # position mode (H090): S is the signed position, direction only for costs
        g, k, en, ex = simulate(bars["o"], bars["h"], bars["l"], bars["c"], w, cost, roll / 6.0, S=sp["S"], direction=cfg["dir"])
    else:
        g, k, en, ex = simulate(bars["o"], bars["h"], bars["l"], bars["c"], w, cost, roll / 6.0, E=sp["E"], X=sp["X"],
                                H=sp["H"], direction=cfg["dir"])
    day = bars["t"].astype("datetime64[D]")
    idx = np.searchsorted(dd["dates"], day)
    ok = (idx < len(dd["dates"])) & (dd["dates"][np.clip(idx, 0, len(dd["dates"]) - 1)] == day)
    out = []
    for arr in (g, k, en, ex):
        v = np.zeros(len(dd["dates"]))
        np.add.at(v, idx[ok], arr[ok])
        out.append(v)
    out[3] = np.minimum(out[3], 1.0)     # exposure: held at any time that day
    return tuple(out)


def hr_lookahead_test(cfg, dd, hb, cut_frac=(0.5, 0.8), seed=13):
    """perturb hourly and daily bars after a cut time; spec arrays before the cut must be unchanged"""
    rng = np.random.default_rng(seed)
    p = {k: v for k, v in cfg.items() if k not in ("h", "u", "id")}
    bars0, sp0 = HR[cfg["h"]](dd, hb, p)
    bad = 0
    for cf in cut_frac:
        tcut = hb["t"][int(len(hb["t"]) * cf)]
        hb2 = {k: v.copy() for k, v in hb.items()}
        m = hb2["t"] >= tcut
        f = np.exp(rng.normal(0, 0.03, m.sum()))
        for k in ("o", "h", "l", "c"):
            hb2[k][m] *= f
        hb2["h"] = np.maximum.reduce([hb2["h"], hb2["o"], hb2["c"]]); hb2["l"] = np.minimum.reduce([hb2["l"], hb2["o"], hb2["c"]])
        dd2 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in dd.items() if k != "_m"}
        md = dd2["dates"].astype("datetime64[h]") + CUTOFF[dd["cls"]] * HOUR > tcut     # daily bars not complete before the cut
        fd = np.exp(rng.normal(0, 0.03, md.sum()))
        for k in ("o", "h", "l", "c"):
            dd2[k][md] *= fd
        bars1, sp1 = HR[cfg["h"]](dd2, hb2, p)
        if bars0 is None:
            keep = dd["dates"].astype("datetime64[h]") + CUTOFF[dd["cls"]] * HOUR <= tcut
        else:
            keep = (bars0["t"] + (bars0["t"][1] - bars0["t"][0]) if len(bars0["t"]) > 1 else bars0["t"]) <= tcut
        for key in ("E", "X") + (("S",) if "S" in sp0 else ()):
            x = np.asarray(sp0[key], dtype=float)[keep]; y = np.asarray(sp1[key], dtype=float)[keep]
            if not np.array_equal(np.nan_to_num(x), np.nan_to_num(y)):
                bad += 1
    return bad
