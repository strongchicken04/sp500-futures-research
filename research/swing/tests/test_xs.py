"""Local tests of the cross-sectional / cross-asset module on synthetic panels: look-ahead perturbation per
(hypothesis, direction), null Sharpe distribution, timing."""
import sys, time
import numpy as np
sys.path.insert(0, "../qc"); sys.path.insert(0, "../tools")
from test_engine import synth
from sw_run import run_universe, lookahead_suite
from grids import configs
from sw_xs import XS

ETF = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "GLD", "SLV", "USO", "UNG",
       "TLT", "IEF", "SHY", "HYG", "LQD", "EEM", "EFA", "FXI"]
FUT = ["ES", "NQ", "YM", "RTY", "GC", "SI", "HG", "CL", "NG", "ZN", "ZB", "6E", "6J", "ZC", "ZS", "ZW"]
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "EURJPY", "EURGBP"]
def uni(names, cls, n=3000):
    out = []
    for i, t in enumerate(names):
        x = synth(t, n - (i % 4) * 150, start="2004-01-02")
        x["cls"] = cls
        out.append(x)
    return out
U = {"ETF": uni(ETF, "ETF"), "FUT": uni(FUT, "FUT"), "FX": uni(FX, "FX")}
vix = synth("VIX", 3000, start="2004-01-02")
aux = {"VIX": (vix["dates"], vix["c"]), "CL": (U["FUT"][7]["dates"], U["FUT"][7]["c"]), "GC": (U["FUT"][4]["dates"], U["FUT"][4]["c"])}
_rng = np.random.default_rng(7)
for x in U["FUT"]:                       # synthetic carry series for H082 (aux "CARRY:<t>")
    aux["CARRY:" + x["t"]] = (x["dates"], np.cumsum(_rng.normal(0, 0.01, len(x["dates"]))) * 0.1)
win = {"DISC": (np.datetime64("1998-01-01"), np.datetime64("2017-12-31"))}
allbad = {}
for u in ("ETF", "FUT", "FX"):
    cf = [c for c in configs() if c["u"] == u and c["h"] in XS]
    t0 = time.time()
    res, info, _ = run_universe(U[u], cf, win, aux=aux)
    m = res["DISC"]
    la = lookahead_suite(U[u], cf, aux)
    bad = {k: v for k, v in la.items() if v}
    allbad.update(bad)
    sg = m["sg"]
    print(f"{u}: configs {len(cf)} sec {time.time() - t0:.1f}  look-ahead tests {len(la)} violations {bad}")
    print(f"   null gross Sharpe mean {np.nanmean(sg):.3f} sd {np.nanstd(sg):.3f}; NaN {np.isnan(sg).sum()}; trades median {np.nanmedian(m['n']):.0f} min {np.nanmin(m['n']):.0f}")
    for h in sorted(set(c["h"] for c in cf)):
        ii = [i for i, c in enumerate(cf) if c["h"] == h]
        print(f"   {h}: n {len(ii)} gross S mean {np.nanmean(sg[ii]):+.2f} trades med {np.nanmedian(m['n'][ii]):.0f} exposure {np.nanmean(m.get('ex', np.zeros(len(cf)))[ii]) if 'ex' in m else 0:.2f}")
assert not allbad
