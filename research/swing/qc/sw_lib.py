# SWING engine library: pure numpy/pandas (no QC imports) so it can be tested locally on synthetic data.
# Indicators (causal), the trade simulator, portfolio aggregation, metrics, compact encoding and the look-ahead test.
import numpy as np
import pandas as pd

# ---------------------------------------------------------------- indicators (all causal: value at t uses bars <= t)
def sma(x, n):
    return pd.Series(x).rolling(n, min_periods=n).mean().values

def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False, min_periods=n).mean().values

def rstd(x, n):
    return pd.Series(x).rolling(n, min_periods=n).std().values

def rmax(x, n):
    return pd.Series(x).rolling(n, min_periods=n).max().values

def rmin(x, n):
    return pd.Series(x).rolling(n, min_periods=n).min().values

def lag(x, k=1):
    y = np.empty_like(x, dtype=float)
    y[:k] = np.nan
    y[k:] = x[:-k]
    return y

def ret(c, k=1):
    return c / lag(c, k) - 1.0

def true_range(h, l, c):
    pc = lag(c)
    return np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)

def atr(h, l, c, n=14):
    tr = true_range(h, l, c)
    return pd.Series(tr).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().values

def rsi(c, n=14):
    d = np.diff(c, prepend=np.nan)
    up = pd.Series(np.where(d > 0, d, 0.0)).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().values
    dn = pd.Series(np.where(d < 0, -d, 0.0)).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = up / dn
        out = 100 - 100 / (1 + rs)
    out[(dn == 0) & (up > 0)] = 100.0
    out[np.isnan(c)] = np.nan
    return out

def adx(h, l, c, n=14):
    upm = h - lag(h)
    dnm = lag(l) - l
    pdm = np.where((upm > dnm) & (upm > 0), upm, 0.0)
    ndm = np.where((dnm > upm) & (dnm > 0), dnm, 0.0)
    a = atr(h, l, c, n)
    sm = lambda x: pd.Series(x).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        pdi = 100 * sm(pdm) / a
        ndi = 100 * sm(ndm) / a
        dx = 100 * np.abs(pdi - ndi) / (pdi + ndi)
    return sm(np.nan_to_num(dx)), pdi, ndi

def streak(c):
    """+k after k consecutive up closes, -k after k consecutive down closes, 0 on unchanged"""
    d = np.sign(np.diff(c, prepend=np.nan))
    out = np.zeros(len(c))
    for t in range(1, len(c)):
        if d[t] > 0:
            out[t] = out[t - 1] + 1 if out[t - 1] > 0 else 1
        elif d[t] < 0:
            out[t] = out[t - 1] - 1 if out[t - 1] < 0 else -1
    return out

def pctrank(x, n):
    """percentile (0..1) of x[t] within the trailing n values (inclusive)"""
    return pd.Series(x).rolling(n, min_periods=n).rank(pct=True).values

def swing_points(h, l, k):
    """last CONFIRMED swing high / low at t: a fractal at bar j is known only at j + k (no look-ahead)"""
    T = len(h)
    sh = np.full(T, np.nan)
    sl = np.full(T, np.nan)
    lh = np.nan
    ll = np.nan
    for t in range(2 * k, T):
        j = t - k
        w = slice(j - k, j + k + 1)
        if h[j] == np.max(h[w]):
            lh = h[j]
        if l[j] == np.min(l[w]):
            ll = l[j]
        sh[t] = lh
        sl[t] = ll
    return sh, sl

def nz(x):
    return np.nan_to_num(x, nan=0.0)

def b(x):
    """boolean with NaN -> False"""
    return np.nan_to_num(np.asarray(x, dtype=float), nan=0.0) != 0


# ---------------------------------------------------------------- simulator
# Timing: a decision at the close of bar t takes effect at the OPEN of bar t+1 (or intraday on t+1 for stop entries).
# Daily accounting on bar t: overnight gap with yesterday's holding, cost of the change at the open, intraday return.
def simulate(o, h, l, c, w, cost, roll, S=None, E=None, X=None, H=0, stop_in=None, stop_out=None, reset=None, direction=1,
             limit_in=None, stop_close=None, wdaily=None, carry=None, trail=None, path=None, dates=None):
    """Returns (gross[T], costs[T], entries[T], expo[T]).
    w[t]: notional weight set at decision time t (vol scaling), held fixed for the trade.
    Mode 'pos': S[t] in {-1,0,1} target decided at close t.
    Mode 'ev' : E[t] entry signal, X[t] exit signal, H max holding sessions; position sign = direction.
      stop_in[t]  (optional) price level: entry only if bar t+1 trades through it (long: high >= level), fill at
                   max(open, level) for longs / min(open, level) for shorts; otherwise the order expires.
      limit_in[t] (optional) limit entry level: filled only if bar t+1 trades through it (long: low <= level), fill
                   at min(open, level) for longs / max(open, level) for shorts.
      stop_out[t] (optional) protective stop level fixed at entry decision; intraday exit at min(open, level) (long).
      stop_close[t] (optional) level fixed at entry decision; exit at the next open once a close is beyond it.
    dates (optional): bar dates; a gap of more than 10 calendar days between consecutive bars is treated like a missing
                 bar (the position is closed at cost and no return is accrued across the gap).
    path (optional list): receives (tgt, pend) after each close decision - the target notional for the next open and
                 any pending stop/limit entry level - so that an external executor (LEAN) can follow the engine.
    trail[t] (optional): trailing-stop distance; at each close while holding, the protective stop ratchets to
                 max(stop, close - trail[t]) for longs (min(stop, close + trail[t]) for shorts).
    carry[t] (optional): holding cost per unit of LONG notional on bar t (e.g. perpetual funding; shorts receive it).
    wdaily[t] (optional, mode 'pos'): target = S[t] * wdaily[t], rebalanced every day (cost on each change).
    reset[t]: force flat at the close of t (window boundary).
    cost: cost per unit notional per side (fraction); roll: per-day holding cost per unit notional."""
    T = len(c)
    g = np.zeros(T)
    k = np.zeros(T)
    en = np.zeros(T)
    ex = np.zeros(T)
    o_ = o.tolist(); h_ = h.tolist(); l_ = l.tolist(); c_ = c.tolist(); w_ = w.tolist()
    rs = reset.tolist() if reset is not None else [False] * T
    wd = wdaily.tolist() if wdaily is not None else None
    cy = carry.tolist() if carry is not None else None
    tr_ = trail.tolist() if trail is not None else None
    gap_ = None
    if dates is not None and len(dates) > 1:
        gg = np.r_[False, (np.diff(np.asarray(dates).astype("datetime64[D]").astype("int64")) > 10)]
        gap_ = gg.tolist() if gg.any() else None
    if S is not None:
        S_ = S.tolist()
    else:
        E_ = E.tolist(); X_ = X.tolist()
        si = stop_in.tolist() if stop_in is not None else (limit_in.tolist() if limit_in is not None else None)
        lim = limit_in is not None
        sc = stop_close.tolist() if stop_close is not None else None
        so = stop_out.tolist() if stop_out is not None else None
    hold = 0.0       # signed notional currently held (after the open of the current bar)
    tgt = 0.0        # signed notional decided at the previous close
    pend = None      # pending stop entry level (decided at previous close)
    pw = 0.0
    held = 0         # sessions held
    sl = None        # active protective stop
    scl = None       # active close-stop level
    for t in range(T):
        if path is not None and t > 0:  # state after the close decision of bar t-1
            path.append((tgt, pend, sl))
        if t == 0:                     # no accounting on the first bar; only the close decision
            ct1 = ot = ct = c_[0]
        else:
            ct1 = c_[t - 1]; ot = o_[t]; ct = c_[t]
            if gap_ is not None and gap_[t]:
                ct1 = -1.0                     # data gap > 10 days: handled as a missing bar
        if not (ct1 > 0 and ot > 0 and ct > 0):
            tgt = 0.0; pend = None; sl = None; scl = None; held = 0
            if hold != 0.0:
                k[t] += abs(hold) * cost
                hold = 0.0
            continue
        # overnight
        g[t] += hold * (ot / ct1 - 1.0)
        # open: apply target
        entry_px = ot
        if pend is not None and hold == 0.0:
            lv = pend
            if lim:
                hit = (direction > 0 and l_[t] <= lv) or (direction < 0 and h_[t] >= lv)
                px = min(ot, lv) if direction > 0 else max(ot, lv)
            else:
                hit = (direction > 0 and h_[t] >= lv) or (direction < 0 and l_[t] <= lv)
                px = max(ot, lv) if direction > 0 else min(ot, lv)
            if hit:
                entry_px = px
                tgt = direction * pw
                held = 0
            pend = None
        if tgt != hold:
            if tgt != 0.0 and (hold == 0.0 or np.sign(tgt) != np.sign(hold)):
                en[t] = 1.0
            k[t] += abs(tgt - hold) * cost
            hold = tgt
        # intraday, with protective stop
        if hold != 0.0:
            exit_px = None
            if sl is not None:
                # gap through the stop -> fill at the open; otherwise at the stop. A same-bar stop entry that also
                # touches the stop is assumed stopped out (conservative ordering).
                if hold > 0 and l_[t] <= sl:
                    exit_px = min(entry_px, sl)
                elif hold < 0 and h_[t] >= sl:
                    exit_px = max(entry_px, sl)
            if exit_px is not None:
                g[t] += hold * (exit_px / entry_px - 1.0)
                k[t] += abs(hold) * (cost + roll)
                ex[t] = 1.0
                hold = 0.0; tgt = 0.0; sl = None; scl = None; held = 0
            else:
                g[t] += hold * (ct / entry_px - 1.0)
                k[t] += abs(hold) * roll
                if cy is not None and cy[t] == cy[t]:
                    k[t] += hold * cy[t]
                if tr_ is not None and tr_[t] == tr_[t]:
                    lvl = ct - tr_[t] if hold > 0 else ct + tr_[t]
                    sl = lvl if sl is None else (max(sl, lvl) if hold > 0 else min(sl, lvl))
                ex[t] = 1.0
                held += 1
        # close: decide next target
        if rs[t]:
            tgt = 0.0; pend = None; sl = None; scl = None; held = 0
            continue
        if S is not None:
            s = S_[t]
            if s != s:
                s = 0.0
            if s == 0:
                tgt = 0.0
            elif wd is not None:
                tgt = s * wd[t] if wd[t] == wd[t] else 0.0
            elif hold != 0.0 and np.sign(s) == np.sign(hold):
                tgt = hold            # keep the entry weight while the signal persists
            else:
                wt = w_[t]
                tgt = s * wt if wt == wt else 0.0
        else:
            if hold != 0.0:
                xc = scl is not None and ((hold > 0 and ct < scl) or (hold < 0 and ct > scl))
                if X_[t] or held >= H or xc:
                    tgt = 0.0; sl = None; scl = None; held = 0
                else:
                    tgt = hold
            else:
                tgt = 0.0
                if E_[t] and w_[t] == w_[t]:
                    if si is not None:
                        if si[t] == si[t]:
                            pend = si[t]; pw = w_[t]
                    else:
                        tgt = direction * w_[t]; held = 0
                    if so is not None:
                        sl = so[t] if so[t] == so[t] else None
                    if sc is not None:
                        scl = sc[t] if sc[t] == sc[t] else None
    if path is not None:
        path.append((tgt, pend, sl))
    return g, k, en, ex


def overnight(o, c, w, on, cost):
    """hold close t -> open t+1 whenever on[t] (market-on-close entry, market-on-open exit)"""
    T = len(c)
    g = np.zeros(T); k = np.zeros(T); en = np.zeros(T); ex = np.zeros(T)
    for t in range(T - 1):
        if on[t] and w[t] == w[t] and c[t] > 0 and o[t + 1] > 0:
            g[t + 1] = w[t] * (o[t + 1] / c[t] - 1.0)
            k[t + 1] = 2 * w[t] * cost
            en[t + 1] = 1.0; ex[t + 1] = 1.0
    return g, k, en, ex


def vol_weight(c, target=0.01, n=20, cap=2.0):
    r = ret(c)
    sd = rstd(r, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.minimum(target / sd, cap)
    w[~np.isfinite(w)] = np.nan
    return w


# ---------------------------------------------------------------- metrics
def sharpe(r, ann):
    r = r[np.isfinite(r)]
    if len(r) < 20:
        return np.nan
    s = r.std()
    return np.nan if s == 0 else r.mean() / s * np.sqrt(ann)

def window_metrics(port_g, port_k, entries, expo, active, years, mask, ann, bench=None):
    """port_g/port_k: [K, T] portfolio gross return and cost; entries/expo: [K, T] counts; active: [T] instruments
    active. Returns dict of arrays [K] for the window mask."""
    G = port_g[:, mask]; C = port_k[:, mask]
    yr = years[mask]
    out = {}
    for m, key in ((1.0, "s"), (2.0, "s2"), (0.0, "sg")):
        R = G - m * C
        mu = R.mean(axis=1); sd = R.std(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            out[key] = np.where(sd > 0, mu / sd * np.sqrt(ann), np.nan)
    R = G - C
    out["ar"] = R.mean(axis=1) * ann
    if bench is not None:                 # appraisal ratio vs the benchmark stream (AP-1a)
        Bm = bench[mask]
        bc = Bm - Bm.mean()
        vb = (bc ** 2).mean()
        Rc = R - R.mean(axis=1, keepdims=True)
        beta = (Rc * bc).mean(axis=1) / vb if vb > 0 else np.zeros(R.shape[0])
        resid = Rc - beta[:, None] * bc
        alpha = R.mean(axis=1) - beta * Bm.mean()
        rs = resid.std(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            out["a"] = np.where(rs > 0, alpha / rs * np.sqrt(ann), np.nan)
        out["beta"] = beta
    cum = np.cumsum(R, axis=1)
    out["dd"] = np.max(np.maximum.accumulate(np.maximum(cum, 0), axis=1) - cum, axis=1)
    uy = np.unique(yr)
    pos = np.zeros(R.shape[0])
    for y in uy:
        pos += (R[:, yr == y].sum(axis=1) > 0)
    out["py"] = pos / max(len(uy), 1)
    nact = np.zeros(R.shape[0])                    # AP-1c: years with >= 1 exposed day (positive years are a subset)
    E_ = expo[:, mask] if expo.ndim == 2 else np.broadcast_to(expo[mask], R.shape)
    for y in uy:
        nact += (E_[:, yr == y] > 0).any(axis=1)
    out["nya"] = nact
    out["pya"] = np.where(nact > 0, pos / np.maximum(nact, 1), np.nan)
    out["n"] = entries[:, mask].sum(axis=1)
    act = active[:, mask].sum(axis=1) if active.ndim == 2 else np.full(G.shape[0], active[mask].sum())
    out["ex"] = expo[:, mask].sum(axis=1) / np.maximum(act, 1)
    return out

def encode(m, i):
    """compact tuple for config i: s,s2,n,py,ar,dd,ex  (Sharpe x100, trades, % years +, ann ret %x10, maxDD %x10, exposure %)"""
    f = lambda x, s: "NA" if not np.isfinite(x) else str(int(round(x * s)))
    return ",".join([f(m["s"][i], 100), f(m["s2"][i], 100), f(m["n"][i], 1), f(m["py"][i], 100),
                     f(m["ar"][i], 1000), f(m["dd"][i], 1000), f(m["ex"][i], 100)])

B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
# fixed-width base-62 record per config (15 chars): s, s2 (Sharpe x100, offset 1922, 2 chars; NA = 'zz'), n (3 chars),
# py (% years positive, 2), ar (ann. net return x1000, offset 1922, 2), dd (max DD x1000, 2), ex (exposure x1000, 2)
FIELDS = (("s", 100, 1922, 2), ("s2", 100, 1922, 2), ("n", 1, 0, 3), ("py", 100, 0, 2), ("ar", 1000, 1922, 2),
          ("dd", 1000, 0, 2), ("ex", 1000, 0, 2))

def b62(v, width):
    out = ""
    for _ in range(width):
        out = B62[v % 62] + out
        v //= 62
    return out

def encode62(m, i):
    rec = ""
    for key, sc, off, wd in FIELDS:
        x = m[key][i]
        top = 62 ** wd - 1
        if not np.isfinite(x):
            rec += b62(top, wd)
            continue
        v = int(round(x * sc)) + off
        rec += b62(min(max(v, 0), top - 1), wd)
    return rec

def decode62(rec):
    out, pos = {}, 0
    for key, sc, off, wd in FIELDS:
        v = 0
        for ch in rec[pos:pos + wd]:
            v = v * 62 + B62.index(ch)
        pos += wd
        out[key] = float("nan") if v == 62 ** wd - 1 else (v - off) / sc
    return out

RFIELDS = (("s", 100), ("s2", 100), ("n", 1), ("py", 100), ("ar", 1000), ("dd", 1000), ("a", 100))

def encode_txt(m, i):
    """human-readable record: s,s2,n,py,ar,dd (Sharpe x100, 2x-cost Sharpe x100, trades, % years positive,
    ann. net return x1000, max drawdown x1000); NA when undefined"""
    return ",".join("NA" if (k not in m or not np.isfinite(m[k][i])) else str(int(round(m[k][i] * sc))) for k, sc in RFIELDS)

def decode_txt(rec):
    vals = rec.split(",")
    return {k: (float("nan") if v == "NA" else int(v) / sc) for (k, sc), v in zip(RFIELDS, vals)}

def pack(items, maxlen=198):
    """pack strings into chunks of <= maxlen characters separated by ';'"""
    chunks, cur = [], ""
    for s in items:
        add = s if not cur else ";" + s
        if len(cur) + len(add) > maxlen:
            chunks.append(cur); cur = s
        else:
            cur += add
    if cur:
        chunks.append(cur)
    return chunks


# ---------------------------------------------------------------- look-ahead perturbation test
def lookahead_test(sigfn, d, p, cuts=(0.4, 0.6, 0.8), seed=7):
    """Perturb all bars after a cut (random multiplicative noise on OHLCV) and check that every output array of the
    signal function is unchanged up to and including the cut bar. Returns the number of violations."""
    rng = np.random.default_rng(seed)
    d = {k: v for k, v in d.items() if k != "_m"}
    base = sigfn(dict(d), p)
    T = len(d["c"])
    bad = 0
    for cf in cuts:
        cut = int(T * cf)
        d2 = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in d.items()}   # fresh dict: no memo
        noise = np.exp(rng.normal(0, 0.05, T - cut - 1))
        for key in ("o", "h", "l", "c"):
            d2[key][cut + 1:] = d2[key][cut + 1:] * noise
        d2["h"][cut + 1:] = np.maximum.reduce([d2["h"][cut + 1:], d2["o"][cut + 1:], d2["c"][cut + 1:]])
        d2["l"][cut + 1:] = np.minimum.reduce([d2["l"][cut + 1:], d2["o"][cut + 1:], d2["c"][cut + 1:]])
        d2["v"][cut + 1:] = d2["v"][cut + 1:] * np.exp(rng.normal(0, 0.3, T - cut - 1))
        if "fund" in d2:
            d2["fund"][cut + 1:] = d2["fund"][cut + 1:] + rng.normal(0, 1e-4, T - cut - 1)
        alt = sigfn(d2, p)
        for a, b_ in zip(_arrays(base), _arrays(alt)):
            x = np.nan_to_num(np.asarray(a, dtype=float)[:cut + 1], nan=-9e9)
            y = np.nan_to_num(np.asarray(b_, dtype=float)[:cut + 1], nan=-9e9)
            if not np.allclose(x, y, rtol=1e-9, atol=1e-12):
                bad += 1
    return bad

def _arrays(spec):
    return [v for v in spec.values() if isinstance(v, np.ndarray)]
