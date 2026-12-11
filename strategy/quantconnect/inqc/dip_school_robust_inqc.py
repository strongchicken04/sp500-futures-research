# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
from datetime import datetime
# endregion
#
# ROBUSTNESS for the buy-the-dip study (paper version, 2026-12-11). Same strategies, data and rules as
# dip_school_inqc.py. Computed INSIDE QuantConnect, aggregate statistics only.
# Variants (evaluation 1999-01-04 .. 2026-08-31):
#   base   : signal at close t, position from close t, cash 0 %, cost 0.02 %/side  (= the original study)
#   tbill  : as base, but cash earns the 3-month T-bill rate (US Treasury yield curve, daily, /252)
#   lag1   : as tbill, but the position changes one close later (signal t -> trade at close t+1)
#   cost10 : as tbill, cost 0.10 %/side
# Per strategy also: annualised mean SPY return on invested days vs all days (Welch t), and a stationary
# bootstrap (mean block 20 days, 1000 draws) of the difference in Sharpe ratio (excess of T-bill) and in CAGR
# versus buy & hold (tbill variant): share of draws in which the strategy beats buy & hold.
# Sub-period CAGR (1999-2012 / 2013-2026-08) for BH, SMA200, SMA300 (tbill and base).

START = (1998, 1, 1)
END = (2026, 9, 1)


class DipRobust(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(100000)
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        try:
            self.cvix = self.add_data(CBOE, "VIX", Resolution.DAILY).symbol
        except Exception:
            self.cvix = None
        try:
            self.ust = self.add_data(USTreasuryYieldCurveRate, "USTYCR", Resolution.DAILY).symbol
        except Exception as e:
            self.ust = None
        self.err = []

    def _series(self, sym, start, col="close"):
        df = self.history(sym, start, datetime(*END), Resolution.DAILY)
        if df is None or len(df) == 0:
            return None
        df = df.reset_index()
        tcol = "time" if "time" in df.columns else df.columns[1]
        if col not in df.columns:
            self.err.append(f"cols {list(df.columns)[:12]}")
            return None
        s = pd.Series(df[col].values.astype(float), index=pd.to_datetime(df[tcol]).dt.normalize())
        return s[~s.index.duplicated(keep="last")].sort_index()

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        try:
            px = self._series(self.spy, datetime(1997, 1, 1))
            vx = None
            if self.cvix is not None:
                try:
                    vx = self._series(self.cvix, datetime(1997, 1, 1))
                except Exception as e:
                    self.err.append(f"cboe {type(e).__name__}")
            if vx is None or len(vx) < 100:
                vx = self._series(self.vix, datetime(1997, 1, 1))
            vx = vx.reindex(px.index).ffill()
            # 3-month T-bill (annual %, as published) -> daily cash return
            tb = None
            if self.ust is not None:
                for col in ("threemonth", "three_month", "ThreeMonth"):
                    try:
                        tb = self._series(self.ust, datetime(1997, 1, 1), col)
                    except Exception as e:
                        self.err.append(f"ust {col} {type(e).__name__}")
                        tb = None
                    if tb is not None and len(tb) > 1000:
                        break
            tb_src = "USTYCR 3m" if tb is not None else "NONE"
            if tb is None:
                tbd = np.zeros(len(px))
            else:
                tbd = (tb.reindex(px.index).ffill().bfill().values / 100.0) / 252.0
                tbd = np.nan_to_num(tbd, nan=0.0)

            r = px.pct_change().fillna(0.0).values
            c = px.values
            n = len(c)
            dates = px.index
            s200 = pd.Series(c).rolling(200).mean().values
            s300 = pd.Series(c).rolling(300).mean().values
            s20 = pd.Series(c).rolling(20).mean().values
            s5 = pd.Series(c).rolling(5).mean().values
            sd20 = pd.Series(c).rolling(20).std().values
            d = np.diff(c, prepend=np.nan)
            up = pd.Series(np.where(d > 0, d, 0.0)); dn = pd.Series(np.where(d < 0, -d, 0.0))
            rsi2 = (100 - 100 / (1 + up.ewm(alpha=0.5, adjust=False).mean() / dn.ewm(alpha=0.5, adjust=False).mean())).values
            ath = np.maximum.accumulate(c)
            ddn = c / ath - 1
            vxa = vx.values
            vx20 = pd.Series(vxa).rolling(20).mean().values
            first_fri = np.array([(dt.weekday() == 4 and dt.day <= 7) for dt in dates])

            def hold_rule(entry, n_hold=None, exit_fn=None, max_hold=None):
                pos = np.zeros(n); held = 0; inpos = False
                for t in range(n):
                    if inpos:
                        held += 1
                        done = (n_hold is not None and held >= n_hold) or (exit_fn is not None and exit_fn(t)) or (max_hold is not None and held >= max_hold)
                        if done:
                            inpos = False
                    if not inpos and entry(t):
                        inpos = True; held = 0
                    pos[t] = 1.0 if inpos else 0.0
                return pos

            ok = lambda x: x == x
            P = {}
            P["BH"] = np.ones(n)
            P["SMA200"] = np.where(np.isfinite(s200) & (c > s200), 1.0, 0.0)
            P["SMA300"] = np.where(np.isfinite(s300) & (c > s300), 1.0, 0.0)
            P["D1"] = hold_rule(lambda t: r[t] <= -0.02, n_hold=5)
            P["D2"] = hold_rule(lambda t: t >= 3 and d[t] < 0 and d[t - 1] < 0 and d[t - 2] < 0, exit_fn=lambda t: d[t] > 0, max_hold=10)
            P["D3"] = hold_rule(lambda t: ok(s200[t]) and c[t] > s200[t] and rsi2[t] < 10, exit_fn=lambda t: ok(s5[t]) and c[t] > s5[t])
            P["D4"] = hold_rule(lambda t: ok(sd20[t]) and c[t] < s20[t] - 2 * sd20[t], exit_fn=lambda t: c[t] > s20[t])
            P["D5"] = hold_rule(lambda t: t > 0 and ddn[t] <= -0.10 < ddn[t - 1], n_hold=252)
            P["D6"] = hold_rule(lambda t: t > 0 and ddn[t] <= -0.20 < ddn[t - 1], n_hold=252)
            P["N1"] = hold_rule(lambda t: ok(vxa[t]) and vxa[t] > 30, n_hold=20)
            P["N2"] = hold_rule(lambda t: first_fri[t] and r[t] < 0, n_hold=5)
            P["N3"] = hold_rule(lambda t: ok(vx20[t]) and vxa[t] >= 1.5 * vx20[t], n_hold=20)
            a = np.searchsorted(dates.values, np.datetime64("1999-01-01"))
            split = np.searchsorted(dates.values, np.datetime64("2013-01-01"))
            yrs_all = (n - a) / 252.0

            def daily(pos, lag=0, cash=True, cost=0.0002):
                p = pos.copy()
                if lag:
                    p = np.r_[np.zeros(lag), p[:-lag]]
                pp = np.r_[0.0, p[:-1]]
                tr = np.abs(np.diff(np.r_[0.0, p]))
                rr = pp * r + (1 - pp) * (tbd if cash else 0.0) - tr * cost
                return rr, pp

            def cagr(x):
                return float(np.prod(1 + x) ** (252.0 / len(x)) - 1)

            def mdd(x):
                eq = np.cumprod(1 + x)
                return float(np.max(1 - eq / np.maximum.accumulate(eq)))

            def sharpe_ex(x, rf):
                e = x - rf
                return float(e.mean() / e.std() * np.sqrt(252)) if e.std() > 0 else 0.0

            rf = tbd[a:]
            bh_t, _ = daily(P["BH"])
            bh_t = bh_t[a:]
            # stationary bootstrap indices (Politis-Romano), mean block 20, B draws, common to all strategies
            rng = np.random.default_rng(20261211)
            B = 1000; m = len(bh_t); pblk = 1.0 / 20
            idx = np.empty((B, m), dtype=np.int32)
            for b in range(B):
                starts = rng.random(m) < pblk
                starts[0] = True
                jumps = rng.integers(0, m, size=m)
                cur = np.empty(m, dtype=np.int64)
                k = 0
                for t in range(m):
                    if starts[t]:
                        k = jumps[t]
                    else:
                        k = k + 1
                        if k >= m:
                            k = 0
                    cur[t] = k
                idx[b] = cur
            rfb = rf[idx]
            bhb = bh_t[idx]
            bh_ex = bhb - rfb
            bh_sr = bh_ex.mean(axis=1) / bh_ex.std(axis=1)
            bh_lg = np.log1p(bhb).sum(axis=1)
            del bh_ex

            for k, pos in P.items():
                rb, pp = daily(pos, cash=False)
                rt, _ = daily(pos)
                rl, _ = daily(pos, lag=1)
                rc, _ = daily(pos, cost=0.0010)
                rb, rt, rl, rc, pp = rb[a:], rt[a:], rl[a:], rc[a:], pp[a:]
                S(f"R {k}", f"base {cagr(rb):.2%} tbill {cagr(rt):.2%} lag1 {cagr(rl):.2%} cost10 {cagr(rc):.2%} | mdd tbill {mdd(rt):.1%} lag1 {mdd(rl):.1%} | SRx tbill {sharpe_ex(rt, rf):.2f} lag1 {sharpe_ex(rl, rf):.2f}")
                # invested-day mean vs all days (SPY return only)
                ri = r[a:][pp > 0.5]; rall = r[a:]
                if k != "BH" and len(ri) > 30:
                    mi = ri.mean() * 252; ma = rall.mean() * 252
                    tstat = (ri.mean() - rall.mean()) / np.sqrt(ri.var(ddof=1) / len(ri) + rall.var(ddof=1) / len(rall))
                    sb = rt[idx]
                    ex = sb - rfb
                    sr = ex.mean(axis=1) / ex.std(axis=1)
                    lg = np.log1p(sb).sum(axis=1)
                    p_sr = float(np.mean(sr > bh_sr)); p_cg = float(np.mean(lg > bh_lg))
                    dsr = (sharpe_ex(rt, rf) - sharpe_ex(bh_t, rf))
                    ci = np.percentile((sr - bh_sr) * np.sqrt(252), [2.5, 97.5])
                    S(f"T {k}", f"inv days {len(ri)} ann mean inv {mi:.1%} all {ma:.1%} t {tstat:.2f} | dSRx {dsr:+.2f} ci [{ci[0]:+.2f},{ci[1]:+.2f}] P(SR>BH) {p_sr:.3f} P(CAGR>BH) {p_cg:.3f}")
                    del sb, ex
            # sub-periods
            parts = []
            for k in ("BH", "SMA200", "SMA300"):
                rb, _ = daily(P[k], cash=False); rt, _ = daily(P[k])
                parts.append(f"{k} {cagr(rb[a:split]):.1%}/{cagr(rb[split:]):.1%} t {cagr(rt[a:split]):.1%}/{cagr(rt[split:]):.1%}")
            S("P subperiods base IS/OOS, tbill IS/OOS", " ; ".join(parts)[:200])
            S("M meta", f"{dates[a].date()}..{dates[-1].date()} days {n - a} tbill {tb_src} mean {rf.mean() * 252:.2%} B {B} block 20 vix {'CBOE' if self.cvix is not None else 'index'}")
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:80]}:{traceback.format_exc()[-200:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
