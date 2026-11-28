# region imports
from AlgorithmImports import *
import hashlib, time as _time
from datetime import datetime as _dt, timedelta as _td, date as _date
import numpy as np
import pandas as pd
from xup_s3_const import *
from xup_s4_core import *
from xup_s4_core import _o
from xup_s45_core import *
from xup_s46_core import *
from xup_p47_engine import *
import xup_s4_core as _s4c
# endregion
#
# Portfolio allocation experiment P47 (research/extreme_upside/portfolio_allocation/protocol.md). Cohorts are built inside
# QC from the frozen RF / L2 scores and the canonical Stage 4.6 panel; the pure engine (xup_p47_engine.py) does the
# accounting. Only aggregate portfolio statistics leave QC.

NEUT = COST46["neutral"]
# P47 Amendment 1: fourth QC data revision (P47AUDIT v1) -> canonical P47 panel
_s4c.EXP_ROWS, _s4c.EXP_POS = 6030716, 24433
P21 = (T0, _o(2022, 12, 31)); P23 = (_o(2023, 1, 1), T1)
KEY = [("EW", 3), ("EW", 8), ("EW", 16), ("LIN", 16), ("R2", 16), ("T215", 16), ("ILLUS", 16), ("IVOL", 16), ("RAW", 16)]


class P47Modes:

    # ---------------- cohorts ----------------
    def _p47_md(self):
        if not hasattr(self, "md47"):
            self.md47 = np.array(sorted(self.mdi.keys()), dtype=np.int64)
            AF = self.AF.astype(np.float64)
            self.AO47, self.AC47, self.AL47 = self.RO * AF, self.RCL * AF, self.RL * AF
            self.ATR47 = self.F[:, self.FC45["atr_p"]].astype(np.float64)
        return self.md47

    def _p47_elig(self, sc, uname, window):
        """eligibility mask and score array for one scoring system; window 'main' (2021-25) or 'y26'"""
        key = (sc, uname, window)
        if not hasattr(self, "el47"):
            self.el47 = {}
        if key in self.el47:
            return self.el47[key]
        lo, hi, folds = (T0, T1, ("a", "b")) if window == "main" else (Y0, Y1, ("c",))
        per = (self.D >= lo) & (self.D <= hi)
        if sc == "RF":
            s = self._s45_scores()[1].astype(np.float64)
            el = self._s45_umask(uname) & np.isfinite(s) & per
        else:
            g = self._s46_groups(uname, folds, lo, hi, volu=False)
            s = g["sc"]["L2_FULL"].astype(np.float64)
            el = g["pop"] & np.isfinite(s)
        self.el47[key] = (el, s, lo, hi)
        return self.el47[key]

    def _p47_cohorts(self, sc, uname="S1", window="main", H=20):
        key = (sc, uname, window, H)
        if not hasattr(self, "co47"):
            self.co47 = {}
        if key in self.co47:
            return self.co47[key]
        md = self._p47_md()
        el, s, lo, hi = self._p47_elig(sc, uname, window)
        m0 = int(np.searchsorted(md, lo)); mlast = int(np.searchsorted(md, min(hi, DATA_END.toordinal()), side="right")) - 1
        fidx = formation_indices(m0, mlast, H)
        rows_el = np.nonzero(el)[0]
        bydate = {d: v.values for d, v in pd.Series(rows_el).groupby(self.D[rows_el])}
        top, allc, info = [], [], dict(n_elig=[], filled_top=0, top=0, delist=0, stale=0, dates=[])
        for f in fidx:
            rows = bydate.get(int(md[f]), np.array([], dtype=np.int64))
            info["n_elig"].append(len(rows)); info["dates"].append(int(md[f]))
            if len(rows):
                h = np.array([int(hashlib.md5(f"{self.sid_list[self.SID[i]]}|{md[f]}".encode()).hexdigest()[:12], 16) for i in rows])
                o = np.lexsort((h, -s[rows]))
                rows = rows[o]
            n = len(rows)
            pct = 1 - np.arange(n) / max(n, 1)
            dec = np.ceil(pct * 10)
            paths = [position_path(i, f, H, self.D, self.GS, self.AO47, self.AC47, self.AL47, md) for i in rows]
            filled = np.array([p["filled"] for p in paths], dtype=bool)
            r = np.array([p["r"] for p in paths], dtype=float)
            allc.append(dict(r=r, filled=filled))
            k = min(16, n)
            empty = np.ones(H)
            cal = (md[f + 1:f + 1 + H] - md[f + 1] + 1).astype(float) if f + H < len(md) else np.arange(1, H + 1, dtype=float)
            top.append(dict(filled=filled[:k], pc=np.array([p["pc"] if p["filled"] else empty for p in paths[:k]]).reshape(k, H),
                            po=np.array([p["po"] if p["filled"] else empty for p in paths[:k]]).reshape(k, H),
                            pl=np.array([p["pl"] if p["filled"] else empty for p in paths[:k]]).reshape(k, H),
                            sec=self.SID[rows[:k]].astype(np.int64), score=s[rows[:k]], pct=pct[:k], dec=dec[:k], atr=self.ATR47[rows[:k]],
                            cal=cal, date=int(md[f])))
            info["top"] += k; info["filled_top"] += int(filled[:k].sum())
            info["delist"] += sum(1 for p in paths[:k] if p["filled"] and p["delist"]); info["stale"] += sum(p["stale"] for p in paths[:k] if p["filled"])
        self.co47[key] = (top, allc, info)
        return self.co47[key]

    def _p47_turn(self, res):
        P = res["pos"]
        if len(P) == 0:
            return np.nan
        ks = sorted(set(P[:, 0].astype(int)))
        prev, tv = set(), []
        for k in ks:
            cur = set(P[P[:, 0] == k, 1].astype(int))
            if prev:
                tv.append(len(cur - prev) / max(len(cur), 1))
            prev = cur
        return float(np.mean(tv)) if tv else np.nan

    def _p47_secboot(self, ra, rb, B=2000, seed=4702):
        """security-cluster bootstrap of the mean cohort return difference a - b (positions reweighted within cohorts)"""
        nsec = int(self.SID.max()) + 1
        W = np.random.RandomState(seed).poisson(1.0, size=(B, nsec)).astype(np.float32)
        def rep(res):
            P, Ek = res["pos"], res["E"][:-1]
            K = len(res["cr"])
            out = np.zeros((B, K))
            for k in range(K):
                m = P[:, 0] == k
                if not m.any():
                    continue
                sec, pnl, X = P[m, 1].astype(int), P[m, 2], P[m, 3]
                Wk = W[:, sec]
                num = Wk @ pnl; den = (Wk @ X) / max(X.sum(), 1e-12)
                out[:, k] = np.where(den > 0, num / np.maximum(den, 1e-12) / max(Ek[k], 1e-12), 0.0)
            return out.mean(axis=1)
        return rep(ra) - rep(rb)

    def _p47_spy(self, top, H):
        try:
            spy = Symbol.create("SPY", SecurityType.EQUITY, Market.USA)
            h = self.history(spy, datetime(2020, 12, 1), datetime(2026, 8, 28), Resolution.DAILY, fill_forward=False, data_normalization_mode=DataNormalizationMode.ADJUSTED)
            df = h.reset_index()
            ds = np.array([(t.date() if t.hour >= 9 else (t - _td(days=1)).date()).toordinal() for t in pd.to_datetime(df["time"])])
            o, c = df["open"].values, df["close"].values
            md = self._p47_md()
            E, rs = 1.0, []
            for ch in top:
                f = int(np.searchsorted(md, ch["date"]))
                a, b = np.searchsorted(ds, md[f + 1]), np.searchsorted(ds, md[f + H])
                r = c[b] / o[a] - 1 if a < len(ds) and b < len(ds) and ds[a] == md[f + 1] and ds[b] == md[f + H] else 0.0
                rs.append(r); E *= 1 + r
            return E - 1, float(np.mean(rs))
        except Exception as e:
            return np.nan, np.nan

    def _p47_fx(self):
        try:
            sym = Symbol.create("USDCZK", SecurityType.FOREX, Market.OANDA)
            h = self.history(sym, datetime(2020, 12, 1), datetime(2026, 8, 28), Resolution.DAILY)
            if h is None or len(h) == 0:
                return "USDCZK: no data in QC"
            c = h["close"].values
            return f"USDCZK first {c[0]:.3f} last {c[-1]:.3f} change {100 * (c[-1] / c[0] - 1):+.1f}% (n {len(c)})"
        except Exception as e:
            return f"USDCZK unavailable ({type(e).__name__})"

    # ---------------- AUDIT (no returns printed) ----------------
    def mode_p47audit(self):
        S = self.set_runtime_statistic
        self._s46_finish()
        md = self._p47_md()
        for sc in ("RF", "L2"):
            for un in ("S1", "S2"):
                for H in (20,) if un == "S2" else (10, 20, 40):
                    top, allc, info = self._p47_cohorts(sc, un, "main", H)
                    ne = np.array(info["n_elig"])
                    S(f"A {sc} {un} H{H}", f"cohorts {len(top)} first {_date.fromordinal(info['dates'][0])} last {_date.fromordinal(info['dates'][-1])} | eligible/date min/med/max {ne.min()}/{int(np.median(ne))}/{ne.max()} | top-16 slots {info['top']} filled {info['filled_top']} delisted-in-window {info['delist']} stale days {info['stale']}")
            top, allc, info = self._p47_cohorts(sc, "S1", "y26", 20)
            S(f"A {sc} S1 2026", f"cohorts {len(top)} | eligible/date med {int(np.median(info['n_elig'])) if info['n_elig'] else 0} | top slots {info['top']} filled {info['filled_top']}")
        el, s, _, _ = self._p47_elig("RF", "S1", "main")
        pr = np.nonzero(np.isfinite(s))[0][::997][:200]
        f_rf = hashlib.md5(np.round(s[pr], 8).tobytes()).hexdigest()[:12]
        el2, s2, _, _ = self._p47_elig("L2", "S1", "main")
        p2 = np.nonzero(np.isfinite(s2))[0][::97][:200]
        f_l2 = hashlib.md5(np.round(s2[p2], 8).tobytes()).hexdigest()[:12]
        S("A fingerprints", f"RF TEST-split {f_rf} | L2 folds a+b {f_l2} | L2 C={self.hp45['l2']} | S1 L2 population rows 2021-25 {int(el2.sum())} (S4.6 49802) | market sessions {len(md)} last {_date.fromordinal(int(md[-1]))}")
        # accounting assertions inside QC on the real cohorts (no result printed)
        top, allc, info = self._p47_cohorts("RF", "S1", "main", 20)
        ok = 0
        for scheme in SCHEMES:
            for N in NS:
                run_portfolio(top, scheme, N, u=1.0, c=NEUT)
                ok += 1
        S("A accounting", f"{ok} scheme x N runs passed capital-conservation assertions (sum of capital <= budget each cohort)")
        self._s45_end()

    # ---------------- MAIN ----------------
    def _p47_stats(self, top, allc, sc, H=20, tag="", out=True):
        S = self.set_runtime_statistic
        R = {(s_, N): run_portfolio(top, s_, N, u=1.0, c=NEUT) for s_ in SCHEMES for N in NS}
        M = {k: metrics(v, H) for k, v in R.items()}
        for N in NS:
            self.lg(f"GRID {sc}{tag} N{N} total% [mean cohort%]: " + " ".join(f"{s_} {100 * M[(s_, N)]['total']:+.0f}[{100 * M[(s_, N)]['mean']:+.1f}]" for s_ in SCHEMES))
        if not out:
            return R, M
        S(f"{sc} EW by N", " | ".join(f"N{N} tot {100 * M[('EW', N)]['total']:+.1f}% mean {100 * M[('EW', N)]['mean']:+.2f}% mdd {100 * M[('EW', N)]['mdd']:.0f}%" for N in NS)[:198])
        S(f"{sc} N16 schemes total%", " ".join(f"{s_} {100 * M[(s_, 16)]['total']:+.1f}" for s_ in SCHEMES)[:198])
        for nm in ("T215", "EW"):
            m, r = M[(nm, 16)], R[(nm, 16)]
            bb = block_boot(r["cr"])
            S(f"{sc} {nm}16 metrics", (f"tot {100 * m['total']:+.1f}% ann {100 * m['ann']:+.1f}% mean {100 * m['mean']:+.2f}% {self._ci(100 * bb, 2)} med {100 * m['median']:+.2f}% | mdd {100 * m['mdd']:.1f}% worst {100 * m['worst']:.1f}% cvar10 {100 * m['cvar10']:.1f}%"
                                       f" vol {100 * m['vol']:.1f}% | pos med {100 * m['pos_med']:+.1f}% win {100 * m['win']:.0f}% avgW {m['avg_win']:.0f} avgL {m['avg_loss']:.0f} CZK PF {m['pf']:.2f} | expo {100 * m['expo']:.0f}% npos {m['npos']:.1f} turn {100 * self._p47_turn(r):.0f}%")[:198])
        # paired differences vs EW16 (block bootstrap; Holm across schemes)
        base = R[("EW", 16)]["cr"]
        ps, ds, cis = [], [], []
        for s_ in SCHEMES[1:]:
            d = R[(s_, 16)]["cr"] - base
            bb = block_boot(d)
            ps.append(pval_two(bb)); ds.append(d.mean()); cis.append(np.percentile(bb, [2.5, 97.5]))
        ph = holm(ps)
        S(f"{sc} diff vs EW16 (mean cohort pp, Holm p)", " ".join(f"{s_} {100 * d_:+.2f} p{p_:.2f}" for s_, d_, p_ in zip(SCHEMES[1:], ds, ph))[:198])
        it = SCHEMES[1:].index("T215")
        sb = self._p47_secboot(R[("T215", 16)], R[("EW", 16)])
        d3 = R[("EW", 3)]["cr"] - base
        b3 = block_boot(d3)
        S(f"{sc} T215-EW16 / EW3-EW16", f"T215 {100 * ds[it]:+.2f}pp block {self._ci(100 * (block_boot(R[('T215', 16)]['cr'] - base)), 2)} Holm p {ph[it]:.3f} sec-cluster {self._ci(100 * sb, 2)} | EW3-EW16 {100 * d3.mean():+.2f}pp {self._ci(100 * b3, 2)} p {pval_two(b3):.3f}")
        # matched random
        rnd = {}
        for nm, N in (("EW", 16), ("T215", 16), ("EW", 3), ("EW", 8)):
            tot, mc = random_portfolios(allc, N, nm, range(1000), u=1.0, c=NEUT)
            mt = M[(nm, N)]["total"]
            rnd[(nm, N)] = float((tot >= mt).mean())
            self.lg(f"RANDOM {sc}{tag} {nm}{N}: model tot {100 * mt:+.1f}% | random tot p5/25/50/75/95 {q(100 * tot, (5, 25, 50, 75, 95))}% | mean cohort p5/50/95 {q(100 * mc, (5, 50, 95))}% | p(random>=model) {rnd[(nm, N)]:.3f}")
        S(f"{sc} vs matched random (1000 seeds)", " | ".join(f"{k[0]}{k[1]} p {v:.3f}" for k, v in rnd.items()))
        # decomposition and contributor exclusion
        dec = {}
        for nm in ("T215", "EW"):
            dd, keys = decomposition(R[(nm, 16)])
            ex = {k_: metrics(run_portfolio(top, nm, 16, u=1.0, c=NEUT, exclude=set(keys[:k_])), H)["total"] for k_ in (1, 2, 3, 5)}
            dec[nm] = (dd, ex)
            S(f"{sc} {nm}16 contributions", (f"P&L {dd['total_pnl']:+.0f} CZK (positive {dd['pos_pnl']:.0f}) | best1/2/3/5 {dd['best1']:+.0f}/{dd['best2']:+.0f}/{dd['best3']:+.0f}/{dd['best5']:+.0f} rest {dd['rest']:+.0f}"
                                            f" | share of +P&L {100 * dd['share1']:.0f}/{100 * dd['share2']:.0f}/{100 * dd['share3']:.0f}/{100 * dd['share5']:.0f}% | tot excl best1/3/5 {100 * ex[1]:+.1f}/{100 * ex[3]:+.1f}/{100 * ex[5]:+.1f}% | top sec {100 * dd['top_sec_share']:.0f}%")[:198])
        # subperiods
        dts = np.array([ch["date"] for ch in top])
        sub = {}
        for lab, (lo, hi) in (("21-22", P21), ("23-25", P23)):
            m = (dts >= lo) & (dts <= hi)
            sub[lab] = (float(R[("T215", 16)]["cr"][m].mean()), float((R[("T215", 16)]["cr"] - base)[m].mean()), float(base[m].mean()))
        S(f"{sc} subperiods T215 / T215-EW16 / EW16", " | ".join(f"{k} {100 * v[0]:+.2f}% / {100 * v[1]:+.2f}pp / {100 * v[2]:+.2f}%" for k, v in sub.items()))
        # decision (protocol 12)
        mT = M[("T215", 16)]
        bT = block_boot(R[("T215", 16)]["cr"] - base)
        a1 = mT["mean"] > 0 and mT["total"] > 0
        a2 = rnd[("T215", 16)] < 0.025
        a3 = np.percentile(bT, 2.5) > 0 and ph[it] < 0.05 and all(v[1] > 0 for v in sub.values())
        a4 = dec["T215"][1][2] > 0
        a5 = all(v[0] > 0 for v in sub.values())
        Cc = (mT["total"] <= 0) or (rnd[("T215", 16)] >= 0.10) or (mT["total"] > 0 and not a4) or (mT["total"] > 0 and not a5)
        cls = "A" if (a1 and a2 and a3 and a4 and a5) else ("C" if Cc else "B")
        S(f"{sc} DECISION", f"a1 {a1} a2 {a2} a3 {a3} a4 {a4} a5 {a5} | C-condition {Cc} -> {cls}")
        self.lg(f"SERIES {sc}{tag} T215 cohort %: " + " ".join(f"{100 * x:.1f}" for x in R[('T215', 16)]['cr']))
        self.lg(f"SERIES {sc}{tag} EW16 cohort %: " + " ".join(f"{100 * x:.1f}" for x in base))
        return R, M, cls

    def mode_p47main(self):
        S = self.set_runtime_statistic
        self._s46_finish()
        cls = {}
        g = self._s46_groups(volu=False)
        mv = self._s45_mv("E1"); sl = (mv["date"] >= T0) & (mv["date"] <= T1)
        eS = self._s45_evstats(mv, sl, g["STATE"], g["pop"], g["lab"]); eL = self._s45_evstats(mv, sl, g["L2"], g["pop"], g["lab"])
        no = self._s45_payoff(np.nonzero(g["L2"])[0], NEUT)
        S("M0 baseline reproduction", f"S4.5 C2 capture L2 {100 * eL['cap'][eS['elig']].mean():.1f}% vs STATE {100 * eS['cap'][eS['elig']].mean():.1f}% of {int(eS['elig'].sum())} (S4.6 panel 69.9/25.5 of 302) | next-open neutral L2 {100 * np.nanmean(no):+.2f}% (S4.6 -2.91%) | L2 signals {int(g['L2'].sum())} (S4.6 5497)")
        for sc in ("RF", "L2"):
            top, allc, info = self._p47_cohorts(sc, "S1", "main", 20)
            S(f"{sc} cohorts", f"S1 H20 2021-25: cohorts {len(top)} eligible/date med {int(np.median(info['n_elig']))} | top-16 slots {info['top']} filled {info['filled_top']} delisted {info['delist']}")
            R, M, cls[sc] = self._p47_stats(top, allc, sc)
            if sc == "RF":
                st, sm = self._p47_spy(top, 20)
                S("SPY benchmark (same cohort windows)", f"SPY buy-and-hold over the cohorts tot {100 * st:+.1f}% mean cohort {100 * sm:+.2f}% | {self._p47_fx()}"[:198])
        ov = "A" if "A" in cls.values() else ("B" if "B" in cls.values() else "C")
        S("OVERALL DECISION", f"RF {cls['RF']} | L2 {cls['L2']} -> {ov}")
        self._s45_end()

    # ---------------- ROBUST ----------------
    def mode_p47robust(self):
        S = self.set_runtime_statistic
        self._s46_finish()
        for sc in ("RF", "L2"):
            top, allc, info = self._p47_cohorts(sc, "S1", "main", 20)
            dts = np.array([ch["date"] for ch in top]); yrs = np.array([_date.fromordinal(int(d)).year for d in dts])
            parts = []
            for nm, N in KEY:
                cr = run_portfolio(top, nm, N, c=NEUT)["cr"]
                p1 = cr[(dts >= P21[0]) & (dts <= P21[1])].mean(); p2 = cr[(dts >= P23[0]) & (dts <= P23[1])].mean()
                loyo = [np.prod(1 + cr[yrs != y]) - 1 for y in range(2021, 2026)]
                parts.append(f"{nm}{N} {100 * p1:+.1f}/{100 * p2:+.1f} L[{100 * min(loyo):+.0f},{100 * max(loyo):+.0f}]")
            S(f"R {sc} periods (mean cohort 21-22/23-25, LOYO total range)", " ".join(parts)[:198])
            for lab, args in (("2026 YTD", ("S1", "y26", 20)), ("S2", ("S2", "main", 20)), ("H10", ("S1", "main", 10)), ("H40", ("S1", "main", 40))):
                tp, al, inf = self._p47_cohorts(sc, *args)
                H = args[2]
                res = {k: metrics(run_portfolio(tp, k[0], k[1], c=NEUT), H) for k in KEY}
                txt = " ".join(f"{k[0]}{k[1]} {100 * v['total']:+.0f}" for k, v in res.items())
                if lab in ("S2", "H10", "H40"):
                    tot, _ = random_portfolios(al, 16, "T215", range(1000), c=NEUT)
                    txt += f" | T215 p(rand) {(tot >= res[('T215', 16)]['total']).mean():.2f}"
                S(f"R {sc} {lab} total% (n {len(tp)})", txt[:198])
            parts = []
            for u in (0.75, 0.5):
                for nm, N in (("EW", 16), ("T215", 16), ("EW", 3)):
                    m = metrics(run_portfolio(top, nm, N, u=u, c=NEUT), 20)
                    parts.append(f"u{int(100 * u)} {nm}{N} {100 * m['total']:+.0f}% mdd {100 * m['mdd']:.0f}")
            S(f"R {sc} budgets", " | ".join(parts)[:198])
            parts = []
            for cn in ("optimistic", "conservative"):
                for nm, N in (("EW", 16), ("T215", 16), ("EW", 3), ("ILLUS", 16)):
                    parts.append(f"{cn[:4]} {nm}{N} {100 * metrics(run_portfolio(top, nm, N, c=COST46[cn]), 20)['total']:+.0f}")
            parts.append(f"gross T215 {100 * metrics(run_portfolio(top, 'T215', 16, c=0.0), 20)['total']:+.0f} EW16 {100 * metrics(run_portfolio(top, 'EW', 16, c=0.0), 20)['total']:+.0f}")
            S(f"R {sc} costs total%", " | ".join(parts)[:198])
            self._s45_free()
        self._s45_end()

    # ---------------- LEVERAGE (synthetic) ----------------
    def mode_p47lev(self):
        S = self.set_runtime_statistic
        self._s46_finish()
        for sc in ("RF", "L2"):
            top, allc, info = self._p47_cohorts(sc, "S1", "main", 20)
            for nm, N in (("EW", 16), ("T215", 16), ("EW", 3)):
                parts = []
                for L in (1, 2, 3):
                    for fin, stress in ((0.06, False),) + (((0.0, False), (0.10, False), (0.06, True)) if (nm == "T215" and L == 3) else ()):
                        r = run_portfolio(top, nm, N, c=NEUT, L=L, fin=fin, stress=stress)
                        m = metrics(r, 20)
                        K = len(r["cr"])
                        dl = r["daily"].reshape(K, 20) if len(r["daily"]) == K * 20 else None
                        g = 1 + r["cr"]
                        hmin = dl.min(axis=1) / r["E"][:-1].clip(min=1e-9) if dl is not None else g
                        # block bootstrap of cohort sequences: probability that equity ever falls below 75/50/25/0 % of 8,000 CZK
                        rng = np.random.RandomState(4703)
                        mins = np.empty(2000)
                        for b in range(2000):
                            st = rng.randint(0, K, int(np.ceil(K / 3)))
                            idx = ((st[:, None] + np.arange(3)[None, :]).ravel()[:K]) % K
                            eq, mn = 1.0, 1.0
                            for j in idx:
                                mn = min(mn, eq * hmin[j]); eq *= g[j]
                                if eq <= 0:
                                    mn = 0.0; break
                            mins[b] = mn
                        pr = [100 * (mins <= x).mean() for x in (0.75, 0.5, 0.25, 0.0)]
                        tag = f"{L}x" + ("" if fin == 0.06 and not stress else (" stress" if stress else f" fin{int(100 * fin)}"))
                        main_ = f"{tag}: tot {100 * m['total']:+.0f}% mdd {100 * m['mdd']:.0f}% closeouts {r['closeouts']} ruin {int(r['ruined'])} worst day {100 * m['worst_day']:.0f}% gap {100 * m['worst_gap']:.0f}%"
                        ruin_ = f"{tag} {pr[0]:.0f}/{pr[1]:.0f}/{pr[2]:.0f}/{pr[3]:.0f}%"
                        parts.append((main_, ruin_))
                        self.lg(f"LEV {sc} {nm}{N} {main_} P(-25/50/75/100) {ruin_}")
                S(f"L {sc} {nm}{N}", " | ".join(a for a, b in parts[:3])[:198])
                S(f"L {sc} {nm}{N} P(equity -25/50/75/100%)", " | ".join(b for a, b in parts)[:198])
        self._s45_end()
