# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
import json
from datetime import datetime, timedelta
# endregion
#
# SWING order-level LEAN backtest of one frozen finalist on its whole universe (execution confirmation; holdout
# already used by the PP-1 run, so this is NOT a new holdout test). Every instrument is traded with real LEAN orders
# following the engine target recomputed online each day from the trailing TRAIL bars available at that close.
# Sizing: each instrument on the constant base BASE (no compounding), so the LEAN P&L / BASE equals the SUM of
# instrument streams and is compared with the engine's offline sum-stream per window. Aggregates only.
from sw_run import prep, get_spec, cost_of
from sw_lib import simulate, rstd, ret

RECON = {"label": "RECF4s7", "cfg": {"h": "H027", "u": "ETF", "dir": 1, "k": 250, "tv": 10, "lb": 20}, "kind": "equity", "tickers": ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "GLD", "SLV", "USO", "UNG", "TLT", "IEF", "SHY", "HYG", "LQD", "EEM", "EFA", "FXI"], "cls": "ETF", "start": "2021-01-01", "end": "2023-12-31", "windows": {"DISC": ["2003-01-01", "2017-12-31"], "VAL": ["2018-01-01", "2023-12-31"], "HOLD": ["2024-01-01", "2026-08-28"]}}          # injected: {"label", "cfg", "kind", "tickers", "cls", "start", "end", "windows"}
BASE = 10_000_000.0
TRAIL = 900


class BpFee(FeeModel):
    def __init__(self, rate):
        super().__init__()
        self.rate = rate

    def get_order_fee(self, parameters):
        sec = parameters.security
        val = abs(parameters.order.absolute_quantity) * sec.price * sec.symbol_properties.contract_multiplier
        return OrderFee(CashAmount(val * self.rate, "USD"))


def spec_of(d, cfg):
    if cfg["h"] == "H027":           # code H027 = registry H028 volatility-managed TSMOM (per-instrument daily scale)
        r = ret(d["c"], cfg["k"])
        s = np.where((r > 0) if cfg["dir"] > 0 else (r < 0), float(cfg["dir"]), 0.0)
        rv = rstd(ret(d["c"]), cfg["lb"]) * np.sqrt(252)
        with np.errstate(divide="ignore", invalid="ignore"):
            sc = np.nan_to_num(np.minimum(cfg["tv"] / 100.0 / rv, 3.0))
        sc[~np.isfinite(d["w"])] = np.nan
        return {"S": s, "wd": sc}
    return get_spec(d, cfg)


def run(d, cfg, cost, roll, path=None):
    sp = spec_of(d, cfg)
    return simulate(d["o"], d["h"], d["l"], d["c"], d["w"], cost, roll, S=sp.get("S"), E=sp.get("E"), X=sp.get("X"),
                    H=sp.get("H", 0), stop_in=sp.get("si"), limit_in=sp.get("li"), stop_out=sp.get("so"),
                    stop_close=sp.get("sc"), direction=cfg["dir"], trail=sp.get("tr"), wdaily=sp.get("wd"), path=path)


class SwingReconMulti(QCAlgorithm):

    def initialize(self):
        R = RECON
        y0, m0, d0 = (int(x) for x in R["start"].split("-"))
        y1, m1, d1 = (int(x) for x in R["end"].split("-"))
        self.set_start_date(y0, m0, d0)
        self.set_end_date(y1, m1, d1)
        self.set_cash(1_000_000_000_000)
        self.cfg = R["cfg"]
        self.st = {}
        for t in R["tickers"]:
            sec = self.add_crypto(t, Resolution.DAILY, Market.COINBASE) if R["kind"] == "crypto" else self.add_equity(t, Resolution.DAILY)
            cost, roll = cost_of(R["cls"], t, self.cfg["dir"])
            sec.set_fee_model(BpFee(cost))
            sec.set_slippage_model(ConstantSlippageModel(0))
            sec.set_leverage(100)
            self.st[t] = {"sym": sec.symbol, "cost": cost, "roll": roll, "arr": None, "tgt": 0.0, "entry": None, "stop": None,
                          "online": {}}
        self.hs = datetime(y0, m0, d0) - timedelta(days=1500)
        for t, s in self.st.items():
            s["arr"] = self._history(s["sym"], self.time)
        self.pnl = {}
        self.last_val = None
        self.orders = 0
        self.fees = 0.0
        self.err = []

    def _history(self, sym, end, start=None):
        df = self.history(sym, start or self.hs, end, Resolution.DAILY)
        if df is None or len(df) == 0:
            return {k: np.array([], dtype="datetime64[D]" if k == "dates" else float) for k in ("dates", "o", "h", "l", "c", "v")}
        df = df.reset_index()
        tcol = "time" if "time" in df.columns else df.columns[1]
        df = df.sort_values(tcol).drop_duplicates(tcol, keep="last")
        t = pd.to_datetime(df[tcol]); mid = (t.dt.hour == 0) & (t.dt.minute == 0)
        t = t.where(~mid, t - pd.Timedelta(seconds=1))
        dates = t.dt.normalize().values.astype("datetime64[D]")
        o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
        v = df["volume"].values.astype(float) if "volume" in df.columns else np.zeros(len(df))
        ok = np.isfinite(c) & (c > 0) & (o > 0)
        keep = np.r_[True, dates[ok][1:] != dates[ok][:-1]] if ok.sum() else np.array([], dtype=bool)
        return {k: x[ok][keep] for k, x in (("dates", dates), ("o", o), ("h", h), ("l", l), ("c", c), ("v", np.nan_to_num(v)))}

    def _qty(self, sym, frac, price):
        q = frac * BASE / price
        return q if RECON["kind"] == "crypto" else float(int(round(q)))

    def on_data(self, slice):
        try:
            today = None
            for t, s in self.st.items():
                if not slice.bars.contains_key(s["sym"]):
                    continue
                bar = slice.bars[s["sym"]]
                et = bar.end_time
                if et.hour == 0 and et.minute == 0:
                    et = et - timedelta(seconds=1)
                dt = np.datetime64(et.date(), "D")
                a = s["arr"]
                if len(a["dates"]) == 0 or a["dates"][-1] < dt:
                    for k, x in (("dates", dt), ("o", bar.open), ("h", bar.high), ("l", bar.low), ("c", bar.close), ("v", bar.volume)):
                        a[k] = np.append(a[k], x)
                today = dt if today is None or dt > today else today
                if len(a["c"]) < 300:
                    continue
                n0 = max(0, len(a["c"]) - TRAIL)
                d = prep({"cls": RECON["cls"], "t": t, **{k: v[n0:] for k, v in a.items()}})
                path = []
                run(d, self.cfg, s["cost"], s["roll"], path)
                tgt, pend, sl = path[-1]
                s["online"][dt] = tgt
                self._execute(t, s, tgt, pend, sl, d)
            if today is not None:
                val = self.portfolio.total_portfolio_value
                if self.last_val is not None:
                    self.pnl[today] = self.pnl.get(today, 0.0) + (val - self.last_val) / BASE
                self.last_val = val
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-160:]}")

    def _execute(self, t, s, tgt, pend, sl, d):
        sym = s["sym"]; price = d["c"][-1]
        if s["entry"] is not None and s["entry"].status != OrderStatus.FILLED:
            s["entry"].cancel()
        s["entry"] = None
        held = self.portfolio[sym].quantity
        crypto = RECON["kind"] == "crypto"
        if pend is not None and held == 0:
            q = self._qty(sym, self.cfg["dir"] * d["w"][-1], pend)
            if q != 0:
                s["entry"] = self.stop_market_order(sym, q, pend); self.orders += 1
        else:
            if tgt == 0:
                dq = -held
            elif held == 0 or np.sign(tgt) != np.sign(held):
                dq = self._qty(sym, tgt, price) - held
            elif self.cfg["h"] == "H027" and abs(self._qty(sym, tgt, price) - held) > 0.05 * abs(held):
                dq = self._qty(sym, tgt, price) - held          # daily-scaled weight: rebalance outside a 5 % band
            else:
                dq = 0.0
            if abs(dq) > 0 and (crypto or abs(dq) >= 1):
                if crypto:
                    self.market_order(sym, dq)
                else:
                    self.market_on_open_order(sym, dq)
                self.orders += 1
        s["tgt"] = tgt
        if s["stop"] is not None and s["stop"].status not in (OrderStatus.FILLED, OrderStatus.CANCELED):
            s["stop"].cancel()
        s["stop"] = None
        if sl is not None and tgt != 0:
            q = self._qty(sym, tgt, price)
            if q != 0:
                s["stop"] = self.stop_market_order(sym, -q, sl)

    def on_order_event(self, ev):
        if ev.status == OrderStatus.FILLED:
            self.fees += ev.order_fee.value.amount

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        f = lambda x, n=2: "NA" if (x is None or not np.isfinite(x)) else f"{x:.{n}f}"
        try:
            eng = {}
            mism = ncmp = 0
            for t, s in self.st.items():
                a = self._history(s["sym"], self.time)
                if len(a["c"]) < 300:
                    continue
                d = prep({"cls": RECON["cls"], "t": t, **a})
                path = []
                g, k, en, ex = run(d, self.cfg, s["cost"], s["roll"], path)
                for i, x in enumerate(d["dates"]):
                    eng[x] = eng.get(x, 0.0) + g[i] - k[i]
                    if x in s["online"]:
                        ncmp += 1
                        mism += abs(s["online"][x] - path[i][0]) > 1e-9
            ann = 365.0 if RECON["kind"] == "crypto" else 252.0
            S("R label", f"{RECON['label']} {RECON['cls']} n {len(self.st)} {json.dumps(self.cfg)}"[:200])
            S("R online", f"online(trailing {TRAIL} bars)-vs-offline target mismatches {mism} of {ncmp} instrument-days | orders {self.orders} | fees/base {f(self.fees / BASE, 3)}")
            for wn, (a0, z0) in RECON["windows"].items():
                ds = sorted(x for x in self.pnl if x in eng and np.datetime64(a0) <= x <= np.datetime64(z0))
                if len(ds) < 60:
                    continue
                L = np.array([self.pnl[x] for x in ds]); E = np.array([eng[x] for x in ds])
                sh = lambda r: r.mean() / r.std() * np.sqrt(ann) if r.std() > 0 else np.nan
                c = np.corrcoef(L, E)[0, 1] if L.std() > 0 and E.std() > 0 else np.nan
                S(f"R {wn}", f"Sharpe LEAN {f(sh(L))} engine {f(sh(E))} | sum LEAN {f(L.sum(), 3)} engine {f(E.sum(), 3)} | corr {f(c, 3)} | days {len(ds)}")
                # sufficient statistics so that segmented runs can be combined exactly
                S(f"Q {wn}", f"{len(ds)},{L.sum():.10e},{(L * L).sum():.10e},{E.sum():.10e},{(E * E).sum():.10e},{(L * E).sum():.10e}")
        except Exception as e:
            import traceback
            self.err.append(f"END {type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-160:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
