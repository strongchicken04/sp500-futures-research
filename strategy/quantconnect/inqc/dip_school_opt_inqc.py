# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
from datetime import datetime
# endregion
#
# OPTIMISATION ADD-ON (owner 2026-12-03: "optimise the holding period of the buy-the-dip systems"). Same entries as
# dip_school_inqc.py; holding period varied: fixed 5 / 20 / 60 / 120 / 250 days, or TREND = hold until the close falls
# below the 200-day average. Honest check: the best holding per system is chosen on 1999-2012 only (in-sample) and then
# shown on 2013-2026 (out-of-sample). Aggregates only.
# "VYPLATI SE KUPOVAT POKLES?" (school presentation, owner 2026-12-03). S&P 500 via SPY (split + dividend adjusted
# = total return), daily, computed INSIDE QuantConnect, aggregates only (summary metrics + year-end equity of each
# strategy). Rules are the textbook versions, fixed before results, no optimisation.
# Execution: signal at the close, position from that close (market-on-close); cash earns 0 %; cost 0.02 % per side.
# Strategies:
#   BH      buy and hold
#   SMA200  hold only while the close is above the 200-day average (else cash)
#   SMA300  hold only while the close is above the 300-day average
#   D1      big down day: day return <= -2 % -> buy, sell after 5 days
#   D2      three red days: 3 consecutive down closes -> buy, sell at the first up close (max 10 days)
#   D3      RSI(2) Connors: close > SMA200 and RSI(2) < 10 -> buy, sell when close > SMA5
#   D4      Bollinger: close < lower band (20, 2 sd) -> buy, sell when close > SMA20
#   D5      correction: drawdown from the all-time high crosses -10 % -> buy, hold 252 days
#   D6      bear market: drawdown crosses -20 % -> buy, hold 252 days
#   N1      fear (bad news): VIX close > 30 -> buy, hold 20 days
#   N2      jobs-report day: SPY down on the first Friday of the month (US jobs report, calendar approximation)
#           -> buy at that close, hold 5 days
#   N3      fear spike: VIX >= 1.5 x its 20-day average -> buy, hold 20 days

START = (1998, 1, 1)
END = (2026, 9, 1)
COST = 0.0002


class DipSchool(QCAlgorithm):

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
        self.err = []

    def _series(self, sym, start):
        df = self.history(sym, start, datetime(*END), Resolution.DAILY)
        if df is None or len(df) == 0:
            return None
        df = df.reset_index()
        tcol = "time" if "time" in df.columns else df.columns[1]
        s = pd.Series(df["close"].values.astype(float), index=pd.to_datetime(df[tcol]).dt.normalize())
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
            v2 = self._series(self.vix, datetime(1997, 1, 1))
            if vx is None or len(vx) < 100:
                vx = v2
            vx = vx.reindex(px.index).ffill()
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
                pos = np.zeros(n); i = 0; held = 0; inpos = False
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
            E = {}
            E["D1"] = lambda t: r[t] <= -0.02
            E["D2"] = lambda t: t >= 3 and d[t] < 0 and d[t - 1] < 0 and d[t - 2] < 0
            E["D3"] = lambda t: ok(s200[t]) and c[t] > s200[t] and rsi2[t] < 10
            E["D4"] = lambda t: ok(sd20[t]) and c[t] < s20[t] - 2 * sd20[t]
            E["N1"] = lambda t: ok(vxa[t]) and vxa[t] > 30
            E["N2"] = lambda t: first_fri[t] and r[t] < 0
            HOLDS = (5, 20, 60, 120, 250, "TREND")
            a = np.searchsorted(dates.values, np.datetime64("1999-01-01"))
            m = np.searchsorted(dates.values, np.datetime64("2013-01-01"))
            def stats(pos, lo, hi):
                pos_prev = np.r_[0.0, pos[:-1]]
                trades = np.abs(np.diff(np.r_[0.0, pos]))
                ret = (pos_prev * r - trades * COST)[lo:hi]
                eq = np.cumprod(1 + ret)
                yrsN = len(ret) / 252.0
                cagr = eq[-1] ** (1 / yrsN) - 1
                mdd = np.max(1 - eq / np.maximum.accumulate(eq))
                return cagr, mdd, pos_prev[lo:hi].mean(), 10000 * eq[-1]
            bh = np.ones(n)
            for lab, lo, hi in (("ALL", a, n), ("IS", a, m), ("OOS", m, n)):
                cg, md, ex, fv = stats(bh, lo, hi)
                S(f"B {lab}", f"buy&hold cagr {cg:.2%} mdd {md:.1%} final {fv:.0f}")
            for k, ent in E.items():
                recs = []
                for hd in HOLDS:
                    if hd == "TREND":
                        pos = hold_rule(ent, exit_fn=lambda t: ok(s200[t]) and c[t] < s200[t])
                    else:
                        pos = hold_rule(ent, n_hold=hd)
                    ca, ma, ea, fa = stats(pos, a, n)
                    ci, _, _, _ = stats(pos, a, m)
                    co, _, _, fo = stats(pos, m, n)
                    recs.append(f"{hd}:{fa / 1000:.1f}k,{ca:.1%},{ma:.0%},{ea:.0%},{ci:.1%},{co:.1%}")
                S(f"H {k}", " ".join(recs)[:200])
            S("M period", f"{dates[a].date()}..{dates[-1].date()} IS..2012 OOS 2013..; fields per holding: final(all),cagr(all),maxDD,exposure,cagrIS,cagrOOS")
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:80]}:{traceback.format_exc()[-200:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
