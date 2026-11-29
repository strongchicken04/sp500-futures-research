# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
import json
from datetime import datetime, timedelta
# endregion
#
# SWING order-level LEAN backtest of a frozen U-EQ candidate (execution confirmation; not a new test).
# Universe = the same monthly point-in-time selection as sw_eq_main (price >= 5, fundamentals, top N by dollar volume).
# Each day every held or member stock gets its engine target recomputed ONLINE from its trailing bars; entries only for
# current universe members (as in the engine), exits follow the engine for every held stock. Real LEAN orders
# (market-on-open), bp fee model, zero slippage, each stock sized on the constant base BASE. At the end the engine runs
# offline on each touched stock's history (with the recorded membership) and the summed daily streams are compared.
from sw_run import prep, get_spec, cost_of
from sw_lib import simulate

RECON = {"label": "RECEQ4b", "cfg": {"h": "H032", "u": "EQ", "dir": 1, "v": 0.6, "H": 10}, "start": "2024-01-01", "end": "2026-08-27"}          # {"label", "cfg", "start", "end"}
BASE = 10_000_000.0
TOPN = 500
TRAIL = 600


class BpFee(FeeModel):
    def __init__(self, rate):
        super().__init__()
        self.rate = rate

    def get_order_fee(self, parameters):
        val = abs(parameters.order.absolute_quantity) * parameters.security.price
        return OrderFee(CashAmount(val * self.rate, "USD"))


class SwingReconEq(QCAlgorithm):

    def initialize(self):
        y0, m0, d0 = (int(x) for x in RECON["start"].split("-"))
        y1, m1, d1 = (int(x) for x in RECON["end"].split("-"))
        self.set_start_date(y0, m0, d0)
        self.set_end_date(y1, m1, d1)
        self.set_cash(1_000_000_000_000)
        self.cfg = RECON["cfg"]
        self.cost, self.roll = cost_of("EQ", "x", self.cfg["dir"])
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.select)
        self.last_month = None
        self.members = set()
        self.mem_log = {}          # key -> list of [start, end]
        self.arr = {}
        self.sym = {}
        self.online = {}
        self.pnl = {}
        self.last_val = None
        self.orders = 0
        self.fees = 0.0
        self.err = []

    def select(self, fundamental):
        m = (self.time.year, self.time.month)
        if m == self.last_month:
            return Universe.UNCHANGED
        self.last_month = m
        f = [x for x in fundamental if x.has_fundamental_data and x.price >= 5 and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        return [x.symbol for x in f[:TOPN]]

    def _key(self, sym):
        return sym.value + "|" + str(sym.id)

    def on_securities_changed(self, changes):
        d = self.time.date()
        for sec in changes.added_securities:
            k = self._key(sec.symbol)
            sec.set_fee_model(BpFee(self.cost))
            sec.set_slippage_model(ConstantSlippageModel(0))
            sec.set_leverage(1000)
            self.members.add(k); self.sym[k] = sec.symbol
            self.mem_log.setdefault(k, []).append([d, None])
            if k not in self.arr:
                self.arr[k] = self._hist(sec.symbol, 420)
        for sec in changes.removed_securities:
            k = self._key(sec.symbol)
            self.members.discard(k)
            if self.mem_log.get(k) and self.mem_log[k][-1][1] is None:
                self.mem_log[k][-1][1] = d

    def _hist(self, sym, n):
        out = {"dates": [], "o": [], "h": [], "l": [], "c": [], "v": []}
        try:
            df = self.history(sym, n, Resolution.DAILY)
            if df is not None and len(df):
                df = df.reset_index()
                tcol = "time" if "time" in df.columns else df.columns[1]
                for _, r in df.iterrows():
                    self._app(out, pd.Timestamp(r[tcol]), r["open"], r["high"], r["low"], r["close"], r.get("volume", 0.0))
        except Exception as e:
            self.err.append(f"hist {type(e).__name__}")
        return out

    def _app(self, a, ts, o, h, l, c, v):
        if ts.hour == 0 and ts.minute == 0:
            ts = ts - pd.Timedelta(seconds=1)
        dt = np.datetime64(ts.date(), "D")
        if a["dates"] and a["dates"][-1] >= dt:
            return
        a["dates"].append(dt); a["o"].append(float(o)); a["h"].append(float(h)); a["l"].append(float(l)); a["c"].append(float(c)); a["v"].append(float(v))

    def _mask(self, k, dates, end):
        mem = np.zeros(len(dates), dtype=bool)
        for s0, s1 in self.mem_log.get(k, []):
            mem |= (dates >= np.datetime64(s0, "D")) & (dates <= (np.datetime64(s1, "D") if s1 else end))
        return mem

    def _decide(self, k, a):
        n0 = max(0, len(a["c"]) - TRAIL)
        arr = {kk: np.array(v[n0:], dtype="datetime64[D]" if kk == "dates" else float) for kk, v in a.items()}
        d = prep({"cls": "EQ", "t": "x", **arr})
        d["w"] = np.where(self._mask(k, d["dates"], d["dates"][-1]), d["w"], np.nan)   # entries only while a member
        sp = get_spec(d, self.cfg)
        path = []
        simulate(d["o"], d["h"], d["l"], d["c"], d["w"], self.cost, self.roll, S=sp.get("S"), E=sp.get("E"), X=sp.get("X"),
                 H=sp.get("H", 0), direction=self.cfg["dir"], path=path)
        return path[-1][0], d["c"][-1]

    def on_data(self, slice):
        try:
            today = None
            for sym, bar in slice.bars.items():
                k = self._key(sym)
                if k not in self.arr:
                    continue
                a = self.arr[k]
                self._app(a, pd.Timestamp(bar.end_time), bar.open, bar.high, bar.low, bar.close, bar.volume)
                dt = a["dates"][-1]
                today = dt if today is None or dt > today else today
                held = self.portfolio[sym].quantity
                member = k in self.members
                if len(a["c"]) < 300 or (not member and held == 0):
                    continue
                tgt, px = self._decide(k, a)             # membership gates entries; exits follow the engine
                self.online[(k, dt)] = tgt
                if tgt == 0 and held != 0:
                    self.market_on_open_order(sym, -held); self.orders += 1
                elif tgt != 0 and held == 0:
                    q = float(int(round(tgt * BASE / px)))
                    if q != 0:
                        self.market_on_open_order(sym, q); self.orders += 1
            if today is not None:
                val = self.portfolio.total_portfolio_value
                if self.last_val is not None:
                    self.pnl[today] = self.pnl.get(today, 0.0) + (val - self.last_val) / BASE
                self.last_val = val
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:50]}:{traceback.format_exc()[-120:]}")

    def on_order_event(self, ev):
        if ev.status == OrderStatus.FILLED:
            self.fees += ev.order_fee.value.amount

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        f = lambda x, n=2: "NA" if (x is None or not np.isfinite(x)) else f"{x:.{n}f}"
        try:
            a0 = np.datetime64(RECON["start"]); z0 = np.datetime64(RECON["end"])
            eng = {}
            mism = ncmp = 0
            touched = {k for (k, _) in self.online}
            for k in touched:
                a = self.arr[k]
                arr = {kk: np.array(v, dtype="datetime64[D]" if kk == "dates" else float) for kk, v in a.items()}
                d = prep({"cls": "EQ", "t": k, **arr})
                d["w"] = np.where(self._mask(k, d["dates"], z0), d["w"], np.nan)
                sp = get_spec(d, self.cfg)
                path = []
                g, kc, en, ex = simulate(d["o"], d["h"], d["l"], d["c"], d["w"], self.cost, self.roll, S=sp.get("S"), E=sp.get("E"),
                                         X=sp.get("X"), H=sp.get("H", 0), direction=self.cfg["dir"], path=path)
                for i, x in enumerate(d["dates"]):
                    if a0 <= x <= z0:
                        eng[x] = eng.get(x, 0.0) + g[i] - kc[i]
                        if (k, x) in self.online:
                            ncmp += 1
                            mism += abs(self.online[(k, x)] - path[i][0]) > 1e-9
            ds = sorted(x for x in self.pnl if x in eng)
            L = np.array([self.pnl[x] for x in ds]); E = np.array([eng[x] for x in ds])
            sh = lambda r: r.mean() / r.std() * np.sqrt(252) if len(r) > 20 and r.std() > 0 else np.nan
            c = np.corrcoef(L, E)[0, 1] if L.std() > 0 and E.std() > 0 else np.nan
            S("R label", f"{RECON['label']} EQ {json.dumps(self.cfg)} {RECON['start']}..{RECON['end']}"[:200])
            S("R seg", f"Sharpe LEAN {f(sh(L))} engine {f(sh(E))} | sum LEAN {f(L.sum(), 3)} engine {f(E.sum(), 3)} | corr {f(c, 3)} | days {len(ds)}")
            S("Q seg", f"{len(ds)},{L.sum():.10e},{(L * L).sum():.10e},{E.sum():.10e},{(E * E).sum():.10e},{(L * E).sum():.10e}")
            S("R online", f"online(trailing {TRAIL})-vs-offline mismatches {mism} of {ncmp} stock-days | orders {self.orders} | fees/base {f(self.fees / BASE, 3)} | stocks {len(touched)}")
        except Exception as e:
            import traceback
            self.err.append(f"END {type(e).__name__}:{str(e)[:50]}:{traceback.format_exc()[-120:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
