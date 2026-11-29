"""Local tests of the SWING engine on synthetic data (no market data needed):
1. look-ahead perturbation test for every hypothesis and direction;
2. simulator accounting checks against hand-computed cases;
3. null test: on random-walk data, Sharpe distribution of all configs should be centred near zero gross;
4. timing per config-instrument."""
import sys, time, itertools
import numpy as np
sys.path.insert(0, "../qc"); sys.path.insert(0, "../tools")
from sw_lib import simulate, lookahead_test
from sw_run import prep, run_universe, lookahead_suite
from grids import configs

rng = np.random.default_rng(1)

def synth(t, n, start="2000-01-03", vol=0.012, cal="B"):
    dates = np.arange(np.datetime64(start), np.datetime64(start) + 3 * n, dtype="datetime64[D]")
    if cal == "B":
        dates = dates[np.is_busday(dates)]
    dates = dates[:n]
    r = rng.standard_t(4, n) * vol / np.sqrt(2)
    c = 100 * np.exp(np.cumsum(r))
    o = c * np.exp(rng.normal(0, vol / 3, n)); o[1:] = c[:-1] * np.exp(rng.normal(0, vol / 3, n - 1))
    h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, vol / 2, n)))
    l = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, vol / 2, n)))
    v = np.exp(rng.normal(10, 0.5, n))
    return prep({"cls": "ETF", "t": t, "dates": dates, "o": o, "h": h, "l": l, "c": c, "v": v})

# ---- 2. simulator accounting
o = np.array([100, 100, 110, 121, 121.0]); c = np.array([100, 105, 115, 120, 125.0])
h = np.maximum(o, c) + 1; l = np.minimum(o, c) - 1; w = np.ones(5)
S = np.array([1, 1, 0, 0, 0.0])          # decide long at close 0 -> in at open 1; exit decided close 1 -> out open 2... S[1]=1 keeps
g, k, en, ex = simulate(o, h, l, c, w, 0.001, 0.0, S=S)
# day1: in at open 100 -> close 105: +5%; day2: overnight 105->110 (+4.76%), exit at open 2 (S[1]=1 keep -> exit decided at close 2)
assert abs(g[1] - 0.05) < 1e-12, g
assert abs(g[2] - (110 / 105 - 1 + 115 / 110 - 1)) < 1e-12, g
assert abs(g[3] - (121 / 115 - 1)) < 1e-12 and g[4] == 0, g
assert abs(k.sum() - 0.002) < 1e-12 and en.sum() == 1, (k, en)
# stop entry: level 112 on bar 2 (o=110,h=116): fill at 112 -> close 115
E = np.array([0, 1, 0, 0, 0.0]) > 0; X = np.zeros(5) > 0
g, k, en, ex = simulate(o, h, l, c, w, 0.0, 0.0, E=E, X=X, H=1, stop_in=np.full(5, 112.0))
assert abs(g[2] - (115 / 112 - 1)) < 1e-12 and abs(g[3] - (121 / 115 - 1)) < 1e-12 and g[4] == 0, g
# protective stop gap-through: long from open 1, stop 104 -> bar 2 low 109, no hit; stop 112 on bar 3: o=121 -> no
g, k, en, ex = simulate(o, h, l, c, w, 0.0, 0.0, E=np.array([1, 0, 0, 0, 0.0]) > 0, X=X, H=10, stop_out=np.full(5, 99.5))
assert abs(g[1] - (99.5 / 100 - 1)) < 1e-12 and g[2] == 0, g     # bar1 low 99 <= 99.5 -> stopped at 99.5
# short mirror of the first case
g, k, en, ex = simulate(o, h, l, c, w, 0.0, 0.0, S=-S)
assert abs(g[1] + 0.05) < 1e-12
print("simulator accounting: OK")

# ---- 1. look-ahead suite on all hypotheses
inst = synth("X", 1500)
bad = lookahead_suite([inst], configs())
viol = {k: v for k, v in bad.items() if v > 0}
print("look-ahead tests:", len(bad), "violations:", viol)
assert not viol

# ---- 3./4. null run on a synthetic universe of 6 random walks, DISC window only
insts = [synth(f"S{i}", 4600) for i in range(6)]
cf = [c for c in configs() if c["u"] == "ETF"]
t0 = time.time()
res, info, _ = run_universe(insts, cf, {"DISC": (np.datetime64("1998-01-01"), np.datetime64("2017-12-31"))})
dt = time.time() - t0
m = res["DISC"]
print("configs", len(cf), "instruments", len(insts), "sec", round(dt, 1), "ms per config-instrument", round(1000 * dt / len(cf) / len(insts), 2))
sg = m["sg"]; s = m["s"]
print("null gross Sharpe: mean %.3f sd %.3f  min %.2f max %.2f; share >0.5: %.3f" % (np.nanmean(sg), np.nanstd(sg), np.nanmin(sg), np.nanmax(sg), np.mean(sg > 0.5)))
print("null net Sharpe:   mean %.3f; share passing S>=0.5: %.3f" % (np.nanmean(s), np.mean(s >= 0.5)))
print("window", info)
assert abs(np.nanmean(sg)) < 0.15
