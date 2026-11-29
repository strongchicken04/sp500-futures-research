# SWING validation statistics (pure numpy): CSCV probability of backtest overfitting, stationary block bootstrap
# p-values, effective number of trials by correlation clustering, deflated Sharpe ratio inputs.
import itertools
import numpy as np


def sharpe_rows(R, ann):
    mu = R.mean(axis=1); sd = R.std(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, mu / sd * np.sqrt(ann), np.nan)


def cscv_pbo(R, S=16, max_combos=3000, seed=3):
    """Bailey et al. (2017) CSCV. R: [K configs, T days]. Splits T into S blocks; for each half/half combination the
    config with the best in-sample Sharpe is located in the out-of-sample ranking; PBO = share of combinations where
    its OOS rank is below the median (logit <= 0). Returns (pbo, n_combos, median OOS percentile of the IS winner)."""
    K, T = R.shape
    if K < 2 or T < S * 20:
        return np.nan, 0, np.nan
    edges = np.linspace(0, T, S + 1).astype(int)
    s1 = np.stack([R[:, a:b].sum(axis=1) for a, b in zip(edges[:-1], edges[1:])], axis=1)          # [K,S]
    s2 = np.stack([(R[:, a:b] ** 2).sum(axis=1) for a, b in zip(edges[:-1], edges[1:])], axis=1)
    nb = np.diff(edges)
    combos = list(itertools.combinations(range(S), S // 2))
    rng = np.random.default_rng(seed)
    if len(combos) > max_combos:
        combos = [combos[i] for i in rng.choice(len(combos), max_combos, replace=False)]
    below, pct = 0, []
    allb = np.arange(S)
    for cb in combos:
        is_ = np.array(cb); oos = np.setdiff1d(allb, is_)
        def sh(ix):
            n = nb[ix].sum(); m = s1[:, ix].sum(axis=1) / n
            v = s2[:, ix].sum(axis=1) / n - m ** 2
            with np.errstate(divide="ignore", invalid="ignore"):
                return np.where(v > 0, m / np.sqrt(v), -np.inf)
        si, so = sh(is_), sh(oos)
        best = int(np.nanargmax(si))
        rank = (so < so[best]).sum() + 0.5 * ((so == so[best]).sum() - 1)
        w = (rank + 1) / (K + 1)                 # relative OOS rank in (0,1)
        pct.append(w)
        below += w <= 0.5
    return below / len(combos), len(combos), float(np.median(pct))


def block_bootstrap_p(r, block=20, n=2000, seed=5):
    """one-sided p-value for mean(r) > 0: stationary bootstrap of the demeaned series (Politis-Romano)"""
    r = np.asarray(r, dtype=float)
    T = len(r)
    if T < 3 * block or r.std() == 0:
        return np.nan
    rng = np.random.default_rng(seed)
    x = r - r.mean()
    obs = r.mean()
    cnt = 0
    p = 1.0 / block
    for _ in range(n):
        idx = np.empty(T, dtype=int)
        i = rng.integers(T)
        for t in range(T):
            if t == 0 or rng.random() < p:
                i = rng.integers(T)
            else:
                i = (i + 1) % T
            idx[t] = i
        cnt += x[idx].mean() >= obs
    return (cnt + 1) / (n + 1)


def block_bootstrap_p_fast(r, block=20, n=2000, seed=5):
    """moving-block bootstrap (fixed blocks), vectorised; one-sided p for mean > 0"""
    r = np.asarray(r, dtype=float)
    T = len(r)
    if T < 3 * block or r.std() == 0:
        return np.nan
    rng = np.random.default_rng(seed)
    x = r - r.mean()
    nbk = int(np.ceil(T / block))
    starts = rng.integers(0, T - block + 1, size=(n, nbk))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :T]
    means = x[idx].mean(axis=1)
    return (np.sum(means >= r.mean()) + 1) / (n + 1)


def eff_trials(R, thr=0.7):
    """greedy correlation clustering of config streams: a config joins the first cluster whose representative it
    correlates with above thr; returns the number of clusters"""
    K = R.shape[0]
    if K == 0:
        return 0
    sd = R.std(axis=1)
    Z = (R - R.mean(axis=1, keepdims=True)) / np.where(sd > 0, sd, 1)[:, None]
    reps = []
    for k in range(K):
        if sd[k] == 0:
            continue
        if not reps or np.max(Z[reps] @ Z[k] / R.shape[1]) <= thr:
            reps.append(k)
    return max(len(reps), 1)


def moments(r):
    r = np.asarray(r, dtype=float)
    m, s = r.mean(), r.std()
    if s == 0:
        return np.nan, np.nan
    z = (r - m) / s
    return float((z ** 3).mean()), float((z ** 4).mean())
