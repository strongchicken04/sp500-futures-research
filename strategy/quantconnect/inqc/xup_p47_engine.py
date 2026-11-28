# Portfolio allocation experiment (P47) - pure numpy engine (no QC dependency).
# Used inside QC by xup_p47_modes.py and unit-tested locally by
# research/extreme_upside/portfolio_allocation/validation.py. Protocol: research/extreme_upside/portfolio_allocation/protocol.md
import numpy as np

SCHEMES = ["EW", "LIN", "R2", "R3", "T215", "T315", "T210", "ILLUS", "PCT", "DEC", "RAW", "IVOL"]
NS = [3, 5, 8, 12, 16]


# ---------------- schedule and position paths ----------------
def formation_indices(m0, m_last_exit, H):
    """market-session indices of formation dates m0 + kH whose exit session m + H <= m_last_exit (non-overlapping)"""
    out = []
    m = m0
    while m + H <= m_last_exit:
        out.append(m)
        m += H
    return out


def position_path(i, m, H, D, GS, AO, AC, AL, mdates):
    """position opened at the open of session m+1 for signal row i (close of session m), held through the close of m+H.
    Returns dict(filled, r, pc, po, pl, stale, delist) with H-length ratio paths vs the entry open; rows after i only."""
    n = len(D)
    res = dict(filled=False, r=np.nan, pc=None, po=None, pl=None, stale=0, delist=False)
    if m + H >= len(mdates):
        return res
    j = i + 1
    if j >= n or GS[j] != GS[i] or D[j] != mdates[m + 1] or not (np.isfinite(AO[j]) and AO[j] > 0):
        return res                                    # not tradable at the entry open -> slot stays cash
    e = AO[j]
    pc, po, pl = np.empty(H), np.empty(H), np.empty(H)
    last = j
    k = j
    for d in range(H):
        day = mdates[m + 1 + d]
        if k < n and GS[k] == GS[i] and D[k] == day and np.isfinite(AC[k]):
            pc[d], po[d], pl[d] = AC[k] / e, (AO[k] / e if np.isfinite(AO[k]) else AC[k] / e), (AL[k] / e if np.isfinite(AL[k]) else AC[k] / e)
            last = k
            k += 1
        else:
            # no row that day: stale last close (delisting / no trade); a later row of the same segment may still exist
            while k < n and GS[k] == GS[i] and D[k] < day:
                k += 1
            pc[d] = po[d] = pl[d] = AC[last] / e
            res["stale"] += 1
    po[0] = 1.0
    res["delist"] = not (last + 1 < n and GS[last + 1] == GS[i]) and D[last] < mdates[m + H]
    res.update(filled=True, r=pc[-1] - 1, pc=pc, po=po, pl=pl)
    return res


# ---------------- weights ----------------
def slot_weights(scheme, N, n, score=None, pct=None, dec=None, atr=None):
    """weights for the first n (<= N) ranked candidates; rank templates use N slots (missing slots = cash);
    score-based schemes give the n positions a total weight n/N"""
    n = min(n, N)
    if n <= 0:
        return np.zeros(0)
    r = np.arange(1, N + 1)
    if scheme in ("EW", "LIN", "R2", "R3", "T215", "T315", "T210"):
        tpl = {"EW": np.ones(N), "LIN": 1.0 / r, "R2": np.where(r <= 3, 2.0, 1.0), "R3": np.where(r <= 3, 3.0, 1.0),
               "T215": np.where(r <= 3, 2.0, np.where(r <= 8, 1.0, 0.5)), "T315": np.where(r <= 3, 3.0, np.where(r <= 8, 1.0, 0.5)),
               "T210": np.where(r <= 3, 2.0, np.where(r <= 8, 1.0, 0.0))}[scheme]
        return (tpl / tpl.sum())[:n]
    if scheme == "ILLUS":
        tpl = np.where(r <= 3, 0.125, (1 - 0.125 * min(3, N)) / max(N - 3, 1)) if N > 3 else np.full(N, 0.125)
        return tpl[:n]
    if scheme in ("PCT", "DEC", "RAW"):
        x = {"PCT": pct, "DEC": dec, "RAW": score}[scheme][:n].astype(float)
        x = np.where(np.isfinite(x) & (x > 0), x, 0.0)
        if x.sum() <= 0:
            x = np.ones(n)
        return x / x.sum() * n / N
    if scheme == "IVOL":
        a = atr[:n].astype(float)
        a = np.where(np.isfinite(a) & (a > 0), a, np.nanmedian(a[np.isfinite(a) & (a > 0)]) if np.any(np.isfinite(a) & (a > 0)) else 1.0)
        raw = 1 / a
        w = raw / raw.sum() * n / N
        lo, hi = 0.5 / N, 2.0 / N
        for _ in range(100):
            w = np.clip(w, lo, hi)
            gap = n / N - w.sum()
            if abs(gap) < 1e-12:
                break
            adj = (w < hi - 1e-15) if gap > 0 else (w > lo + 1e-15)
            if not adj.any():
                break
            w[adj] += gap * raw[adj] / raw[adj].sum()
        return w
    raise ValueError(scheme)


# ---------------- accounting ----------------
def net_ret(r, c):
    """net position return with half the round-trip cost on the entry notional and half on the exit notional"""
    return (1 + r) * (1 - c / 2) - 1 - c / 2


def run_portfolio(cohorts, scheme, N, u=1.0, c=0.02396, L=1, fin=0.0, maint=0.5, stress=False, exclude=None, E0=8000.0):
    """cohorts: list of dicts (rank-ordered top candidates): filled (n,), pc/po/pl (n,H), sec (n,), score/pct/dec/atr (n,),
    cal (H,) calendar days from the entry date to each session. Returns per-cohort and daily results."""
    E = E0
    ce, cr, daily, npos, expo, closeouts, gaps, pos = [E0], [], [], [], [], 0, [], []
    ruined = False
    for k, ch in enumerate(cohorts):
        n = min(N, len(ch["filled"]))
        H = ch["pc"].shape[1]
        if ruined or n == 0 or E <= 0:
            cr.append(0.0); ce.append(E); daily.extend([E] * H); npos.append(0); expo.append(0.0)
            continue
        w = slot_weights(scheme, N, n, ch["score"], ch["pct"], ch["dec"], ch["atr"])
        w = np.where(ch["filled"][:n], w, 0.0)
        if exclude is not None:
            w = np.array([0.0 if (k, int(ch["sec"][j])) in exclude else w[j] for j in range(n)])
        assert w.sum() <= 1 + 1e-9 and np.all(w >= 0), "weights exceed the budget"
        X = L * u * E * w
        assert X.sum() / L <= u * E * (1 + 1e-9) + 1e-6, "hidden leverage"
        held = w > 0
        Pc, Po, Pl = ch["pc"][:n][held], ch["po"][:n][held], ch["pl"][:n][held]
        Xh = X[held]
        npos.append(int(held.sum())); expo.append(float(Xh.sum() / max(L * E, 1e-12)))
        if not held.any():
            cr.append(0.0); ce.append(E); daily.extend([E] * H)
            continue
        borrowed = Xh.sum() * (1 - 1.0 / L)
        E_start = E
        base = E - (Xh * c / 2).sum()
        exitP = Pc[:, -1].copy()
        done = False
        prev_close = E_start
        for d in range(H):
            f = fin / 360.0 * borrowed * ch["cal"][d]
            if d > 0:
                Eo = base + (Xh * (Po[:, d] - 1)).sum() - f
                gaps.append((Eo - prev_close) / max(prev_close, 1e-12))
            if stress and L > 1:
                El = base + (Xh * (Pl[:, d] - 1)).sum() - f
                if El < maint * (Xh * Pl[:, d]).sum() / L:
                    exitP = Pl[:, d]
                    Ed = El - (Xh * Pl[:, d] * c / 2).sum()
                    closeouts += 1
                    daily.extend([max(Ed, 0.0)] * (H - d)); done = True
                    break
            Ed = base + (Xh * (Pc[:, d] - 1)).sum() - f
            if L > 1 and d < H - 1 and Ed < maint * (Xh * Pc[:, d]).sum() / L:
                exitP = Po[:, d + 1]                    # liquidation at the next session open (gap risk)
                Ed = base + (Xh * (Po[:, d + 1] - 1)).sum() - fin / 360.0 * borrowed * ch["cal"][d + 1] - (Xh * Po[:, d + 1] * c / 2).sum()
                closeouts += 1
                daily.append(Ed)
                daily.extend([max(Ed, 0.0)] * (H - d - 1)); done = True
                break
            if d == H - 1:
                Ed -= (Xh * Pc[:, d] * c / 2).sum()
            daily.append(Ed)
            prev_close = Ed
        Eend = daily[-1]
        pnl = Xh * (exitP - 1) - Xh * c / 2 - Xh * exitP * c / 2
        secs = ch["sec"][:n][held]
        for j in range(len(Xh)):
            pos.append((k, int(secs[j]), float(pnl[j]), float(Xh[j]), float(exitP[j] - 1)))
        if Eend <= 0:
            Eend = 0.0; ruined = True
        cr.append(Eend / E_start - 1); E = Eend; ce.append(E)
    P = np.array(pos, dtype=float).reshape(-1, 5)
    return dict(E=np.array(ce), cr=np.array(cr), daily=np.array(daily), npos=np.array(npos), expo=np.array(expo),
                closeouts=closeouts, gaps=np.array(gaps), pos=P, ruined=ruined)


def random_portfolios(cohorts_all, N, scheme, seeds, u=1.0, c=0.02396, E0=8000.0):
    """matched random benchmark: per cohort N random rows of the full eligible set (filled flag, gross r), same slot template
    in random order. Returns (total returns (S,), mean cohort returns (S,))."""
    tot, mc = [], []
    for s in seeds:
        rng = np.random.RandomState(4700000 + int(s))
        E, rets = E0, []
        for ch in cohorts_all:
            m = len(ch["r"])
            if m == 0:
                rets.append(0.0); continue
            n = min(N, m)
            pick = rng.choice(m, n, replace=False)
            w = slot_weights("EW" if scheme not in ("EW", "LIN", "R2", "R3", "T215", "T315", "T210", "ILLUS") else scheme, N, n)
            f = ch["filled"][pick]
            rr = np.where(f, net_ret(np.nan_to_num(ch["r"][pick]), c), 0.0)
            g = u * (w * rr).sum()
            rets.append(g); E *= 1 + g
        tot.append(E / E0 - 1); mc.append(float(np.mean(rets)))
    return np.array(tot), np.array(mc)


# ---------------- metrics and statistics ----------------
def metrics(res, sessions_per_cohort, E0=8000.0):
    cr, P, d = res["cr"], res["pos"], res["daily"]
    eq = np.concatenate([[E0], d]) if len(d) else np.array([E0])
    peak = np.maximum.accumulate(eq)
    mdd = float(np.min(eq / np.where(peak > 0, peak, 1) - 1))
    nsess = len(cr) * sessions_per_cohort
    tot = res["E"][-1] / E0 - 1
    ann = (1 + tot) ** (252.0 / max(nsess, 1)) - 1 if tot > -1 else -1.0
    pn = P[:, 2] if len(P) else np.zeros(0)
    rn = P[:, 4] if len(P) else np.zeros(0)
    q10 = np.sort(cr)[:max(1, int(np.ceil(0.10 * len(cr))))] if len(cr) else np.zeros(1)
    pos_sum = pn[pn > 0].sum()
    neg_sum = -pn[pn < 0].sum()
    dd = np.diff(eq) / np.where(eq[:-1] > 0, eq[:-1], 1)
    return dict(total=tot, ann=ann, mean=float(np.mean(cr)) if len(cr) else np.nan, median=float(np.median(cr)) if len(cr) else np.nan,
                pos_med=float(np.median(rn)) if len(rn) else np.nan, win=float(np.mean(pn > 0)) if len(pn) else np.nan,
                avg_win=float(pn[pn > 0].mean()) if (pn > 0).any() else 0.0, avg_loss=float(pn[pn < 0].mean()) if (pn < 0).any() else 0.0,
                pf=float(pos_sum / neg_sum) if neg_sum > 0 else np.inf, mdd=mdd, worst=float(np.min(cr)) if len(cr) else np.nan,
                cvar10=float(np.mean(q10)), vol=float(np.std(cr, ddof=1)) if len(cr) > 1 else np.nan,
                expo=float(np.mean(res["expo"])), npos=float(np.mean(res["npos"])), worst_day=float(dd.min()) if len(dd) else np.nan,
                worst_gap=float(res["gaps"].min()) if len(res["gaps"]) else np.nan)


def decomposition(res):
    """best 1/2/3/5 positions' P&L and their share of total positive P&L; returns dict and the position keys ranked"""
    P = res["pos"]
    if len(P) == 0:
        return dict(), []
    o = np.argsort(-P[:, 2])
    pn = P[o, 2]
    pos_total = pn[pn > 0].sum()
    out = {"total_pnl": float(pn.sum()), "pos_pnl": float(pos_total)}
    for k in (1, 2, 3, 5):
        out[f"best{k}"] = float(pn[:k].sum())
        out[f"share{k}"] = float(pn[:k].clip(min=0).sum() / pos_total) if pos_total > 0 else np.nan
    out["rest"] = float(pn[5:].sum())
    keys = [(int(P[j, 0]), int(P[j, 1])) for j in o]
    by_sec = {}
    for j in range(len(P)):
        by_sec[int(P[j, 1])] = by_sec.get(int(P[j, 1]), 0.0) + P[j, 2]
    vals = np.array(sorted(by_sec.values(), reverse=True))
    out["top_sec_share"] = float(vals[0] / vals[vals > 0].sum()) if (vals > 0).any() else np.nan
    return out, keys


def block_boot(x, B=2000, block=3, seed=4701):
    """circular block bootstrap of the mean of a cohort-level series"""
    x = np.asarray(x, float)
    K = len(x)
    if K == 0:
        return np.full(B, np.nan)
    rng = np.random.RandomState(seed)
    nb = int(np.ceil(K / block))
    out = np.empty(B)
    for b in range(B):
        st = rng.randint(0, K, nb)
        idx = (st[:, None] + np.arange(block)[None, :]).ravel()[:K] % K
        out[b] = x[idx].mean()
    return out


def holm(ps):
    ps = np.asarray(ps, float)
    o = np.argsort(ps)
    m = len(ps)
    adj = np.empty(m)
    run = 0.0
    for r, j in enumerate(o):
        run = max(run, min(1.0, (m - r) * ps[j]))
        adj[j] = run
    return adj


def pval_two(bs):
    bs = bs[np.isfinite(bs)]
    if len(bs) == 0:
        return np.nan
    return float(min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
