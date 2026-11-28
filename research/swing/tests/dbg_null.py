import sys; import numpy as np
sys.path.insert(0, "../qc"); sys.path.insert(0, "../tools")
import test_xs as T
from sw_run import run_universe
from grids import configs
for seed_shift in (0,):
    for u in ("ETF", "FUT"):
        cf = [c for c in configs() if c["u"] == u and c["h"] in ("H023", "H027", "H048", "H001")]
        res, info, _ = run_universe(T.U[u], cf, T.win, aux=T.aux)
        m = res["DISC"]
        for h in ("H001", "H023", "H027", "H048"):
            for dr in (1, -1):
                ii = [i for i, c in enumerate(cf) if c["h"] == h and c["dir"] == dr]
                if ii:
                    print(u, h, dr, "gross S mean %+.3f" % np.nanmean(m["sg"][ii]), "ar %+.4f" % np.nanmean(m["ar"][ii]))
# market drift of synthetic instruments: mean arithmetic daily return
for u in ("ETF","FUT"):
    r = np.concatenate([x["c"][1:]/x["c"][:-1]-1 for x in T.U[u]])
    print(u, "mean daily ret %.5f sd %.5f ann Sharpe %.3f" % (r.mean(), r.std(), r.mean()/r.std()*np.sqrt(252)))
