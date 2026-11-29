# SWING parity test data (infrastructure test, NOT an empirical experiment).
# Deterministic synthetic OHLCV generated with a pure-Python linear congruential generator, so the input is bit-identical
# locally and in QuantConnect regardless of numpy RNG versions. The same engine code is run on it in both places and
# the outputs are compared (tools/parity_check.py).
import math
import numpy as np
from sw_run import prep

A, C, MOD = 6364136223846793005, 1442695040888963407, 2 ** 64


class LCG:
    def __init__(self, seed):
        self.s = (seed * 2654435761 + 12345) % MOD

    def u(self):
        self.s = (A * self.s + C) % MOD
        return ((self.s >> 11) + 0.5) / float(2 ** 53)

    def n(self):                                   # Box-Muller standard normal
        u1, u2 = self.u(), self.u()
        return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def make_inst(t, cls, seed, n=3200, start="2004-01-02", vol=0.012, weekdays=True):
    g = LCG(seed)
    d0 = np.datetime64(start, "D")
    dates = []
    k = 0
    while len(dates) < n:
        d = d0 + k
        k += 1
        if weekdays and int((d.astype("int64") - 4) % 7) >= 5:
            continue
        dates.append(d)
    dates = np.array(dates, dtype="datetime64[D]")
    o = np.empty(n); h = np.empty(n); l = np.empty(n); c = np.empty(n); v = np.empty(n)
    px = 100.0
    for i in range(n):
        z = g.n()
        z = z * (1.8 if g.u() < 0.05 else 1.0)       # occasional larger moves (fat tails)
        op = px * math.exp(vol / 3.0 * g.n())
        cl = op * math.exp(vol * z * 0.9 + 0.0002 * math.sin(i / 37.0))
        hi = max(op, cl) * math.exp(abs(vol / 2.0 * g.n()))
        lo = min(op, cl) * math.exp(-abs(vol / 2.0 * g.n()))
        o[i], h[i], l[i], c[i] = op, hi, lo, cl
        v[i] = math.exp(10.0 + 0.5 * g.n())
        px = cl
    return prep({"cls": cls, "t": t, "dates": dates, "o": o, "h": h, "l": l, "c": c, "v": v})


ETF_NAMES = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "GLD", "SLV", "USO",
             "UNG", "TLT", "IEF", "SHY", "HYG", "LQD", "EEM", "EFA", "FXI"]


def parity_universe():
    insts = [make_inst(t, "ETF", 1000 + i, n=3200 - (i % 4) * 120) for i, t in enumerate(ETF_NAMES)]
    vix = make_inst("VIX", "ETF", 7, n=3200)
    aux = {"VIX": (vix["dates"], vix["c"])}
    for x in insts:
        aux[x["t"]] = (x["dates"], x["c"])
    return insts, aux


def parity_configs(configs):
    """deterministic stratified subset of the registry's ETF configs: up to 3 per code label (first, middle, last) plus
    every 120th overlay config (H061 / H072); capped at 150"""
    etf = [c for c in configs() if c["u"] == "ETF"]
    by = {}
    for c in etf:
        by.setdefault(c["h"], []).append(c)
    out = []
    for h in sorted(by):
        g = by[h]
        if h in ("H061", "H072"):
            out += g[::120]
        else:
            for j in sorted({0, len(g) // 2, len(g) - 1}):
                out.append(g[j])
    return out[:150]


WIN = {"DISC": (np.datetime64("2004-01-01"), np.datetime64("2011-12-31")),
       "VAL": (np.datetime64("2012-01-01"), np.datetime64("2016-12-31"))}
