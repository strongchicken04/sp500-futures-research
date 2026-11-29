"""Local test of the 15-minute module on synthetic minute data (engine correctness only; never an experiment)."""
import sys, time
import numpy as np
sys.path.insert(0, "../qc"); sys.path.insert(0, "../tools")
from sw_m15 import minute_to_m15
from sw_run import prep, run_universe, lookahead_suite
from grids import configs
rng = np.random.default_rng(9)

def synth(t, cls, days=900, vol=0.0006):
    d0 = np.datetime64("2012-01-02", "D"); out = []
    for i in range(days * 7 // 5 + 10):
        d = d0 + i
        if np.is_busday(d):
            out += [d.astype("datetime64[m]") + np.timedelta64(m, "m") for m in range(9 * 60 + 30, 16 * 60)]
        if len(out) >= days * 390:
            break
    ts = np.array(out, dtype="datetime64[m]")
    r = rng.standard_t(4, len(ts)) * vol / np.sqrt(2); c = 100 * np.exp(np.cumsum(r))
    o = np.r_[100, c[:-1]]; h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 3, len(ts)))); l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 3, len(ts))))
    v = np.exp(rng.normal(6, 0.5, len(ts)))
    mb = minute_to_m15(ts, o, h, l, c, v)
    day = mb["t"].astype("datetime64[D]"); ud, first = np.unique(day, return_index=True); last = np.r_[first[1:] - 1, len(day) - 1]
    dd = prep({"cls": cls, "t": t, "dates": ud, "o": mb["o"][first], "c": mb["c"][last], "h": np.maximum.reduceat(mb["h"], first),
               "l": np.minimum.reduceat(mb["l"], first), "v": np.add.reduceat(mb["v"], first)})
    dd["mb"] = mb
    return dd

insts = [synth("ES", "FUT"), synth("SPY", "ETF")]
print("15m bars per day", np.median(np.unique(insts[0]["mb"]["t"].astype("datetime64[D]"), return_counts=True)[1]))
cf = [c for c in configs() if c["u"] == "M15"]
t0 = time.time()
la = lookahead_suite(insts, cf)
res, info, _ = run_universe(insts, cf, {"DISC": (np.datetime64("2012-01-01"), np.datetime64("2017-12-31"))})
m = res["DISC"]
print(len(cf), "configs; lookahead", len(la), "violations", {k: v for k, v in la.items() if v}, "sec %.1f" % (time.time() - t0))
for h in ("H073", "H074", "H075"):
    ii = [i for i, c in enumerate(cf) if c["h"] == h]
    print(h, "trades", m["n"][ii].astype(int).tolist(), "gross S mean %.2f" % np.nanmean(m["sg"][ii]))
assert not {k: v for k, v in la.items() if v}
