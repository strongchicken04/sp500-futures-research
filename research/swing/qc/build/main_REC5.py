# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
import json
from datetime import datetime, timedelta
# endregion
#
# SWING LEAN-native reconciliation (execution-semantics test, NOT a strategy experiment).
# One configuration on one instrument, traded with real LEAN orders on QC data:
#   - each day the engine signal is recomputed ONLINE from data available up to that bar (sw_run.get_spec +
#     sw_lib.simulate path trace), and LEAN orders follow the target: market-on-open for equities, market orders for
#     crypto / futures, stop-market orders for stop entries and protective stops, mapped-contract rolls for futures;
#   - fees = the engine's per-side cost on the fill value (custom fee model), zero slippage; sizing on a constant
#     base capital (no compounding), so P&L / base is comparable with the engine's daily stream;
#   - at the end the engine runs offline on the full history; the run reports both streams' statistics, their
#     correlation and differences, trade counts, costs, and online-vs-offline target mismatches (a look-ahead check
#     on real data). Aggregates only.
from sw_run import prep, get_spec, cost_of
from sw_lib import simulate

RECON = {"label": "REC5", "desc": "H061[H007] protective ATR stop", "cfg": {"h": "H061", "u": "ETF", "dir": 1, "base": "H007", "p": 2, "t": 10, "H": 5, "st": 2}, "kind": "equity", "ticker": "SPY", "cls": "ETF", "tname": "SPY", "start": "2008-01-01", "end": "2017-12-31"}          # injected: {"label", "cfg", "kind", "ticker", "start", "end", "cls"}
BASE = 10_000_000.0


class BpFee(FeeModel):
    def __init__(self, rate):
        super().__init__()
        self.rate = rate

    def get_order_fee(self, parameters):
        sec = parameters.security
        mult = sec.symbol_properties.contract_multiplier
        val = abs(parameters.order.absolute_quantity) * sec.price * mult
        return OrderFee(CashAmount(val * self.rate, "USD"))


class SwingRecon(QCAlgorithm):

    def initialize(self):
        R = RECON
        y0, m0, d0 = (int(x) for x in R["start"].split("-"))
        y1, m1, d1 = (int(x) for x in R["end"].split("-"))
        self.set_start_date(y0, m0, d0)
        self.set_end_date(y1, m1, d1)
        self.set_cash(1_000_000_000)
        self.cfg = R["cfg"]
        self.kind = R["kind"]
        if self.kind == "equity":
            self.sec = self.add_equity(R["ticker"], Resolution.DAILY)
        elif self.kind == "crypto":
            self.sec = self.add_crypto(R["ticker"], Resolution.DAILY, Market.COINBASE)
        else:
            self.sec = self.add_future(getattr(Futures.Indices, R["ticker"]), Resolution.DAILY,
                                       data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO,
                                       data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0)
        self.sym = self.sec.symbol
        self.cost, self.roll = cost_of(R["cls"], R["tname"], self.cfg["dir"])
        self.sec.set_fee_model(BpFee(self.cost))
        self.sec.set_slippage_model(ConstantSlippageModel(0))
        self.sec.set_leverage(10)
        self.hist_start = datetime(y0, m0, d0) - timedelta(days=700)
        self.arr = self._history(self.time)
        self.tgt = 0.0           # target notional fraction currently instructed
        self.qty_held_contract = None
        self.stop_ticket = None
        self.entry_ticket = None
        self.online = {}         # date -> (tgt, pend, sl) decided at that close
        self.pnl = {}            # date -> daily P&L / BASE (mark to close)
        self.last_val = None
        self.orders = 0
        self.fees = 0.0
        self.err = []

    # ------------------------------------------------------------------ data
    def _history(self, end):
        df = self.history(self.sym, self.hist_start, end, Resolution.DAILY)
        if df is None or len(df) == 0:
            return None
        df = df.reset_index()
        tcol = "time" if "time" in df.columns else df.columns[1]
        df = df.sort_values(tcol).drop_duplicates(tcol, keep="last")
        t = pd.to_datetime(df[tcol])
        mid = (t.dt.hour == 0) & (t.dt.minute == 0)
        t = t.where(~mid, t - pd.Timedelta(seconds=1))
        dates = t.dt.normalize().values.astype("datetime64[D]")
        o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
        v = df["volume"].values.astype(float) if "volume" in df.columns else np.zeros(len(df))
        ok = np.isfinite(c) & (c > 0) & (o > 0)
        keep = np.r_[True, dates[ok][1:] != dates[ok][:-1]]
        return {k: x[ok][keep] for k, x in (("dates", dates), ("o", o), ("h", h), ("l", l), ("c", c), ("v", np.nan_to_num(v)))}

    def _decide(self, arr):
        d = prep({"cls": RECON["cls"], "t": RECON["tname"], **arr})
        spec = get_spec(d, self.cfg)
        path = []
        simulate(d["o"], d["h"], d["l"], d["c"], d["w"], self.cost, self.roll, S=spec.get("S"), E=spec.get("E"),
                 X=spec.get("X"), H=spec.get("H", 0), stop_in=spec.get("si"), limit_in=spec.get("li"),
                 stop_out=spec.get("so"), stop_close=spec.get("sc"), direction=self.cfg["dir"], carry=d.get("fund"),
                 trail=spec.get("tr"), path=path)
        return path, d

    def _contract(self):
        return self.sec.mapped if self.kind == "future" else self.sym

    def _qty(self, frac, price):
        mult = self.securities[self._contract()].symbol_properties.contract_multiplier
        q = frac * BASE / (price * mult)
        return q if self.kind == "crypto" else float(int(round(q)))

    # ------------------------------------------------------------------ trading
    def on_data(self, slice):
        try:
            if self.kind == "future":
                for ch in slice.symbol_changed_events.values():          # roll: move the position to the new contract
                    q = self.portfolio[ch.old_symbol].quantity
                    if q != 0:
                        self.liquidate(ch.old_symbol)
                        self.market_order(ch.new_symbol, q)
                        self.orders += 2
            if not slice.bars.contains_key(self.sym):
                return
            bar = slice.bars[self.sym]
            # refresh the series (futures: full history each day keeps the back-adjusted scale consistent)
            if self.kind == "future":
                arr = self._history(self.time)
            else:
                arr = self.arr
                et = bar.end_time
                if et.hour == 0 and et.minute == 0:
                    et = et - timedelta(seconds=1)
                dt = np.datetime64(et.date(), "D")
                if arr["dates"][-1] < dt:
                    for k, x in (("dates", dt), ("o", bar.open), ("h", bar.high), ("l", bar.low), ("c", bar.close), ("v", bar.volume)):
                        arr[k] = np.append(arr[k], x)
            if arr is None or len(arr["c"]) < 300:
                return
            today = arr["dates"][-1]
            val = self.portfolio.total_portfolio_value
            if self.last_val is not None:
                self.pnl[today] = (val - self.last_val) / BASE
            self.last_val = val
            path, d = self._decide(arr)
            tgt, pend, sl = path[-1]
            self.online[today] = (tgt, pend, sl)
            price = arr["c"][-1]
            con = self._contract()
            # cancel unfilled pending stop entry of the previous day
            if self.entry_ticket is not None and self.entry_ticket.status not in (OrderStatus.FILLED,):
                self.entry_ticket.cancel()
            self.entry_ticket = None
            held = self.portfolio[con].quantity
            if pend is not None and held == 0:
                w = d["w"][-1]
                q = self._qty(self.cfg["dir"] * w, pend)
                if q != 0:
                    self.entry_ticket = self.stop_market_order(con, q, pend)
                    self.orders += 1
            elif tgt != self.tgt or (tgt != 0 and held == 0) or (tgt == 0 and held != 0):
                q_target = self._qty(tgt, price) if tgt != 0 else 0.0
                dq = q_target - held if (tgt == 0 or np.sign(tgt) != np.sign(held) or held == 0) else 0.0
                if dq != 0:
                    if self.kind == "equity":
                        self.market_on_open_order(con, dq)
                    else:
                        self.market_order(con, dq)
                    self.orders += 1
            self.tgt = tgt
            # protective stop for the held / incoming position
            if self.stop_ticket is not None and self.stop_ticket.status not in (OrderStatus.FILLED, OrderStatus.CANCELED):
                self.stop_ticket.cancel()
            self.stop_ticket = None
            if sl is not None and tgt != 0:
                q_after = self._qty(tgt, price)
                if q_after != 0:
                    self.stop_ticket = self.stop_market_order(con, -q_after, sl)
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-160:]}")

    def on_order_event(self, ev):
        if ev.status == OrderStatus.FILLED:
            self.fees += ev.order_fee.value.amount

    # ------------------------------------------------------------------ comparison
    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        f = lambda x, n=3: "NA" if (x is None or not np.isfinite(x)) else f"{x:.{n}f}"
        try:
            arr = self._history(self.time)
            path, d = self._decide(arr)
            g, k, en, ex = simulate(d["o"], d["h"], d["l"], d["c"], d["w"], self.cost, self.roll, **self._kw(d))
            eng = dict(zip(d["dates"], g - k))
            dates = sorted(x for x in self.pnl if x in eng)
            L = np.array([self.pnl[x] for x in dates]); E = np.array([eng[x] for x in dates])
            ann = 365.0 if self.kind == "crypto" else 252.0
            sh = lambda r: r.mean() / r.std() * np.sqrt(ann) if r.std() > 0 else np.nan
            corr = np.corrcoef(L, E)[0, 1] if L.std() > 0 and E.std() > 0 else np.nan
            mism = sum(1 for x, p in zip(d["dates"], path) if x in self.online and abs(self.online[x][0] - p[0]) > 1e-12)
            ncmp = sum(1 for x in d["dates"] if x in self.online)
            en_e = int(sum(en[i] for i, x in enumerate(d["dates"]) if x in set(dates)))
            S("R label", f"{RECON['label']} {RECON['ticker']} {json.dumps(self.cfg)}"[:200])
            S("R sharpe", f"LEAN {f(sh(L), 2)} engine {f(sh(E), 2)} | ann LEAN {f(L.mean() * ann)} engine {f(E.mean() * ann)} | days {len(dates)}")
            S("R stream", f"corr {f(corr)} | mean abs diff bp {f(np.abs(L - E).mean() * 1e4, 2)} | sum LEAN {f(L.sum())} engine {f(E.sum())} | "
                          f"max abs diff bp {f(np.abs(L - E).max() * 1e4, 1)}")
            S("R trades", f"LEAN orders {self.orders} | engine entries {en_e} | fees LEAN/base {f(self.fees / BASE, 4)} engine cost sum {f(k[[i for i, x in enumerate(d['dates']) if x in set(dates)]].sum(), 4)}")
            S("R online", f"online-vs-offline target mismatches {mism} of {ncmp} decision days")
        except Exception as e:
            import traceback
            self.err.append(f"END {type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-160:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])

    def _kw(self, d):
        spec = get_spec(d, self.cfg)
        return dict(S=spec.get("S"), E=spec.get("E"), X=spec.get("X"), H=spec.get("H", 0), stop_in=spec.get("si"), limit_in=spec.get("li"),
                    stop_out=spec.get("so"), stop_close=spec.get("sc"), direction=self.cfg["dir"], carry=d.get("fund"),
                    trail=spec.get("tr"))
