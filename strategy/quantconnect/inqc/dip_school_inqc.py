# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
from datetime import datetime
# endregion
#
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
            a = np.searchsorted(dates.values, np.datetime64("1999-01-01"))     # evaluation from 1999 (SMA300 warm-up)
            yrs = dates.year.values
            for k, pos in P.items():
                pos_prev = np.r_[0.0, pos[:-1]]                                  # position held over day t (set at close t-1)
                trades = np.abs(np.diff(np.r_[0.0, pos]))
                ret = pos_prev * r - trades * COST
                ret = ret[a:]; pp = pos_prev[a:]
                eq = 10000 * np.cumprod(1 + ret)
                yrsN = len(ret) / 252.0
                cagr = (eq[-1] / 10000) ** (1 / yrsN) - 1
                mdd = np.max(1 - eq / np.maximum.accumulate(eq))
                sh = ret.mean() / ret.std() * np.sqrt(252) if ret.std() > 0 else 0
                ent = np.where(np.diff(np.r_[0.0, pos[a:]]) > 0)[0]
                exits = np.where(np.diff(np.r_[pos[a:], 0.0]) < 0)[0]
                tr = []
                for e0 in ent:
                    e1 = exits[exits >= e0]
                    if len(e1):
                        e1 = e1[0]
                        tr.append(np.prod(1 + ret[e0 + 1:e1 + 2]) - 1)
                win = np.mean([x > 0 for x in tr]) if tr else 0
                avg = np.mean(tr) if tr else 0
                exposure = pp.mean()
                S(f"S {k}", f"final {eq[-1]:.0f} cagr {cagr:.2%} mdd {mdd:.1%} sharpe {sh:.2f} expo {exposure:.0%} trades {len(tr)} win {win:.0%} avg {avg:.2%}")
                ye = {}
                for y, v in zip(yrs[a:], eq):
                    ye[y] = v
                S(f"Y {k}", ",".join(f"{v / 1000:.1f}" for y, v in sorted(ye.items()))[:200])
            S("M period", f"{dates[a].date()}..{dates[-1].date()} days {n - a} vix_source {'CBOE' if self.cvix is not None else 'index'} vix_first {vx.dropna().index[0].date() if vx.dropna().size else 'NA'}")
            # worst / best years of BH vs SMA200 (for the 'what happened in crashes' slide)
            def yearly(pos):
                pos_prev = np.r_[0.0, pos[:-1]]; trades = np.abs(np.diff(np.r_[0.0, pos]))
                rr = pos_prev * r - trades * COST
                df = pd.Series(rr[a:], index=dates[a:])
                return (1 + df).groupby(df.index.year).prod() - 1
            yb = yearly(P["BH"]); y2 = yearly(P["SMA200"]); y3 = yearly(P["SMA300"])
            S("R crash years", " ".join(f"{y % 100:02d}:{yb[y]:+.0%}/{y2[y]:+.0%}/{y3[y]:+.0%}" for y in (2000, 2001, 2002, 2008, 2020, 2022))[:200])
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:80]}:{traceback.format_exc()[-200:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
