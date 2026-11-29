# SWING portfolio construction (PP-1): candidate daily net streams across universes, correlation pruning, P1 equal
# risk / P2 shrunk minimum variance weights from DISC only, window statistics, ablation. Aggregates only.
import numpy as np
import pandas as pd
from sw_run import run_universe


def streams(cfgs, data, aux, windows_of):
    """daily net (1x) and cost streams per config, mapped to one union calendar; returns (dates, NET[N,T], COST[N,T])"""
    per = {}
    for u in sorted(set(c["u"] for c in cfgs)):
        ii = [i for i, c in enumerate(cfgs) if c["u"] == u]
        res, info, (PG, PK, alld, ACT) = run_universe(data[u], [cfgs[i] for i in ii], windows_of(u), aux=aux)
        for j, i in enumerate(ii):
            live = ACT[j] > 0
            per[i] = (alld, PG[j] - PK[j], PK[j], live)
    alld = np.unique(np.concatenate([v[0] for v in per.values()]))
    N, T = len(cfgs), len(alld)
    NET = np.zeros((N, T)); COST = np.zeros((N, T)); LIVE = np.zeros((N, T), dtype=bool)
    for i, (d, net, cost, live) in per.items():
        ix = np.searchsorted(alld, d)
        NET[i, ix] = net; COST[i, ix] = cost; LIVE[i, ix] = live
    return alld, NET, COST, LIVE


def prune(order, NET, LIVE, mask, thr=0.6, cap=12):
    kept = []
    for i in order:
        ok = True
        for j in kept:
            m = mask & LIVE[i] & LIVE[j]
            if m.sum() < 60:
                continue
            c = np.corrcoef(NET[i, m], NET[j, m])[0, 1]
            if np.isfinite(c) and c > thr:
                ok = False; break
        if ok:
            kept.append(i)
        if len(kept) >= cap:
            break
    return kept


def weights(NET, LIVE, mdisc):
    N = NET.shape[0]
    sd = np.array([NET[i, mdisc & LIVE[i]].std() if (mdisc & LIVE[i]).sum() > 60 else np.nan for i in range(N)])
    med = np.nanmedian(sd) if np.isfinite(sd).any() else 1.0
    sd = np.where(np.isfinite(sd) & (sd > 0), sd, med)
    w1 = (1 / sd) / (1 / sd).sum()
    X = NET[:, mdisc] / sd[:, None]                      # standardised streams (flat days = 0)
    cov = np.cov(X) if N > 1 else np.array([[X.var()]])
    S = 0.5 * cov + 0.5 * np.diag(np.diag(cov))
    try:
        raw = np.linalg.solve(S, np.ones(N))
    except np.linalg.LinAlgError:
        raw = np.ones(N)
    raw = np.maximum(raw, 0)
    raw = raw / raw.sum() if raw.sum() > 0 else np.ones(N) / N
    w2 = (raw / sd) / (raw / sd).sum()
    return w1, w2, sd


def wstats(r, ann):
    if len(r) < 20 or r.std() == 0:
        return {"s": np.nan, "cagr": np.nan, "vol": np.nan, "dd": np.nan}
    cum = np.cumsum(r)
    return {"s": r.mean() / r.std() * np.sqrt(ann), "cagr": r.mean() * ann, "vol": r.std() * np.sqrt(ann),
            "dd": float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum))}


def portfolio_report(alld, NET, COST, LIVE, wins):
    """wins: dict name -> bool mask over alld. Weights from DISC. Returns dict of summary strings."""
    mD = wins["DISC"]
    w1, w2, sd = weights(NET, LIVE, mD)
    yrs = pd.DatetimeIndex(alld).year.values
    out = {"w1": w1, "w2": w2}
    for name, m in wins.items():
        if m.sum() < 60:
            continue
        ann = m.sum() / max((alld[m][-1] - alld[m][0]).astype(int) / 365.25, 1e-9)
        res = {}
        for tag, w in (("P1", w1), ("P2", w2)):
            for mult in (1.0, 2.0):
                r = (w[:, None] * (NET - (mult - 1.0) * COST)).sum(axis=0)[m]
                st = wstats(r, ann)
                res[f"{tag}x{int(mult)}"] = st
            r1 = (w[:, None] * NET).sum(axis=0)[m]
            mo = pd.Series(r1, index=pd.DatetimeIndex(alld[m])).resample("ME").sum()
            res[f"{tag}_worstm"] = float(mo.min()) if len(mo) else np.nan
            base = res[f"{tag}x1"]["s"]
            abl = []
            for i in range(NET.shape[0]):
                wi = w.copy(); wi[i] = 0
                if wi.sum() == 0:
                    abl.append(np.nan); continue
                wi = wi / wi.sum()
                abl.append(base - wstats((wi[:, None] * NET).sum(axis=0)[m], ann)["s"])
            res[f"{tag}_abl"] = abl
        # diversification diagnostics on standardised streams
        X = NET[:, m]
        C = np.corrcoef(X) if X.shape[0] > 1 else np.ones((1, 1))
        iu = np.triu_indices(X.shape[0], 1)
        res["corr_avg"] = float(np.nanmean(C[iu])) if len(iu[0]) else np.nan
        res["corr_max"] = float(np.nanmax(C[iu])) if len(iu[0]) else np.nan
        cum = np.cumsum(X / sd[:, None] * 0.01, axis=1)
        ddm = (np.maximum.accumulate(np.maximum(cum, 0), axis=1) - cum) > 0.05
        res["dd_overlap"] = float(np.mean(ddm.sum(axis=0) >= 2))
        vs = np.array([X[i].std() for i in range(X.shape[0])])
        pv = (w1[:, None] * X).sum(axis=0).std()
        res["div_ratio"] = float((w1 * vs).sum() / pv) if pv > 0 else np.nan
        res["each"] = [wstats(NET[i, m & LIVE[i]], ann)["s"] if (m & LIVE[i]).sum() > 60 else np.nan for i in range(NET.shape[0])]
        res["each2"] = [wstats((NET[i] - COST[i])[m & LIVE[i]], ann)["s"] if (m & LIVE[i]).sum() > 60 else np.nan for i in range(NET.shape[0])]
        out[name] = res
    return out
