# SWING batch runner (pure numpy/pandas): calendar fields, costs, per-config simulation, portfolio aggregation per
# universe, window metrics and compact encoding. Called by the QC main file with in-memory data; tested locally.
import time
import numpy as np
import pandas as pd
from sw_lib import simulate, vol_weight, window_metrics, encode, lookahead_test
from sw_sig import SIG

WARMUP = 252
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


def run_spec(d, cfg, cost, roll, reset=None):
    p = {k: v for k, v in cfg.items() if k not in ("h", "u", "id")}
    spec = SIG[cfg["h"]](d, p)
    kw = dict(S=spec.get("S"), E=spec.get("E"), X=spec.get("X"), H=spec.get("H", 0),
              stop_in=spec.get("si"), limit_in=spec.get("li"), stop_out=spec.get("so"), stop_close=spec.get("sc"),
              reset=reset, direction=cfg["dir"])
    return simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cost, roll, **kw)


def run_universe(insts, cfgs, windows, ann=None, budget=None):
    """insts: list of prepped instruments of one universe; cfgs: configs for this universe; windows: dict name ->
    (start datetime64, end datetime64). Returns (dict name -> metrics dict of arrays [K]), info dict."""
    t0 = time.time()
    alld = np.unique(np.concatenate([x["dates"] for x in insts]))
    T, K = len(alld), len(cfgs)
    PG = np.zeros((K, T)); PK = np.zeros((K, T)); EN = np.zeros((K, T)); EX = np.zeros((K, T)); ACT = np.zeros(T)
    bounds = [w[1] for w in windows.values()]
    for d in insts:
        idx = np.searchsorted(alld, d["dates"])
        act = np.isfinite(d["w"])
        ACT[idx] += act
        reset = np.zeros(len(d["dates"]), dtype=bool)
        for bd in bounds:                      # force flat at the last bar of every window
            j = np.searchsorted(d["dates"], np.datetime64(bd, "D"), side="right") - 1
            if 0 <= j < len(reset) - 1:
                reset[j] = True
        for k, cf in enumerate(cfgs):
            cost, roll = cost_of(d["cls"], d["t"], cf["dir"])
            g, kc, en, ex = run_spec(d, cf, cost, roll, reset)
            PG[k, idx] += g; PK[k, idx] += kc; EN[k, idx] += en; EX[k, idx] += ex
    div = np.maximum(ACT, 1.0)
    PG /= div; PK /= div
    years = pd.DatetimeIndex(alld).year.values
    out = {}
    info = {"T": T, "K": K, "sec": round(time.time() - t0, 1)}
    for name, (a, z) in windows.items():
        m = (alld >= a) & (alld <= z) & (ACT > 0)
        if m.sum() < 60:
            out[name] = None
            continue
        span = (alld[m][-1] - alld[m][0]).astype(int) / 365.25
        an = ann or (m.sum() / max(span, 1e-9))
        out[name] = window_metrics(PG, PK, EN, EX, ACT, years, m, an)
        info[name] = (str(alld[m][0]), str(alld[m][-1]), int(m.sum()), round(an, 1))
    return out, info, (PG, PK, alld, ACT)


def lookahead_suite(insts, cfgs):
    """one look-ahead perturbation test per (hypothesis, direction) on the first instrument with enough data"""
    seen = {}
    d = max(insts, key=lambda x: len(x["c"]))
    for cf in cfgs:
        key = (cf["h"], cf["dir"])
        if key in seen:
            continue
        p = {k: v for k, v in cf.items() if k not in ("h", "u", "id")}
        base = {k: v for k, v in d.items() if k != "_m"}
        seen[key] = lookahead_test(SIG[cf["h"]], base, p)
    return seen
