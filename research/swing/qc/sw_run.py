# SWING batch runner (pure numpy/pandas): calendar fields, costs, per-config simulation, portfolio aggregation per
# universe, window metrics and compact encoding. Called by the QC main file with in-memory data; tested locally.
import time
import numpy as np
import pandas as pd
from sw_lib import simulate, vol_weight, window_metrics, lookahead_test, overnight
from sw_sig import SIG
from sw_xs import XS, panel, xs_lookahead_test
from sw_hr import HR, run_hr, hr_lookahead_test
from sw_m15 import M15, run_m15, m15_lookahead_test

WARMUP = 252
LAST_BENCH = {}            # universe class -> (dates, equal-risk buy-and-hold net stream) of the last run_universe call
LAST_EX = {}               # exposure matrix [K, T] of the last run_universe call (AP-1c audit, mode YRS)
# cost per side (fraction of notional) and holding cost per year (roll / financing / borrow), base scenario.
# Sources and reasoning: costs.md. Multipliers 0.5 / 1 / 1.5 / 2 / 3 are applied to the whole cost stream.
FUT_COST = {"ES": 1.0, "NQ": 1.0, "YM": 1.0, "RTY": 1.5, "ZN": 1.0, "ZB": 1.0, "6E": 1.0, "6J": 1.0, "GC": 2.0,
            "SI": 2.0, "HG": 2.0, "CL": 2.0, "NG": 4.0, "ZC": 3.0, "ZS": 3.0, "ZW": 3.0}
FUT_ROLLS = {"ES": 4, "NQ": 4, "YM": 4, "RTY": 4, "ZN": 4, "ZB": 4, "6E": 4, "6J": 4, "GC": 6, "SI": 5, "HG": 5,
             "CL": 12, "NG": 12, "ZC": 5, "ZS": 6, "ZW": 5}
ETF_T1 = {"SPY", "QQQ", "IWM", "DIA"}
ETF_T3 = {"USO", "UNG", "FXI"}


def cost_of(cls, t, direction):
    """returns (cost per side, holding cost per day) for a class/ticker/direction"""
    if cls == "FUT":
        c = FUT_COST.get(t, 2.0) * 1e-4
        return c, FUT_ROLLS.get(t, 4) * 2 * c / 252.0
    if cls == "ETF":
        c = (1.5 if t in ETF_T1 else 5.0 if t in ETF_T3 else 3.0) * 1e-4
        return c, (0.005 / 252.0 if direction < 0 else 0.0)          # short borrow 0.5 %/yr (assumption)
    if cls == "FX":
        c = (5.0 if "CZK" in t else 1.5 if t in ("EURJPY", "EURGBP") else 1.0) * 1e-4
        return c, 0.005 / 252.0                                       # financing/swap 0.5 %/yr (assumption)
    if cls == "CRY":
        return 15e-4, 0.0
    if cls == "EQ":
        return 5e-4, (0.01 / 252.0 if direction < 0 else 0.0)        # single stocks: 5 bp/side, short borrow 1 %/yr (assumption)
    if cls == "PERP":
        return 5e-4, 0.0                                              # funding enters via the 'fund' carry array
    return 5e-4, 0.0


def calendar_fields(dates):
    """dates: numpy datetime64[D] array (trading dates). Adds weekday, ISO week id, trading-day-of-month and business
    days left in the month after each date (calendar-only, known in advance)."""
    di = pd.DatetimeIndex(dates)
    dow = di.dayofweek.values.astype(int)
    iso = di.isocalendar()
    wk = (iso["year"].values.astype(int) * 100 + iso["week"].values.astype(int))
    mo = di.year.values * 100 + di.month.values
    dom = np.ones(len(dates), dtype=int)
    for i in range(1, len(dates)):
        dom[i] = dom[i - 1] + 1 if mo[i] == mo[i - 1] else 1
    me = (di + pd.offsets.MonthEnd(0)).values.astype("datetime64[D]")
    bdl = np.busday_count((dates + np.timedelta64(1, "D")).astype("datetime64[D]"), me + np.timedelta64(1, "D"))
    return {"dow": dow, "wk": wk, "mo": mo, "dom": dom, "bdl": bdl}


def prep(inst):
    """inst: dict cls, t, dates (datetime64[D]), o,h,l,c,v (float arrays). Adds calendar, weights, warm-up mask."""
    d = dict(inst)
    d.update(calendar_fields(d["dates"]))
    d["w"] = vol_weight(d["c"])
    d["w"][:WARMUP] = np.nan
    return d


def get_spec(d, cfg):
    p = {k: v for k, v in cfg.items() if k not in ("h", "u", "id", "base", "st")}
    if cfg["h"] in ("H061", "H072"):
        p["dir"] = cfg["dir"]
    if cfg["h"] == "H072":            # trailing ATR (chandelier) stop overlay (H072)
        spec = dict(SIG[cfg["base"]](d, p))
        from sw_lib import atr as _atr
        a = d.setdefault("_m", {}).setdefault(("atr", 14), _atr(d["h"], d["l"], d["c"], 14))
        spec["tr"] = cfg["st"] * a
        return spec
    if cfg["h"] == "H061":            # protective ATR stop overlay on an event hypothesis (H061)
        spec = dict(SIG[cfg["base"]](d, p))
        from sw_lib import atr as _atr
        a = d.setdefault("_m", {}).setdefault(("atr", 14), _atr(d["h"], d["l"], d["c"], 14))
        lv = d["c"] - cfg["st"] * a if cfg["dir"] > 0 else d["c"] + cfg["st"] * a
        if spec.get("so") is not None:      # keep the tighter of the base stop and the overlay stop
            lv = np.fmax(lv, spec["so"]) if cfg["dir"] > 0 else np.fmin(lv, spec["so"])
        spec["so"] = lv
        return spec
    return SIG[cfg["h"]](d, p)


def run_spec(d, cfg, cost, roll, reset=None):
    spec = get_spec(d, cfg)
    kw = dict(S=spec.get("S"), E=spec.get("E"), X=spec.get("X"), H=spec.get("H", 0),
              stop_in=spec.get("si"), limit_in=spec.get("li"), stop_out=spec.get("so"), stop_close=spec.get("sc"),
              reset=reset, direction=cfg["dir"], carry=d.get("fund"), trail=spec.get("tr"), dates=d.get("dates"))
    return simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cost, roll, **kw)


def run_xs(P, cf, reset_of):
    """simulate one cross-sectional / cross-asset config; yields (instrument, g, k, en, ex)"""
    p = {k: v for k, v in cf.items() if k not in ("h", "u", "id")}
    for key, sp in XS[cf["h"]](P, p).items():
        t = sp.get("leg", key)
        d = P["insts"][t]
        dr = cf["dir"] * sp.get("sign", 1)
        cost, roll = cost_of(d["cls"], t, dr)
        if "ON" in sp:
            yield t, overnight(d["o"], d["c"], d["w"], sp["ON"], cost)
            continue
        if "scale" in sp:
            wd = sp["scale"].copy(); wd[~np.isfinite(d["w"])] = np.nan
            yield t, simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cost, roll, S=sp["S"], wdaily=wd, reset=reset_of[t], direction=dr)
            continue
        S = sp.get("S")
        if sp.get("ls"):                   # combined long/short: legs simulated separately with their own costs
            cl, rl = cost_of(d["cls"], t, 1); cs_, rs_ = cost_of(d["cls"], t, -1)
            gL = simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cl, rl, S=np.maximum(S, 0), reset=reset_of[t], direction=1, dates=d.get("dates"))
            gS = simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cs_, rs_, S=np.minimum(S, 0), reset=reset_of[t], direction=-1, dates=d.get("dates"))
            yield t, tuple(a_ + b2 for a_, b2 in zip(gL, gS))
            continue
        if S is not None and sp.get("sign", 1) < 0:
            S = -S
        yield t, simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cost, roll, S=S, E=sp.get("E"), X=sp.get("X"),
                          H=sp.get("H", 0), reset=reset_of[t], direction=dr, dates=d.get("dates"))


def run_universe(insts, cfgs, windows, ann=None, aux=None):
    """insts: prepped instruments of one universe; cfgs: configs for this universe; windows: name -> (start, end).
    Portfolio return per day = sum of instrument streams / number of instruments the config can trade that day."""
    t0 = time.time()
    alld = np.unique(np.concatenate([x["dates"] for x in insts]))
    T, K = len(alld), len(cfgs)
    PG = np.zeros((K, T)); PK = np.zeros((K, T)); EN = np.zeros((K, T)); EX = np.zeros((K, T)); ACT = np.zeros((K, T))
    bounds = [w[1] for w in windows.values()]
    reset_of, idx_of, act_of = {}, {}, {}
    for d in insts:
        idx_of[d["t"]] = np.searchsorted(alld, d["dates"])
        act_of[d["t"]] = np.isfinite(d["w"]).astype(float)
        reset = np.zeros(len(d["dates"]), dtype=bool)
        for bd in bounds:                      # force flat at the last bar of every window
            j = np.searchsorted(d["dates"], np.datetime64(bd, "D"), side="right") - 1
            if 0 <= j < len(reset) - 1:
                reset[j] = True
        reset_of[d["t"]] = reset
    sig = [k for k, c in enumerate(cfgs) if c["h"] in SIG or c["h"] in ("H061", "H072")]
    xs = [k for k, c in enumerate(cfgs) if c["h"] in XS]
    for d in insts:
        idx = idx_of[d["t"]]
        for k in sig:
            cf = cfgs[k]
            cost, roll = cost_of(d["cls"], d["t"], cf["dir"])
            g, kc, en, ex = run_spec(d, cf, cost, roll, reset_of[d["t"]])
            PG[k, idx] += g; PK[k, idx] += kc; EN[k, idx] += en; EX[k, idx] += ex; ACT[k, idx] += act_of[d["t"]]
    hr = [k for k, c in enumerate(cfgs) if c["h"] in HR]
    for d in insts:
        if "hb" not in d:
            continue
        idx = idx_of[d["t"]]
        for k in hr:
            cost, roll = cost_of(d["cls"], d["t"], cfgs[k]["dir"])
            g, kc, en, ex = run_hr(d, d["hb"], cfgs[k], cost, roll)
            hact = act_of[d["t"]] * (d["dates"] >= d["hb"]["t"][0].astype("datetime64[D]"))   # active only with hourly data
            PG[k, idx] += g; PK[k, idx] += kc; EN[k, idx] += en; EX[k, idx] += ex; ACT[k, idx] += hact
    m15 = [k for k, c in enumerate(cfgs) if c["h"] in M15]
    for d in insts:
        if "mb" not in d:
            continue
        idx = idx_of[d["t"]]
        mact = act_of[d["t"]] * (d["dates"] >= d["mb"]["t"][0].astype("datetime64[D]"))
        for k in m15:
            cost, roll = cost_of(d["cls"], d["t"], cfgs[k]["dir"])
            g, kc, en, ex = run_m15(d, d["mb"], cfgs[k], cost, roll)
            PG[k, idx] += g; PK[k, idx] += kc; EN[k, idx] += en; EX[k, idx] += ex; ACT[k, idx] += mact
    if xs:
        P = panel(insts, aux or {})
        for k in xs:
            used = set()
            for t, (g, kc, en, ex) in run_xs(P, cfgs[k], reset_of):
                idx = idx_of[t]
                PG[k, idx] += g; PK[k, idx] += kc; EN[k, idx] += en; EX[k, idx] += ex
                if t not in used:
                    ACT[k, idx] += act_of[t]; used.add(t)
    with np.errstate(invalid="ignore"):
        PG = PG / np.maximum(ACT, 1.0); PK = PK / np.maximum(ACT, 1.0)
    # equal-risk buy-and-hold benchmark of the universe (always long, same weights and costs), AP-1a
    BG = np.zeros(T); BA = np.zeros(T)
    for d in insts:
        cost, roll = cost_of(d["cls"], d["t"], 1)
        g, kc, en, ex = simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cost, roll, S=np.ones(len(d["c"])), reset=reset_of[d["t"]])
        BG[idx_of[d["t"]]] += g - kc; BA[idx_of[d["t"]]] += act_of[d["t"]]
    BEN = BG / np.maximum(BA, 1.0)
    LAST_BENCH[insts[0]["cls"]] = (alld, BEN, BA > 0)
    LAST_EX["EX"] = EX
    years = pd.DatetimeIndex(alld).year.values
    ACT1 = ACT.max(axis=0)
    out = {}
    info = {"T": T, "K": K, "sec": round(time.time() - t0, 1)}
    for name, (a, z) in windows.items():
        m = (alld >= a) & (alld <= z) & (ACT1 > 0)
        if m.sum() < 60:
            out[name] = None
            continue
        span = (alld[m][-1] - alld[m][0]).astype(int) / 365.25
        an = ann or (m.sum() / max(span, 1e-9))
        out[name] = window_metrics(PG, PK, EN, EX, ACT, years, m, an, bench=BEN)
        bm = BEN[m]
        info[name] = (str(alld[m][0]), str(alld[m][-1]), int(m.sum()), round(an, 1), "BH_S", round(float(bm.mean() / bm.std() * np.sqrt(an)), 2))
    return out, info, (PG, PK, alld, ACT)


def lookahead_suite(insts, cfgs, aux=None):
    """one look-ahead perturbation test per (hypothesis, direction): single-instrument signals on the longest
    instrument, cross-sectional signals on the whole panel"""
    seen = {}
    d = max(insts, key=lambda x: len(x["c"]))
    for cf in cfgs:
        key = (cf["h"], cf.get("base"), cf["dir"])
        if key in seen:
            continue
        p = {k: v for k, v in cf.items() if k not in ("h", "u", "id")}
        if cf["h"] in M15:
            dm = max([x for x in insts if "mb" in x], key=lambda x: len(x["mb"]["t"]), default=None)
            seen[key] = m15_lookahead_test(cf, dm, dm["mb"]) if dm is not None else -1
        elif cf["h"] in HR:
            dh = max([x for x in insts if "hb" in x], key=lambda x: len(x["hb"]["t"]), default=None)
            seen[key] = hr_lookahead_test(cf, dh, dh["hb"]) if dh is not None else -1
        elif cf["h"] in XS:
            seen[key] = xs_lookahead_test(XS[cf["h"]], insts, aux or {}, p)
        else:
            base = {k: v for k, v in d.items() if k != "_m"}
            seen[key] = lookahead_test(lambda dd, pp, cf=cf: get_spec(dd, cf), base, p)
    return seen


# ---------------------------------------------------------------- validation (frozen candidates only)
def run_validate(insts, cfgs, cand, groups, windows, aux=None):
    """cfgs: all configs of the candidates' groups (needed for PBO / effective trials); cand: indices of frozen
    candidates in cfgs; groups: dict key -> list of indices. Only candidate-level VAL statistics and group-level
    PBO / effective-trial counts are returned; VAL metrics of non-candidates are never output."""
    from sw_val import cscv_pbo, block_bootstrap_p_fast, eff_trials, moments
    res, info, (PG, PK, alld, ACT) = run_universe(insts, cfgs, windows, aux=aux)
    ann = info["VAL"][3]
    a0, z0 = windows["VAL"]
    mV = (alld >= a0) & (alld <= z0)
    mD = (alld >= windows["DISC"][0]) & (alld <= windows["DISC"][1])
    yrs = pd.DatetimeIndex(alld).year.values
    out = {}
    reset_of, idx_of = {}, {}
    for d in insts:
        idx_of[d["t"]] = np.searchsorted(alld, d["dates"])
        reset = np.zeros(len(d["dates"]), dtype=bool)
        for (_, bd) in windows.values():
            j = np.searchsorted(d["dates"], np.datetime64(bd, "D"), side="right") - 1
            if 0 <= j < len(reset) - 1:
                reset[j] = True
        reset_of[d["t"]] = reset
    P = panel(insts, aux or {}) if any(cfgs[k]["h"] in XS for k in cand) else None
    for k in cand:
        cf = cfgs[k]
        rec = {}
        for mlt in (1.0, 1.5, 2.0, 3.0):
            R = (PG[k] - mlt * PK[k])[mV]
            rec[f"s{mlt}"] = R.mean() / R.std() * np.sqrt(ann) if R.std() > 0 else np.nan
        R = (PG[k] - PK[k])[mV]
        rec["pyV"] = int(sum(R[yrs[mV] == y].sum() > 0 for y in np.unique(yrs[mV])))
        rec["nyV"] = len(np.unique(yrs[mV]))
        rec["nV"] = res["VAL"]["n"][k]; rec["aV"] = res["VAL"]["a"][k]; rec["sD"] = res["DISC"]["s"][k]
        rec["skew"], rec["kurt"] = moments(R)
        rec["p"] = block_bootstrap_p_fast(R)
        # instrument concentration of VAL net P&L
        contrib = {}
        if cf["h"] in SIG or cf["h"] in ("H061", "H072"):
            for d in insts:
                cost, roll = cost_of(d["cls"], d["t"], cf["dir"])
                g, kc, en, ex = run_spec(d, cf, cost, roll, reset_of[d["t"]])
                v = np.zeros(len(alld)); v[idx_of[d["t"]]] = g - kc
                contrib[d["t"]] = v
        elif cf["h"] in HR:
            for d in insts:
                if "hb" not in d:
                    continue
                cost, roll = cost_of(d["cls"], d["t"], cf["dir"])
                g, kc, en, ex = run_hr(d, d["hb"], cf, cost, roll)
                v = np.zeros(len(alld)); v[idx_of[d["t"]]] = g - kc
                contrib[d["t"]] = v
        else:
            for t, (g, kc, en, ex) in run_xs(P, cf, reset_of):
                v = contrib.setdefault(t, np.zeros(len(alld)))
                v[idx_of[t]] += g - kc
        tot = {t: v[mV].sum() for t, v in contrib.items()}
        T_ = sum(tot.values())
        best = max(tot, key=tot.get) if tot else None
        rec["maxshare"] = (tot[best] / T_) if (best and T_ > 0) else np.nan
        if best:
            act = ACT[k].copy()
            num = (PG[k] - PK[k]) * np.maximum(act, 1.0) - contrib[best]
            dact = np.zeros(len(alld)); dact[idx_of[best]] = np.isfinite(next(d for d in insts if d["t"] == best)["w"])
            Rx = (num / np.maximum(act - dact, 1.0))[mV]
            rec["s_exbest"] = Rx.mean() / Rx.std() * np.sqrt(ann) if Rx.std() > 0 else np.nan
        else:
            rec["s_exbest"] = np.nan
        out[k] = rec
    gout = {}
    for key, ii in groups.items():
        Rg = (PG[ii] - PK[ii])
        pbo, nc, med = cscv_pbo(Rg[:, mD | mV])
        gout[key] = {"pbo": pbo, "nc": nc, "med": med, "neff": eff_trials(Rg[:, mD]), "K": len(ii)}
    return out, gout, info


MN_HYP = {"H076", "H077", "H078", "H079", "H083", "H084", "H085", "H086", "H087"}


def m_required(c):
    """AP-1c audit: instruments a configuration needs on a day before it can hold any position (signal-independent):
    market-neutral xs_ls constructions MN_MIN = 6; top-n cross-sectional rankings 2 x top; otherwise 1"""
    if c["h"] in MN_HYP or (c["h"] == "H082" and c.get("mode") == "XS"):
        return 6
    if "top" in c:
        return 2 * int(c["top"])
    return 1


def year_table(PG, PK, EX, ACT, alld, a, z, mreq=None):
    """AP-1c audit: per configuration and DISC calendar year -> (year, net return, exposed days, days with >= 1
    tradable instrument, days with >= m_required tradable instruments, window days). Window mask exactly as
    run_universe."""
    m = (alld >= a) & (alld <= z) & (ACT.max(axis=0) > 0)
    yrs = pd.DatetimeIndex(alld).year.values
    R = PG - PK
    out = []
    for k in range(PG.shape[0]):
        rows = []
        for y in np.unique(yrs[m]):
            mm = m & (yrs == y)
            rows.append((int(y), float(R[k, mm].sum()), int((EX[k, mm] > 0).sum()), int((ACT[k, mm] >= 1).sum()),
                         int((ACT[k, mm] >= (mreq[k] if mreq else 6)).sum()), int(mm.sum())))
        out.append(rows)
    return out


def year_summary(rows):
    """compact AP-1c audit summary of one configuration's year table:
    nY,posY | nA1,posA1 (>=1 exposed day) | nA20,posA20 (>=20 exposed days) | nE1,posE1 (>=126 days with >=1 tradable
    instrument) | nEm,posEm (>=126 days with >= m_required tradable instruments)"""
    def cnt(sel):
        r = [x for x in rows if sel(x)]
        return f"{len(r)},{sum(x[1] > 0 for x in r)}"
    return "|".join([cnt(lambda x: True), cnt(lambda x: x[2] >= 1), cnt(lambda x: x[2] >= 20), cnt(lambda x: x[3] >= 126), cnt(lambda x: x[4] >= 126)])
