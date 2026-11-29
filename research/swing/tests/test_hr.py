"""Local tests of the hourly module: synthetic hourly bars -> daily bars, look-ahead perturbation per config, timing."""
import sys, time
import numpy as np
sys.path.insert(0, "../qc"); sys.path.insert(0, "../tools")
from sw_run import prep, run_universe, lookahead_suite
from grids import configs
rng = np.random.default_rng(5)

def synth_h(t, cls, start="2010-01-03", days=2900, vol=0.003, hours=None):
    hours = hours or (24 if cls == "CRY" else 23)
    ts = []
    d0 = np.datetime64(start, "D")
    for i in range(days):
        day = d0 + i
        if cls != "CRY" and np.is_busday(day) is False:
            continue
        ts += [day.astype("datetime64[h]") + j for j in range(hours)]
    ts = np.array(ts, dtype="datetime64[h]")
    r = rng.standard_t(4, len(ts)) * vol / np.sqrt(2)
    c = 100 * np.exp(np.cumsum(r)); o = np.r_[100, c[:-1]] * np.exp(rng.normal(0, vol / 5, len(ts)))
    h = np.maximum(o, c) * np.exp(np.abs(rng.normal(0, vol / 2, len(ts)))); l = np.minimum(o, c) * np.exp(-np.abs(rng.normal(0, vol / 2, len(ts))))
    hb = {"t": ts, "o": o, "h": h, "l": l, "c": c}
    # daily bars = UTC days (cut-off at day end for the synthetic data)
    day = ts.astype("datetime64[D]"); ud, first = np.unique(day, return_index=True)
    last = np.r_[first[1:] - 1, len(ts) - 1]
    dd = {"cls": cls, "t": t, "dates": ud, "o": o[first], "c": c[last],
          "h": np.maximum.reduceat(h, first), "l": np.minimum.reduceat(l, first), "v": np.ones(len(ud))}
    x = prep(dd); x["hb"] = hb
    return x

for u, cls, n in (("FUT", "FUT", 4), ("CRY", "CRY", 2), ("FX", "FX", 3)):
    insts = [synth_h(f"{u}{i}", cls) for i in range(n)]
    cf = [c for c in configs() if c["u"] == u and c["h"] in ("R042", "R043", "R058", "H090")]
    if not cf:
        print(u, "no hourly configs"); continue
    t0 = time.time()
    la = lookahead_suite(insts, cf)
    res, info, _ = run_universe(insts, cf, {"DISC": (np.datetime64("2010-01-01"), np.datetime64("2017-12-31"))})
    m = res["DISC"]
    print(u, len(cf), "configs; lookahead", len(la), "viol", {k: v for k, v in la.items() if v}, "sec %.1f" % (time.time() - t0),
          "gross S mean %.2f sd %.2f" % (np.nanmean(m["sg"]), np.nanstd(m["sg"])), "trades med", np.nanmedian(m["n"]), "NaN", int(np.isnan(m["s"]).sum()))
