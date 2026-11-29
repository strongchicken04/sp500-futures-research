# SWING signal library: one function per pre-registered hypothesis (registry/hypotheses.csv).
# Each takes d (dict of numpy arrays o,h,l,c,v,dow,wk,mo,dom,bdl + memo '_m') and params p (dict, p['dir'] = +1 long / -1
# short) and returns a spec for sw_lib.simulate: {'S': target} or {'E','X','H'[, 'si'|'li', 'so', 'sc']}.
# All values at index t use bars <= t only (verified by sw_lib.lookahead_test).
import numpy as np
from sw_lib import sma, ema, rstd, rmax, rmin, lag, ret, atr, rsi, adx, streak, pctrank, swing_points, true_range, b
import pandas as pd

INF = 10 ** 9


def M(d, key, fn):
    m = d.setdefault("_m", {})
    if key not in m:
        m[key] = fn()
    return m[key]

def C(d): return d["c"]
def A(d, n=20): return M(d, ("atr", n), lambda: atr(d["h"], d["l"], d["c"], n))
def SMA(d, n): return M(d, ("sma", n), lambda: sma(d["c"], n))
def EMA(d, n): return M(d, ("ema", n), lambda: ema(d["c"], n))
def HH(d, n): return M(d, ("hh", n), lambda: lag(rmax(d["h"], n)))     # prior n-bar high (excludes bar t)
def LL(d, n): return M(d, ("ll", n), lambda: lag(rmin(d["l"], n)))
def RSI(d, n): return M(d, ("rsi", n), lambda: rsi(d["c"], n))
def VMED(d, n=20): return M(d, ("vmed", n), lambda: lag(pd.Series(d["v"]).rolling(n, min_periods=n).median().values))
def RNG(d): return d["h"] - d["l"]
def CLV(d):
    r = RNG(d)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(r > 0, (d["c"] - d["l"]) / r, 0.5)

def ev(E, X, H, **kw):
    out = {"E": b(E), "X": b(X), "H": int(H)}
    out.update(kw)
    return out

def pos(cond):
    return {"S": np.where(b(cond), 1.0, 0.0)}

def side(p, long_cond, short_cond):
    return long_cond if p["dir"] > 0 else short_cond

# ------------------------------------------------------------------ A trend
def h001(d, p):
    r = M(d, ("ret", p["k"]), lambda: ret(d["c"], p["k"]))
    return {"S": p["dir"] * b(side(p, r > 0, r < 0)).astype(float)}

def h002(d, p):
    f, s = SMA(d, p["f"]), SMA(d, p["s"])
    return {"S": p["dir"] * b(side(p, f > s, f < s)).astype(float)}

def h003(d, p):
    e = EMA(d, p["n"]); sl = e - lag(e, p["m"]); c = C(d)
    return ev(side(p, (c > e) & (sl > 0), (c < e) & (sl < 0)), side(p, c < e, c > e), INF)

def h004(d, p):
    a, pdi, ndi = M(d, "adx", lambda: adx(d["h"], d["l"], d["c"], 14))
    E = (a > p["a"]) & side(p, pdi > ndi, ndi > pdi)
    X = (a < p["a"] - 5) | side(p, pdi < ndi, ndi < pdi)
    return ev(E, X, p["H"])

def h005(d, p):
    c = C(d); mv = c - lag(c, p["k"]); a = A(d, 20); s200 = SMA(d, 200)
    E = side(p, (c > s200) & (mv < -p["x"] * a), (c < s200) & (mv > p["x"] * a))
    X = side(p, c > lag(d["h"]), c < lag(d["l"]))
    return ev(E, X, p["H"])

def h006(d, p):
    h, l = d["h"], d["l"]
    bar = side(p, (h > lag(h)) & (l > lag(l)), (h < lag(h)) & (l < lag(l))).astype(float)
    cnt = pd.Series(bar).rolling(p["n"], min_periods=p["n"]).sum().values
    sh, sl = M(d, ("swing", 3), lambda: swing_points(h, l, 3))
    c = C(d)
    return ev(cnt >= p["c"], side(p, c < sl, c > sh), p["H"])

# ------------------------------------------------------------------ B mean reversion
def h007(d, p):
    r = RSI(d, p["p"])
    return ev(side(p, r < p["t"], r > 100 - p["t"]), side(p, r > 50, r < 50), p["H"])

def h008(d, p):
    c = C(d); m = SMA(d, p["n"]); s = M(d, ("std", p["n"]), lambda: rstd(c, p["n"]))
    with np.errstate(divide="ignore", invalid="ignore"):
        z = (c - m) / s
    return ev(side(p, z < -p["z"], z > p["z"]), side(p, z > 0, z < 0), p["H"])

def h010(d, p):
    c = C(d); a = A(d, 20)
    with np.errstate(divide="ignore", invalid="ignore"):
        st = (c / SMA(d, p["n"]) - 1) / (a / c)
    s200 = SMA(d, 200); s5 = SMA(d, 5)
    return ev(side(p, (st < -p["s"]) & (c > s200), (st > p["s"]) & (c < s200)), side(p, c > s5, c < s5), p["H"])

def h011(d, p):
    s = M(d, "streak", lambda: streak(d["c"]))
    return ev(side(p, s <= -p["n"], s >= p["n"]), side(p, s > 0, s < 0), p["H"])

def h012(d, p):
    v = CLV(d)
    return ev(side(p, v < p["q"], v > 1 - p["q"]), side(p, v > 0.5, v < 0.5), p["H"])

def h013(d, p):
    c = C(d); z = (c - lag(c)) / lag(A(d, 20))
    return ev(side(p, z < -p["k"], z > p["k"]), np.zeros(len(c)), p["H"])

# ------------------------------------------------------------------ C breakout
def h014(d, p):
    c = C(d)
    return ev(side(p, c > HH(d, p["n"]), c < LL(d, p["n"])), side(p, c < LL(d, p["m"]), c > HH(d, p["m"])), INF)

def h015(d, p):
    c = C(d)
    bw = M(d, "bbw", lambda: 2 * rstd(c, 20) / sma(c, 20))
    pr = M(d, "bbwpr", lambda: lag(pctrank(bw, 250)))
    a = A(d, 14)
    E = (pr < p["p"] / 100.0) & side(p, c > HH(d, p["n"]), c < LL(d, p["n"]))
    return ev(E, np.zeros(len(c)), p["H"], so=side(p, c - 2 * a, c + 2 * a))

def h016(d, p):
    r = RNG(d); nr = r <= M(d, ("rmin_rng", p["n"]), lambda: rmin(r, p["n"]))
    return ev(nr, np.zeros(len(r)), p["H"], si=side(p, d["h"], d["l"]))

def h017(d, p):
    c = C(d); hi = M(d, "hi252", lambda: rmax(c, 252)); lo = M(d, "lo252", lambda: rmin(c, 252))
    return ev(side(p, c / hi >= p["p"] - 1e-12, c / lo <= 1 / p["p"] + 1e-12), np.zeros(len(c)), p["H"])

def h018(d, p):
    c = C(d); e = EMA(d, p["n"]); a = A(d, 20)
    return ev(side(p, c > e + p["k"] * a, c < e - p["k"] * a), side(p, c < e, c > e), INF)

# ------------------------------------------------------------------ D failed breakout
def h019(d, p):
    hh, ll = HH(d, p["n"]), LL(d, p["n"]); c, h, l = C(d), d["h"], d["l"]
    # primary direction short (failed high); p['dir']=+1 is the mirror (failed low -> long)
    E = side(p, (l < ll) & (c > ll), (h > hh) & (c < hh))
    return ev(E, np.zeros(len(c)), p["H"], so=side(p, l, h))

def h020(d, p):
    c, o, h, l = C(d), d["o"], d["h"], d["l"]
    E = side(p, (l < lag(l)) & (c > lag(l)) & (c > o), (h > lag(h)) & (c < lag(h)) & (c < o))
    if p["tf"]:
        s200 = SMA(d, 200); E = E & side(p, c > s200, c < s200)
    return ev(E, np.zeros(len(c)), p["H"], sc=side(p, l, h))

def _bars_since_ext(x, n, fn):
    return pd.Series(x).rolling(n, min_periods=n).apply(lambda w: n - 1 - fn(w), raw=True).values

def h021(d, p):
    c, h, l = C(d), d["h"], d["l"]
    if p["dir"] > 0:
        prev = LL(d, 20)
        age = M(d, "lage", lambda: lag(_bars_since_ext(l, 20, np.argmin)))
        E = (l < prev) & (age >= p["k"]) & (c > prev)
    else:
        prev = HH(d, 20)
        age = M(d, "hage", lambda: lag(_bars_since_ext(h, 20, np.argmax)))
        E = (h > prev) & (age >= p["k"]) & (c < prev)
    return ev(E, np.zeros(len(c)), p["H"])

def h022(d, p):
    c, o, h, l = C(d), d["o"], d["h"], d["l"]
    return ev(side(p, (o < lag(l)) & (c > lag(l)), (o > lag(h)) & (c < lag(h))), np.zeros(len(c)), p["H"])

# ------------------------------------------------------------------ E momentum (single instrument)
def h024(d, p):
    r = M(d, ("ret", p["k"]), lambda: ret(d["c"], p["k"]))
    return ev(side(p, r > 0, r < 0), side(p, r < 0, r > 0), p["H"])

def h025(d, p):
    r = M(d, ("ret", p["k"]), lambda: ret(d["c"], p["k"])); acc = r - lag(r, p["k"])
    return ev(side(p, (acc > 0) & (r > 0), (acc < 0) & (r < 0)), np.zeros(len(r)), p["H"])

# ------------------------------------------------------------------ F volatility
def h028(d, p):
    tr = M(d, "tr", lambda: true_range(d["h"], d["l"], d["c"])); v = CLV(d)
    big = tr > p["k"] * lag(A(d, 20))
    return ev(big & side(p, v >= 0.75, v <= 0.25), np.zeros(len(tr)), p["H"])

# ------------------------------------------------------------------ G volume
def h031(d, p):
    rv = d["v"] / VMED(d); v = CLV(d)
    return ev((rv > p["v"]) & side(p, v >= 0.75, v <= 0.25), np.zeros(len(v)), p["H"])

def h032(d, p):
    c = C(d); s50 = SMA(d, 50); low_v = d["v"] < p["v"] * VMED(d)
    E = low_v & side(p, (c > s50) & (c < lag(c, 3)), (c < s50) & (c > lag(c, 3)))
    return ev(E, side(p, c > HH(d, 20), c < LL(d, 20)), p["H"])

def h033(d, p):
    c = C(d); v = d["v"]
    vt = M(d, "vtrend", lambda: sma(v, 5) - lag(sma(v, 5), 5))
    newx = side(p, c <= M(d, ("cmin", p["n"]), lambda: rmin(c, p["n"])), c >= M(d, ("cmax", p["n"]), lambda: rmax(c, p["n"])))
    return ev(newx & (vt < 0), np.zeros(len(c)), p["H"])

def h034(d, p):
    c = C(d); vc = d["v"] > p["v"] * VMED(d)
    return ev(vc & side(p, c > HH(d, p["n"]), c < LL(d, p["n"])), np.zeros(len(c)), p["H"])

# ------------------------------------------------------------------ H price action
def h035(d, p):
    o, c, h, l = d["o"], C(d), d["h"], d["l"]; o1, c1 = lag(o), lag(c)
    bull = (c > o) & (c1 < o1) & (o <= c1) & (c >= o1) & (np.minimum(l, lag(l)) <= M(d, ("lmin", p["n"]), lambda: rmin(l, p["n"])))
    bear = (c < o) & (c1 > o1) & (o >= c1) & (c <= o1) & (np.maximum(h, lag(h)) >= M(d, ("hmax", p["n"]), lambda: rmax(h, p["n"])))
    return ev(side(p, bull, bear), np.zeros(len(c)), p["H"])

def h036(d, p):
    h, l = d["h"], d["l"]; h1, l1, h2, l2 = lag(h), lag(l), lag(h, 2), lag(l, 2)
    E = (h1 > h2) & (l1 < l2) & (h < h1) & (l > l1)
    return ev(E, np.zeros(len(h)), p["H"], si=side(p, h1, l1))

def h037(d, p):
    c = C(d); sh, sl = M(d, ("swing", p["k"]), lambda: swing_points(d["h"], d["l"], p["k"]))
    E = side(p, (c > sh) & (lag(c) <= lag(sh)), (c < sl) & (lag(c) >= lag(sl)))
    return ev(E, side(p, c < sl, c > sh), p["H"])

def h038(d, p):
    h, l, c = d["h"], d["l"], C(d); T = len(c)
    top = np.full(T, np.nan); bot = np.full(T, np.nan)
    for t in range(2, T):           # most recent gap formed within the last m bars, at bar j <= t
        for j in range(t, max(t - p["m"], 1), -1):
            if p["dir"] > 0 and l[j] > h[j - 2]:
                top[t], bot[t] = l[j], h[j - 2]; break
            if p["dir"] < 0 and h[j] < l[j - 2]:
                top[t], bot[t] = h[j], l[j - 2]; break
    valid = side(p, c > top, c < top)
    return ev(valid, np.zeros(T), p["H"], li=top, sc=bot)

def h039(d, p):
    o, c, h, l = d["o"], C(d), d["h"], d["l"]; r = RNG(d)
    with np.errstate(divide="ignore", invalid="ignore"):
        lw = (np.minimum(o, c) - l) / r; uw = (h - np.maximum(o, c)) / r
    v = CLV(d)
    bull = (lw >= p["w"]) & (v > 0.5) & (l <= M(d, ("lmin", p["n"]), lambda: rmin(l, p["n"])))
    bear = (uw >= p["w"]) & (v < 0.5) & (h >= M(d, ("hmax", p["n"]), lambda: rmax(h, p["n"])))
    return ev(side(p, bull, bear), np.zeros(len(c)), p["H"])

# ------------------------------------------------------------------ I multi-timeframe
def weekly_prev(d, n):
    """weekly close and SMA(n) of weekly closes over weeks COMPLETED before the week of bar t"""
    wk = d["wk"]; c = d["c"]; T = len(c)
    last = np.r_[wk[1:] != wk[:-1], True]            # last bar of each week (known only once the next week starts)
    wc = c[last]; ws = sma(wc, n)
    idx = np.cumsum(np.r_[False, wk[1:] != wk[:-1]]) - 1     # index of previous completed week for each bar
    pc = np.where(idx >= 0, wc[np.clip(idx, 0, None)], np.nan)
    ps = np.where(idx >= 0, ws[np.clip(idx, 0, None)], np.nan)
    return pc, ps

def h040(d, p):
    pc, ps = M(d, ("wk", p["n"]), lambda: weekly_prev(d, p["n"])); r = RSI(d, 2)
    E = side(p, (pc > ps) & (r < p["t"]), (pc < ps) & (r > 100 - p["t"]))
    return ev(E, side(p, r > 70, r < 30), p["H"])

# ------------------------------------------------------------------ J session / calendar
def h043(d, p):
    o, c = d["o"], C(d); c1 = lag(c); g = (o / c1 - 1) / (lag(A(d, 20)) / c1)
    return ev(side(p, (g > p["k"]) & (c > o), (g < -p["k"]) & (c < o)), np.zeros(len(c)), p["H"])

def h044(d, p):
    nxt = (d["dow"] + 1) % 7          # 7-day crypto calendar: the next bar's weekday is known
    return ev(nxt == p["d"], np.zeros(len(nxt)), 1)

def h045(d, p):
    E = d["bdl"] == p["k1"]           # business days left in the month after bar t (calendar, no holidays)
    X = d["dom"] >= p["k2"]           # trading-day-of-month count so far
    return ev(E, X & (d["bdl"] > 5), 30)

# ------------------------------------------------------------------ M novel
def h056(d, p):
    c = C(d); z = (c - lag(c)) / lag(A(d, 20)); rv = d["v"] / VMED(d)
    vol_ok = rv < 1 if p["split"] == "lo" else rv > 2
    up, dn = z > p["k"], z < -p["k"]
    if p["split"] == "lo":           # fade low-volume displacement
        E = side(p, dn, up)
    else:                            # follow high-volume displacement
        E = side(p, up, dn)
    return ev(E & vol_ok, np.zeros(len(c)), p["H"])

def h057(d, p):
    tr = M(d, "tr", lambda: true_range(d["h"], d["l"], d["c"])); c = C(d)
    upseq = (tr > lag(tr)) & (c > lag(c)); dnseq = (tr > lag(tr)) & (c < lag(c))
    cu = pd.Series(upseq.astype(float)).rolling(p["n"], min_periods=p["n"]).sum().values >= p["n"]
    cd = pd.Series(dnseq.astype(float)).rolling(p["n"], min_periods=p["n"]).sum().values >= p["n"]
    return ev(side(p, cd, cu), np.zeros(len(c)), p["H"])     # long after down-sequence, short after up-sequence

def h059(d, p):
    s = M(d, "streak", lambda: streak(d["c"]))
    if p["mode"] == "cont":
        E = side(p, s >= p["n"], s <= -p["n"])
    else:
        E = side(p, s <= -p["n"], s >= p["n"])
    return ev(E, np.zeros(len(s)), p["H"])

# ------------------------------------------------------------------ Phase 5 novel (H062-H071, single instrument)
def h062(d, p):
    r = M(d, "a5a50", lambda: A(d, 5) / A(d, 50))
    pr = M(d, "a5a50pr", lambda: lag(pctrank(r, 250)))
    c = C(d)
    E = (pr < p["p"] / 100.0) & side(p, c > HH(d, p["n"]), c < LL(d, p["n"]))
    return ev(E, np.zeros(len(c)), p["H"])

def h063(d, p):
    o, c = d["o"], C(d)
    with np.errstate(divide="ignore", invalid="ignore"):
        on = np.log(o / lag(c)); intra = np.log(c / o)
    so = pd.Series(on).rolling(p["k"], min_periods=p["k"]).sum().values
    si = pd.Series(intra).rolling(p["k"], min_periods=p["k"]).sum().values
    return ev(side(p, (so > 0) & (si < 0), (so < 0) & (si > 0)), np.zeros(len(c)), p["H"])

def h064(d, p):
    m = pd.Series(CLV(d)).rolling(p["k"], min_periods=p["k"]).mean().values
    return ev(side(p, m > p["q"], m < 1 - p["q"]), np.zeros(len(m)), p["H"])

def h065(d, p):
    o, h, l, c = d["o"], d["h"], d["l"], C(d); c1 = lag(c); g = p["g"] * lag(A(d, 20))
    return ev(side(p, (o > c1 + g) & (l > c1), (o < c1 - g) & (h < c1)), np.zeros(len(c)), p["H"])

def h066(d, p):
    c = C(d); a, b_, e = p["hs"]
    rs = [M(d, ("ret", k), lambda k=k: ret(c, k)) for k in (a, b_, e)]
    up = (rs[0] > 0) & (rs[1] > 0) & (rs[2] > 0); dn = (rs[0] < 0) & (rs[1] < 0) & (rs[2] < 0)
    return {"S": p["dir"] * b(side(p, up, dn)).astype(float)}

def h067(d, p):
    c = C(d); r20 = M(d, ("ret", 20), lambda: ret(c, 20)); x = p["dd"] / 100.0
    if p["dir"] > 0:
        dd = 1 - c / M(d, "hi252", lambda: rmax(c, 252))
        E = (dd >= x) & (dd <= 2 * x) & (r20 > 0) & (lag(r20) <= 0)
        X = c < LL(d, 20)
    else:
        ru = c / M(d, "lo252", lambda: rmin(c, 252)) - 1
        E = (ru >= x) & (ru <= 2 * x) & (r20 < 0) & (lag(r20) >= 0)
        X = c > HH(d, 20)
    return ev(E, X, p["H"])

def h069(d, p):
    c = C(d); v20 = M(d, "vsma20", lambda: sma(d["v"], 20)); s50 = SMA(d, 50)
    E = (v20 > lag(v20, 20)) & side(p, c > s50, c < s50)
    return ev(E, side(p, c < s50, c > s50), p["H"])

def h070(d, p):
    nxt = np.busday_offset(d["dates"].astype("datetime64[D]"), 1, roll="forward")
    wd = (nxt.astype("datetime64[D]").view("int64") - 4) % 7          # 1970-01-05 was a Monday -> Monday = 0
    return ev(wd == p["d"], np.zeros(len(wd)), 1)

def weekly_hl_prev(d):
    """high / low of the last two weeks COMPLETED before the week of bar t"""
    wk = d["wk"]; T = len(wk)
    newwk = np.r_[True, wk[1:] != wk[:-1]]
    gid = np.cumsum(newwk) - 1
    wh = pd.Series(d["h"]).groupby(gid).max().values; wl = pd.Series(d["l"]).groupby(gid).min().values
    i1 = gid - 1; i2 = gid - 2
    f = lambda arr, i: np.where(i >= 0, arr[np.clip(i, 0, None)], np.nan)
    return f(wh, i1), f(wl, i1), f(wh, i2), f(wl, i2)

def h071(d, p):
    h1, l1, h2, l2 = M(d, "whl", lambda: weekly_hl_prev(d)); c = C(d)
    inside = (h1 < h2) & (l1 > l2)
    return ev(inside & side(p, c > h1, c < l1), np.zeros(len(c)), p["H"])

def h060(d, p):
    """perpetual funding extremes, contrarian: short after high funding, long after negative/low funding"""
    f = d.get("fund")
    if f is None:
        return ev(np.zeros(len(d["c"])), np.zeros(len(d["c"])), 1)
    fa = pd.Series(f).rolling(p["d"], min_periods=p["d"]).mean().values
    pr = pd.Series(fa).rolling(180, min_periods=180).rank(pct=True).values
    return ev(side(p, pr < 1 - p["p"] / 100.0, pr > p["p"] / 100.0), np.zeros(len(f)), p["H"])


SIG = {k.upper(): v for k, v in globals().items() if len(k) == 4 and k[0] == "h" and k[1:].isdigit()}
