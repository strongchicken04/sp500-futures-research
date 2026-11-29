# SWING cross-sectional / cross-asset signal library (engine SWE-1.1). Functions take a panel P of one universe plus
# auxiliary series and return {ticker: spec} for sw_lib.simulate (spec aligned to that instrument's own dates).
# Every value at union date t uses data with date <= t only (verified by xs_lookahead_test).
import numpy as np
import pandas as pd
from sw_lib import sma, rstd, lag, ret, pctrank, b, rmax
from sw_sig import h003, h008

INF = 10 ** 9
IDX_ETF = ["SPY", "QQQ", "IWM", "DIA"]
IDX_FUT = ["ES", "NQ", "YM", "RTY"]
SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB"]
PAIRS = [("GLD", "SLV"), ("XLE", "USO"), ("TLT", "IEF"), ("SPY", "QQQ"), ("EEM", "FXI"), ("HYG", "LQD")]


def panel(insts, aux):
    alld = np.unique(np.concatenate([x["dates"] for x in insts]))
    names = [x["t"] for x in insts]
    T, N = len(alld), len(insts)
    Cm = np.full((T, N), np.nan)
    idx = []
    for j, x in enumerate(insts):
        ix = np.searchsorted(alld, x["dates"])
        Cm[ix, j] = x["c"]
        idx.append(ix)
    return {"alld": alld, "names": names, "C": Cm, "idx": idx, "insts": {x["t"]: x for x in insts}, "aux": aux}


def on_union(P, dates, x):
    """value of series x (on its own dates) at the last date <= each union date (NaN before the first)"""
    j = np.searchsorted(dates, P["alld"], side="right") - 1
    out = np.where(j >= 0, np.asarray(x, dtype=float)[np.clip(j, 0, None)], np.nan)
    return out


def to_inst(P, t, X):
    return X[P["idx"][P["names"].index(t)]]


def colret(Cm, k):
    """k-bar return per column computed on each column's own bars (missing dates skipped)"""
    out = np.full(Cm.shape, np.nan)
    for j in range(Cm.shape[1]):
        m = np.isfinite(Cm[:, j])
        c = Cm[m, j]
        out[np.where(m)[0], j] = ret(c, k)
    return out


def rebal_mask(alld, freq):
    if freq == "D":
        return np.ones(len(alld), dtype=bool)
    if freq == "M":
        m = alld.astype("datetime64[M]")
        return np.r_[True, m[1:] != m[:-1]]      # first trading day of each month
    wk = pd.DatetimeIndex(alld).isocalendar()
    w = wk["year"].values * 100 + wk["week"].values
    return np.r_[True, w[1:] != w[:-1]]          # first trading day of each ISO week


def hold_last(S, reb):
    """carry the target forward between rebalance dates"""
    out = np.zeros_like(S)
    cur = np.zeros(S.shape[1])
    for t in range(S.shape[0]):
        if reb[t]:
            cur = S[t]
        out[t] = cur
    return out


def xs_rank_sig(R, n_side, direction, valid=None):
    """+1 for the n_side highest values (direction=+1) or -1 for the n_side lowest (direction=-1), per row."""
    T, N = R.shape
    S = np.zeros((T, N))
    for t in range(T):
        r = R[t]
        ok = np.isfinite(r) if valid is None else (np.isfinite(r) & valid[t])
        if ok.sum() < 2 * n_side:
            continue
        ii = np.where(ok)[0]
        order = ii[np.argsort(r[ii], kind="stable")]
        if direction > 0:
            S[t, order[-n_side:]] = 1.0
        else:
            S[t, order[:n_side]] = -1.0
    return S


def specs_from_S(P, S, names=None):
    names = names or P["names"]
    return {t: {"S": to_inst(P, t, S[:, P["names"].index(t)])} for t in names}


def avail(P):
    """instrument tradable at t: has a bar and >= 252 bars of history"""
    A = np.zeros(P["C"].shape, dtype=bool)
    for j, t in enumerate(P["names"]):
        w = P["insts"][t]["w"]
        A[P["idx"][j], j] = np.isfinite(w)
    return A


# ------------------------------------------------------------------ B / E cross-sectional
def x009(P, p):          # short-term reversal: long the k-day losers / short the winners, hold H days (rebalance every H)
    R = colret(P["C"], p["k"])
    n = max(1, int(round(0.1 * len(P["names"]))))
    S = xs_rank_sig(-R, n, p["dir"], avail(P))     # dir +1: long the highest -R (= losers); dir -1: short the winners
    reb = np.zeros(len(P["alld"]), dtype=bool); reb[::p["H"]] = True
    return specs_from_S(P, hold_last(S, reb))

def x023(P, p):          # cross-sectional momentum, weekly rebalance, skip s days
    R = colret(P["C"], p["k"])
    if p["s"]:                       # return from t-k to t-s (skip the most recent s bars)
        R = (1 + R) / (1 + colret(P["C"], p["s"])) - 1
    S = xs_rank_sig(R, p["top"], p["dir"], avail(P))
    return specs_from_S(P, hold_last(S, rebal_mask(P["alld"], "W")))

def x026(P, p):          # sector relative strength vs SPY
    if "SPY" not in P["names"]:
        return {}
    secs = [s for s in SECTORS if s in P["names"]]
    R = colret(P["C"], p["k"])
    ex = R - R[:, [P["names"].index("SPY")]]
    mask = np.zeros(len(P["names"]), dtype=bool)
    for s in secs:
        mask[P["names"].index(s)] = True
    ex[:, ~mask] = np.nan
    S = xs_rank_sig(ex, p["top"], p["dir"], avail(P))
    return specs_from_S(P, hold_last(S, rebal_mask(P["alld"], "W")), secs)

def x053(P, p):          # momentum with crash protection: active only if market 60d return > 0 or vol percentile < p
    mk = "SPY" if "SPY" in P["names"] else "ES"
    if mk not in P["names"]:
        return {}
    x = P["insts"][mk]
    r60 = ret(x["c"], 60)
    vp = pctrank(rstd(ret(x["c"]), 20), 250)
    ok = b((r60 > 0) | (vp < p["p"] / 100.0)).astype(float)
    okU = on_union(P, x["dates"], ok)
    sp = {"k": p["k"], "s": 5, "top": 3, "dir": p["dir"]}
    R = (1 + colret(P["C"], sp["k"])) / (1 + colret(P["C"], 5)) - 1
    S = xs_rank_sig(R, 3, p["dir"], avail(P))
    S = hold_last(S, rebal_mask(P["alld"], "W")) * np.nan_to_num(okU)[:, None]
    return specs_from_S(P, S)


# ------------------------------------------------------------------ A / F with daily scaling, regimes
def x027(P, p):          # vol-managed TSMOM: weight = target / realised vol, rebalanced daily (cost on every change)
    out = {}
    for t, x in P["insts"].items():
        r = ret(x["c"], p["k"])
        s = np.where(b(r > 0 if p["dir"] > 0 else r < 0), float(p["dir"]), 0.0)
        rv = rstd(ret(x["c"]), p["lb"]) * np.sqrt(252)
        with np.errstate(divide="ignore", invalid="ignore"):
            sc = np.minimum(p["tv"] / 100.0 / rv, 3.0)
        out[t] = {"S": s, "scale": np.nan_to_num(sc)}
    return out

def x052(P, p):          # efficiency-ratio regime switch between H003 (trend) and H008 (reversion)
    out = {}
    for t, x in P["insts"].items():
        c = x["c"]; n = p["n"]
        num = np.abs(c - lag(c, n))
        den = pd.Series(np.abs(np.diff(c, prepend=np.nan))).rolling(n, min_periods=n).sum().values
        with np.errstate(divide="ignore", invalid="ignore"):
            er = num / den
        tr = h003(x, {"n": 50, "m": 20, "dir": p["dir"]})
        mr = h008(x, {"n": 20, "z": 2, "H": 10, "dir": p["dir"]})
        hi = b(er > p["e"])
        E = (tr["E"] & hi) | (mr["E"] & ~hi)
        X = np.where(hi, tr["X"], mr["X"])          # exit rule of the regime active at the decision bar
        out[t] = {"E": E, "X": b(X), "H": 40}
    return out

def x054(P, p):          # breadth regime: share of the universe above SMA200
    A = avail(P)
    above = np.full(P["C"].shape, np.nan)
    for j, t in enumerate(P["names"]):
        x = P["insts"][t]
        above[P["idx"][j], j] = (x["c"] > sma(x["c"], 200)).astype(float)
    above[~A] = np.nan
    br = np.nanmean(above, axis=1) if np.isfinite(above).any() else np.zeros(len(P["alld"]))
    tgt = [t for t in IDX_ETF + IDX_FUT if t in P["names"]]
    if "breadth" in P["aux"]:
        d, v = P["aux"]["breadth"]; br = on_union(P, d, v)
    E = br > p["b"] if p["dir"] > 0 else br < 1 - p["b"]
    X = br < p["b"] if p["dir"] > 0 else br > 1 - p["b"]
    return {t: {"E": b(to_inst(P, t, E)), "X": b(to_inst(P, t, X)), "H": p["H"]} for t in tgt}


# ------------------------------------------------------------------ F volatility with VIX
def _vix(P):
    if "VIX" not in P["aux"]:
        return None
    d, v = P["aux"]["VIX"]
    return d, v

def x029(P, p):          # high-VIX regime: long index ETFs after a k-day decline
    vx = _vix(P)
    if vx is None:
        return {}
    d, v = vx
    vp = on_union(P, d, pctrank(v, 250))
    out = {}
    for t in [s for s in IDX_ETF if s in P["names"]]:
        x = P["insts"][t]
        dn = ret(x["c"], p["k"]) < 0
        out[t] = {"E": b((to_inst(P, t, vp) > p["p"] / 100.0) & dn), "X": np.zeros(len(dn), dtype=bool), "H": p["H"]}
    return out

def x030(P, p):          # VIX spike fade: long SPY/QQQ while VIX / SMA20(VIX) > r
    vx = _vix(P)
    if vx is None:
        return {}
    d, v = vx
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = on_union(P, d, v / sma(v, 20))
    out = {}
    for t in [s for s in ("SPY", "QQQ") if s in P["names"]]:
        rr = to_inst(P, t, ratio)
        out[t] = {"E": b(rr > p["r"]), "X": b(rr < 1), "H": p["H"]}
    return out


# ------------------------------------------------------------------ J overnight-only
def x046(P, p):          # hold close -> next open while close > SMA(n) (market-on-close entry assumption)
    return {t: {"ON": b(x["c"] > sma(x["c"], p["n"]))} for t, x in P["insts"].items()}


# ------------------------------------------------------------------ K cross-asset
def x047(P, p):          # pair spread mean reversion: dir +1 trades only long-spread (A up, B down) entries
    out = {}
    for a, c2 in PAIRS:
        if a not in P["names"] or c2 not in P["names"]:
            continue
        ca, cb = P["C"][:, P["names"].index(a)], P["C"][:, P["names"].index(c2)]
        ls = np.log(ca) - np.log(cb)
        ok = np.isfinite(ls)
        z = np.full(len(ls), np.nan)
        s = pd.Series(ls[ok])
        z[ok] = ((s - s.rolling(p["n"], min_periods=p["n"]).mean()) / s.rolling(p["n"], min_periods=p["n"]).std()).values
        E = z < -p["z"] if p["dir"] > 0 else z > p["z"]
        X = z > 0 if p["dir"] > 0 else z < 0
        for leg, sg in ((a, 1), (c2, -1)):
            out[f"{a}/{c2}:{leg}"] = {"E": b(to_inst(P, leg, E)), "X": b(to_inst(P, leg, X)), "H": p["H"],
                                       "leg": leg, "sign": sg}
    return out

def x048(P, p):          # bond -> equity lead-lag
    src, tg = ("TLT", IDX_ETF) if "TLT" in P["names"] else ("ZN", IDX_FUT)
    if src not in P["names"]:
        return {}
    x = P["insts"][src]
    r = on_union(P, x["dates"], ret(x["c"], p["k"]))
    out = {}
    for t in [s for s in tg if s in P["names"]]:
        rr = to_inst(P, t, r)
        out[t] = {"E": b(rr > 0 if p["dir"] > 0 else rr < 0), "X": np.zeros(len(rr), dtype=bool), "H": p["H"]}
    return out

def x049(P, p):          # credit risk-on/off: HYG/LQD ratio vs its SMA(n)
    if "HYG" not in P["names"] or "LQD" not in P["names"]:
        return {}
    rt = P["C"][:, P["names"].index("HYG")] / P["C"][:, P["names"].index("LQD")]
    ok = np.isfinite(rt)
    m = np.full(len(rt), np.nan); m[ok] = sma(rt[ok], p["n"])
    on = rt > m if p["dir"] > 0 else rt < m
    out = {}
    for t in [s for s in IDX_ETF if s in P["names"]]:
        out[t] = {"S": p["dir"] * b(to_inst(P, t, on)).astype(float)}
    return out

def x050(P, p):          # commodity -> currency: CL -> USDCAD (inverse), GC -> AUDUSD
    out = {}
    for com, fx, sgn in (("CL", "USDCAD", -1), ("GC", "AUDUSD", 1)):
        if com not in P["aux"] or fx not in P["names"]:
            continue
        d, c = P["aux"][com]
        r = ret(c, p["k"])
        z = r / rstd(r, 250)
        zU = on_union(P, d, z)
        ev = zU > p["thr"] if p["dir"] > 0 else zU < -p["thr"]
        # dir +1: after commodity up-moves go long the commodity currency (short USDCAD / long AUDUSD); dir -1 mirror
        out[fx] = {"E": b(to_inst(P, fx, ev)), "X": np.zeros(len(P["insts"][fx]["c"]), dtype=bool), "H": p["H"],
                   "sign": sgn * (1 if p["dir"] > 0 else -1)}
    return out


def x068(P, p):          # dispersion regime: momentum when cross-sectional dispersion is high, reversal when low
    R = colret(P["C"], 20)
    disp = np.nanstd(np.where(avail(P), R, np.nan), axis=1)
    pr = pd.Series(disp).rolling(250, min_periods=250).rank(pct=True).values
    hi = b(pr > p["p"]); lo = b(pr < 1 - p["p"])
    Sm = xs_rank_sig(R, p["k"], p["dir"], avail(P))            # momentum leg
    Sr = xs_rank_sig(-R, p["k"], p["dir"], avail(P))           # reversal leg
    S = Sm * hi[:, None] + Sr * lo[:, None]
    return specs_from_S(P, hold_last(S, rebal_mask(P["alld"], "W")))


def r027(P, p):          # registry H027: currency cross-sectional momentum (rank of k-day return vs USD), weekly
    R = colret(P["C"], p["k"])
    # quote convention: for USDxxx pairs a rising price is a falling foreign currency -> invert to "currency vs USD"
    for j, t in enumerate(P["names"]):
        if t.startswith("USD"):
            R[:, j] = 1.0 / (1.0 + R[:, j]) - 1.0
    S = xs_rank_sig(R, p["top"], p["dir"], avail(P))
    for j, t in enumerate(P["names"]):     # trade the pair: long foreign currency = short USDxxx
        if t.startswith("USD"):
            S[:, j] = -S[:, j]
    return specs_from_S(P, hold_last(S, rebal_mask(P["alld"], "W")))


# ------------------------------------------------------------------ market-neutral / combined long-short (H076-H080)
MN_MIN = 6                 # fix 2026-11-29: minimum number of rankable instruments to form a market-neutral portfolio


def xs_ls(R, q, valid):
    """+1 for the q-fraction highest and -1 for the q-fraction lowest values per row (one market-neutral portfolio).
    Fix 2026-11-29: n per side = max(1, round(q x number of rankable instruments THAT DAY)); rows with fewer than MN_MIN
    rankable instruments stay flat. (Before the fix n was q x all instruments ever in the panel: EQ q=0.2 never traded,
    EQ q=0.1 held ~42 % of the members per side, FUT/ETF used the full 15/25 count while fewer instruments existed.)"""
    T, N = R.shape
    S = np.zeros((T, N))
    for t in range(T):
        r = R[t]
        ok = np.isfinite(r) & valid[t]
        m = int(ok.sum())
        if m < MN_MIN:
            continue
        n = max(1, int(round(q * m)))
        if 2 * n > m:
            continue
        ii = np.where(ok)[0]
        order = ii[np.argsort(r[ii], kind="stable")]
        S[t, order[-n:]] = 1.0
        S[t, order[:n]] = -1.0
    return S


def ls_specs(P, S):
    return {t: {"S": to_inst(P, t, S[:, P["names"].index(t)]), "ls": True} for t in P["names"]}


def x076(P, p):          # market-neutral cross-sectional momentum (return t-k .. t-s), weekly
    R = colret(P["C"], p["k"])
    if p["s"]:
        R = (1 + R) / (1 + colret(P["C"], p["s"])) - 1
    S = xs_ls(R, p["q"], avail(P))
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "W")))


def x077(P, p):          # market-neutral short-term reversal: long losers / short winners, re-ranked every H bars
    R = colret(P["C"], p["k"])
    S = xs_ls(-R, p["q"], avail(P))
    reb = np.zeros(len(P["alld"]), dtype=bool); reb[::p["H"]] = True
    return ls_specs(P, hold_last(S, reb))


def x078(P, p):          # market-neutral residual momentum vs the universe-average daily return (beta over 250 days)
    A = avail(P)
    r1 = colret(P["C"], 1)
    mkt = np.nanmean(np.where(A, r1, np.nan), axis=1)
    mkt = np.nan_to_num(mkt)
    res = np.full(r1.shape, np.nan)
    mm = pd.Series(mkt)
    vm = mm.rolling(250, min_periods=120).var().values
    for j in range(r1.shape[1]):
        rj = pd.Series(r1[:, j])
        cov = rj.rolling(250, min_periods=120).cov(mm).values
        beta = np.where(vm > 0, cov / vm, np.nan)
        res[:, j] = r1[:, j] - lag(beta) * mkt            # beta estimated on data up to t-1
    cs = pd.DataFrame(np.nan_to_num(res)).cumsum().values.copy()
    cs[~np.isfinite(res)] = np.nan
    R = (pd.DataFrame(cs).shift(p["s"]) - pd.DataFrame(cs).shift(p["k"])).values
    S = xs_ls(R, p["q"], A)
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "W")))


def x079(P, p):          # market-neutral 52-week-high nearness ranking (George-Hwang), weekly
    near = np.full(P["C"].shape, np.nan)
    for j, t in enumerate(P["names"]):
        x = P["insts"][t]
        near[P["idx"][j], j] = x["c"] / rmax(x["c"], 252)
    S = xs_ls(near, p["q"], avail(P))
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "W")))


def x080(P, p):          # combined long/short time-series momentum (both sides in one portfolio)
    out = {}
    for t, x in P["insts"].items():
        r = ret(x["c"], p["k"])
        out[t] = {"S": np.where(b(r > 0), 1.0, np.where(b(r < 0), -1.0, 0.0)), "ls": True}
    return out


def x082(P, p):          # futures carry (roll yield) from RAW front / second contracts, aux "CARRY:<t>"
    car = np.full(P["C"].shape, np.nan)
    for j, t in enumerate(P["names"]):
        a = P["aux"].get("CARRY:" + t)
        if a is None:
            continue
        v = pd.Series(a[1]).rolling(p["sm"], min_periods=p["sm"]).mean().values if p["sm"] > 1 else a[1]
        car[:, j] = on_union(P, a[0], v)
    A = avail(P)
    car[~A] = np.nan
    if p["mode"] == "TS":
        S = np.where(np.isfinite(car) & ((car > 0) if p["dir"] > 0 else (car < 0)), float(p["dir"]), 0.0)
        return {t: {"S": to_inst(P, t, S[:, j])} for j, t in enumerate(P["names"]) if ("CARRY:" + t) in P["aux"]}
    S = xs_ls(car, p["q"], A & np.isfinite(car))
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "W")))


def _risk_rank(P, p):
    """trailing k-day realised volatility or k-day beta vs the universe-average daily return (estimated to t-1)"""
    A = avail(P)
    r1 = colret(P["C"], 1)
    k = p["k"]
    if p["measure"] == "vol":
        return pd.DataFrame(r1).rolling(k, min_periods=int(0.8 * k)).std().values, A
    mkt = pd.Series(np.nan_to_num(np.nanmean(np.where(A, r1, np.nan), axis=1)))
    vm = mkt.rolling(k, min_periods=int(0.8 * k)).var().values
    out = np.full(r1.shape, np.nan)
    for j in range(r1.shape[1]):
        cov = pd.Series(r1[:, j]).rolling(k, min_periods=int(0.8 * k)).cov(mkt).values
        out[:, j] = np.where(vm > 0, cov / vm, np.nan)
    return out, A


def x083(P, p):          # market-neutral low-risk: long the least risky q, short the most risky q, weekly
    R, A = _risk_rank(P, p)
    S = xs_ls(-R, p["q"], A)
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "W")))


def x084(P, p):          # market-neutral calendar-month seasonality (Heston-Sadka), rebalanced on the last trading day of a month
    alld = P["alld"]
    T = len(alld)
    mon = alld.astype("datetime64[M]")
    nxt = np.r_[mon[1:], mon[-1] + 1]
    reb = nxt != mon                                   # last union day of each month (calendar-known)
    score = np.full(P["C"].shape, np.nan)
    Y = p["Y"]
    for j, t in enumerate(P["names"]):
        x = P["insts"][t]
        dm = x["dates"].astype("datetime64[M]")
        last = np.r_[dm[1:] != dm[:-1], True]
        last[-1] = False                               # the instrument's final month may be incomplete
        me_m, me_c = dm[last], x["c"][last]
        mr = me_c[1:] / me_c[:-1] - 1.0                # return of month me_m[1:] (consecutive month ends only)
        ok = (me_m[1:] - me_m[:-1]).astype(int) == 1
        rm = {m: r for m, r, o in zip(me_m[1:], mr, ok) if o}
        for ti in np.where(reb)[0]:
            target = nxt[ti]
            vals = [rm.get(target - 12 * yy) for yy in range(1, Y + 1)]
            if all(v is not None for v in vals) and (target - 12) <= mon[ti]:
                score[ti, j] = float(np.mean(vals))
    S = np.zeros(P["C"].shape)
    A = avail(P)
    Sr = xs_ls(score, p["q"], A & np.isfinite(score))
    S[reb] = Sr[reb]
    return ls_specs(P, hold_last(S, reb))


def _fund(P, nm):
    """fundamental aux series '<nm>:<t>' (monthly selection dates) on the union dates; NaN when not available"""
    X = np.full(P["C"].shape, np.nan)
    for j, t in enumerate(P["names"]):
        a = P["aux"].get(nm + ":" + t) if P["aux"] else None
        if a is not None:
            X[:, j] = on_union(P, a[0], a[1])
    return X


def _pct(X, valid):
    """cross-sectional percentile rank per row (0..1) among valid finite entries"""
    out = np.full(X.shape, np.nan)
    for t in range(X.shape[0]):
        ok = valid[t] & np.isfinite(X[t])
        n = ok.sum()
        if n < 2:
            continue
        ii = np.where(ok)[0]
        r = np.argsort(np.argsort(X[t, ii], kind="stable"), kind="stable")
        out[t, ii] = r / (n - 1)
    return out


def _value(P, measure, A):
    if measure == "ey":
        return _fund(P, "EY")
    if measure == "bp":
        return _fund(P, "BP")
    e, b = _pct(_fund(P, "EY"), A), _pct(_fund(P, "BP"), A)
    return np.where(np.isfinite(e) & np.isfinite(b), (e + b) / 2, np.where(np.isfinite(e), e, b))


def x085(P, p):          # market-neutral value (earnings yield / book-to-price / combo), monthly
    A = avail(P)
    V = _value(P, p["measure"], A)
    S = xs_ls(V, p["q"], A & np.isfinite(V))
    reb = rebal_mask(P["alld"], "M")
    return ls_specs(P, hold_last(S, reb))


def x086(P, p):          # market-neutral profitability (gross profits / assets or ROE), monthly
    A = avail(P)
    Q = _fund(P, "GPA" if p["measure"] == "gpa" else "ROE")
    S = xs_ls(Q, p["q"], A & np.isfinite(Q))
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "M")))


def x087(P, p):          # market-neutral value + 12-1 momentum (mean percentile rank), monthly
    A = avail(P)
    V = _pct(_value(P, "combo", A), A)
    R = (1 + colret(P["C"], 252)) / (1 + colret(P["C"], 21)) - 1
    M = _pct(R, A)
    Z = np.where(np.isfinite(V) & np.isfinite(M), (V + M) / 2, np.nan)
    S = xs_ls(Z, p["q"], A & np.isfinite(Z))
    return ls_specs(P, hold_last(S, rebal_mask(P["alld"], "M")))


def x089(P, p):          # variance-risk-premium timing on equity index instruments (VIX^2 minus 21-day realised variance)
    vx = _vix(P)
    idx = "SPY" if "SPY" in P["names"] else ("ES" if "ES" in P["names"] else None)
    if vx is None or idx is None:
        return {}
    x = P["insts"][idx]
    r = ret(x["c"])
    rv = 252.0 * pd.Series(r * r).rolling(21, min_periods=21).mean().values
    d, v = vx
    vrp = on_union(P, d, (np.asarray(v, dtype=float) / 100.0) ** 2) - on_union(P, x["dates"], rv)
    rk = pctrank(vrp, 750)
    cond = (rk > p["p"]) if p["dir"] > 0 else (rk < 1.0 - p["p"])
    cond = np.where(np.isfinite(rk), cond, False)
    out = {}
    for t in [t for t in IDX_ETF + ["ES", "NQ", "YM", "RTY"] if t in P["names"]]:
        out[t] = {"E": b(to_inst(P, t, cond.astype(float)) > 0.5), "X": np.zeros(len(P["insts"][t]["c"]), dtype=bool), "H": p["H"]}
    return out


def x091(P, p):          # index-hedged time-series momentum (equal-risk hedge per open position)
    hedge = "SPY" if "SPY" in P["names"] else ("ES" if "ES" in P["names"] else None)
    if hedge is None:
        return {}
    out = {}
    cnt = np.zeros(len(P["alld"]))
    for t in P["names"]:
        if t == hedge:
            continue
        x = P["insts"][t]
        r = ret(x["c"], p["k"])
        s = np.where(b(r > 0) if p["dir"] > 0 else b(r < 0), float(p["dir"]), 0.0)
        s = np.where(np.isfinite(x["w"]), s, 0.0)
        out[t] = {"S": s}
        cnt[P["idx"][P["names"].index(t)]] += np.abs(s)
    hx = P["insts"][hedge]
    n_h = to_inst(P, hedge, cnt)
    out["HEDGE:" + hedge] = {"leg": hedge, "S": np.full(len(hx["c"]), -float(p["dir"])), "sign": -1, "scale": n_h * np.nan_to_num(hx["w"])}
    return out


XS = {"H091": x091, "H089": x089, "H085": x085, "H086": x086, "H087": x087, "H084": x084, "H083": x083, "H082": x082, "H076": x076, "H077": x077, "H078": x078, "H079": x079, "H080": x080, "R027": r027, "H068": x068, "H009": x009, "H023": x023, "H026": x026, "H027": x027, "H029": x029, "H030": x030, "H046": x046, "H047": x047,
      "H048": x048, "H049": x049, "H050": x050, "H052": x052, "H053": x053, "H054": x054}


def xs_lookahead_test(fn, insts, aux, p, cuts=(0.5, 0.8), seed=11):
    """perturb every series after a cut date and check all output arrays up to the cut are unchanged"""
    rng = np.random.default_rng(seed)
    def run(ii, aa):
        P = panel(ii, aa)
        return fn(P, p)
    base = run(insts, aux)
    alld = np.unique(np.concatenate([x["dates"] for x in insts]))
    bad = 0
    for cf in cuts:
        cd = alld[int(len(alld) * cf)]
        ii2 = []
        for x in insts:
            y = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in x.items() if k != "_m"}
            m = y["dates"] > cd
            f = np.exp(rng.normal(0, 0.05, m.sum()))
            for k in ("o", "h", "l", "c"):
                y[k][m] = y[k][m] * f
            y["h"] = np.maximum.reduce([y["h"], y["o"], y["c"]]); y["l"] = np.minimum.reduce([y["l"], y["o"], y["c"]])
            ii2.append(y)
        aa2 = {}
        for k, (d, v) in aux.items():
            v2 = v.copy(); m = d > cd; v2[m] = v2[m] * np.exp(rng.normal(0, 0.05, m.sum())); aa2[k] = (d, v2)
        alt = run(ii2, aa2)
        for key in base:
            dd = P_dates(insts, key)
            keep = dd <= cd
            for a in base[key]:
                if isinstance(base[key][a], np.ndarray):
                    x = np.nan_to_num(np.asarray(base[key][a], dtype=float)[keep], nan=-9e9)
                    y = np.nan_to_num(np.asarray(alt[key][a], dtype=float)[keep], nan=-9e9)
                    if not np.allclose(x, y):
                        bad += 1
    return bad

def P_dates(insts, key):
    leg = key.split(":")[-1]
    for x in insts:
        if x["t"] == leg:
            return x["dates"]
    raise KeyError(key)
