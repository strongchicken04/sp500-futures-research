# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
import time, json, hashlib
from datetime import datetime, timedelta
# endregion
#
# SWING single-stock universe batch (U-EQ): point-in-time liquid US equities selected by LEAN universe selection
# (monthly: price >= $5, has fundamental data, top N by daily dollar volume; delisted names included by QC's
# survivorship-free universe). Daily bars are collected during the backtest (DISC only: 2005-2017); each newly added
# stock gets a history prefill for the 252-bar warm-up. A stock can open trades only while it is a universe member.
# Configurations from tools/grids.py (u == "EQ") are evaluated inside QC; only aggregate metrics leave QC.
from sw_lib import encode_txt, pack
from sw_run import prep, run_universe
from grids import configs

BATCH = "YRS5"
LO, HI = 0, 0
CFG_SHA = "bcd4bee01256"
ENGINE = "SWE-1.2"
TOPN = 500
MODE = "YRS"
FROZEN = [{"h": "H056", "u": "EQ", "dir": 1, "k": 1.5, "split": "lo", "H": 5}, {"h": "H076", "u": "EQ", "dir": 1, "k": 60, "s": 0, "q": 0.2}, {"h": "H017", "u": "EQ", "dir": 1, "p": 1.0, "H": 20}, {"h": "H078", "u": "EQ", "dir": 1, "k": 120, "s": 5, "q": 0.1}, {"h": "H078", "u": "EQ", "dir": 1, "k": 250, "s": 5, "q": 0.1}, {"h": "H031", "u": "EQ", "dir": 1, "v": 3, "H": 3}, {"h": "H056", "u": "EQ", "dir": 1, "k": 1.5, "split": "hi", "H": 1}, {"h": "H009", "u": "EQ", "dir": -1, "k": 5, "H": 1}, {"h": "H056", "u": "EQ", "dir": -1, "k": 1.5, "split": "lo", "H": 1}, {"h": "H032", "u": "EQ", "dir": 1, "v": 0.8, "H": 5}, {"h": "H086", "u": "EQ", "dir": 1, "q": 0.1, "measure": "gpa"}, {"h": "H077", "u": "EQ", "dir": 1, "k": 1, "H": 5, "q": 0.2}, {"h": "H056", "u": "EQ", "dir": -1, "k": 2, "split": "lo", "H": 3}, {"h": "H009", "u": "EQ", "dir": -1, "k": 1, "H": 3}, {"h": "H087", "u": "EQ", "dir": 1, "q": 0.1}, {"h": "H079", "u": "EQ", "dir": 1, "q": 0.2}, {"h": "H083", "u": "EQ", "dir": 1, "measure": "beta", "k": 60, "q": 0.1}, {"h": "H083", "u": "EQ", "dir": 1, "measure": "beta", "k": 250, "q": 0.2}, {"h": "H033", "u": "EQ", "dir": 1, "n": 55, "H": 10}, {"h": "H009", "u": "EQ", "dir": -1, "k": 3, "H": 3}, {"h": "H056", "u": "EQ", "dir": -1, "k": 2, "split": "hi", "H": 1}, {"h": "H017", "u": "EQ", "dir": 1, "p": 0.95, "H": 10}, {"h": "H017", "u": "EQ", "dir": 1, "p": 0.98, "H": 20}, {"h": "H017", "u": "EQ", "dir": -1, "p": 0.95, "H": 10}, {"h": "H034", "u": "EQ", "dir": 1, "v": 1, "n": 20, "H": 10}, {"h": "H077", "u": "EQ", "dir": 1, "k": 3, "H": 3, "q": 0.1}, {"h": "H031", "u": "EQ", "dir": 1, "v": 3, "H": 5}, {"h": "H034", "u": "EQ", "dir": 1, "v": 1.5, "n": 55, "H": 20}, {"h": "H009", "u": "EQ", "dir": -1, "k": 1, "H": 5}, {"h": "H084", "u": "EQ", "dir": 1, "Y": 10, "q": 0.2}]
DETAIL = []                  # YRS (AP-1c audit): indices into FROZEN with full per-year output


class SwingEq(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2005, 1, 1)
        if MODE == "HOLDEQ":
            self.set_end_date(2026, 8, 27)            # PP-1b one-shot holdout (pre-registered)
        elif MODE in ("SCREEN", "YRS"):
            self.set_end_date(2017, 12, 31)
        else:
            self.set_end_date(2023, 12, 31)           # holdout never loaded
        self.set_cash(100000)
        self.t0 = time.time()
        if MODE in ("HOLDEQ", "YRS"):
            self.cfgs = list(FROZEN)
        elif MODE == "VALIDATE":
            keys = set((c["h"], c["u"], c["dir"]) for c in FROZEN)
            self.cfgs = [c for c in configs() if (c["h"], c["u"], c["dir"]) in keys]
            self.cand = [self.cfgs.index(c) for c in FROZEN]
        else:
            self.cfgs = configs()[LO:HI]
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.select)
        self.last_month = None
        self.data = {}          # symbol str -> dict of lists
        self.member = {}        # symbol str -> list of [start, end] dates
        self.symobj = {}        # symbol str -> Symbol
        self.gap_fixed = 0
        self.prefill_n = 0
        self.err = []
        self.fund = {}          # symbol str -> list of (date, ey, bp, gpa, roe) at monthly selection (H085-H087)
        self.need_fund = any(c["h"] in ("H085", "H086", "H087") for c in (self.cfgs if MODE != "VALIDATE" else FROZEN))

    def select(self, fundamental):
        m = (self.time.year, self.time.month)
        if m == self.last_month:
            return Universe.UNCHANGED
        self.last_month = m
        f = [x for x in fundamental if x.has_fundamental_data and x.price >= 5 and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        if self.need_fund:
            d = np.datetime64(self.time.date(), "D")
            for x in f[:TOPN]:
                self.fund.setdefault(x.symbol.value + "|" + str(x.symbol.id), []).append((d,) + self._fvals(x))
        return [x.symbol for x in f[:TOPN]]

    def _fvals(self, x):
        def g(fn):
            try:
                v = float(fn())
                return v if np.isfinite(v) and v != 0.0 else np.nan
            except Exception:
                return np.nan
        ey = g(lambda: x.valuation_ratios.earning_yield)
        bp = g(lambda: x.valuation_ratios.book_value_yield)
        gp = g(lambda: x.financial_statements.income_statement.gross_profit.twelve_months)
        ta = g(lambda: x.financial_statements.balance_sheet.total_assets.twelve_months)
        roe = g(lambda: x.operation_ratios.roe.value)
        return ey, bp, (gp / ta if np.isfinite(gp) and np.isfinite(ta) and ta > 0 else np.nan), roe

    def _fcov(self):
        """share of finite values per fundamental field over all recorded stock-months (diagnostic)"""
        rows = [r for v in self.fund.values() for r in v]
        if not rows:
            return "fcov NA"
        return "fcov " + "/".join(f"{np.mean([np.isfinite(r[j]) for r in rows]):.2f}" for j in range(1, 5))

    def _aux(self):
        aux = {}
        for k, rows in self.fund.items():
            if k not in self.data:
                continue
            dd = np.array([r[0] for r in rows], dtype="datetime64[D]")
            for j, nm in enumerate(("EY", "BP", "GPA", "ROE")):
                v = np.array([r[j + 1] for r in rows], dtype=float)
                if np.isfinite(v).any():
                    aux[nm + ":" + k] = (dd, v)
        return aux

    def on_securities_changed(self, changes):
        d = self.time.date()
        for sec in changes.added_securities:
            k = sec.symbol.value + "|" + str(sec.symbol.id)
            self.member.setdefault(k, []).append([d, None])
            self.symobj[k] = sec.symbol
            if k not in self.data:
                self.data[k] = {"dates": [], "o": [], "h": [], "l": [], "c": [], "v": []}
                try:
                    df = self.history(sec.symbol, 380, Resolution.DAILY)
                    if df is not None and len(df):
                        df = df.reset_index()
                        tcol = "time" if "time" in df.columns else df.columns[1]
                        for _, r in df.iterrows():
                            self._add(k, pd.Timestamp(r[tcol]), r["open"], r["high"], r["low"], r["close"], r.get("volume", 0.0))
                        self.prefill_n += 1
                except Exception as e:
                    self.err.append(f"prefill {type(e).__name__}")
        for sec in changes.removed_securities:
            k = sec.symbol.value + "|" + str(sec.symbol.id)
            if k in self.member and self.member[k] and self.member[k][-1][1] is None:
                self.member[k][-1][1] = d

    def _complete_history(self):
        """Replace the bars collected during membership by each stock's COMPLETE daily history (fix 2026-11-29): bars
        collected only while a stock was a universe member left gaps after removal, and an engine position open at
        removal then jumped the gap in one bar. Entries stay gated by membership; exits now see continuous prices."""
        end = self.end_date
        start = self.start_date - timedelta(days=400)
        keys = [k for k in self.data if k in self.symobj]
        self.gap_fixed = 0
        for i in range(0, len(keys), 50):
            chunk = keys[i:i + 50]
            try:
                df = self.history([self.symobj[k] for k in chunk], start, end, Resolution.DAILY)
            except Exception as e:
                self.err.append(f"complete {type(e).__name__}"); continue
            if df is None or len(df) == 0:
                continue
            df = df.reset_index()
            tcol = "time" if "time" in df.columns else df.columns[-1]
            for k in chunk:
                sub = df[df["symbol"].astype(str) == str(self.symobj[k])] if "symbol" in df.columns else None
                if sub is None or len(sub) < 2:
                    continue
                a = {"dates": [], "o": [], "h": [], "l": [], "c": [], "v": []}
                for ts, o, h, l, c, v in zip(sub[tcol], sub["open"], sub["high"], sub["low"], sub["close"], sub.get("volume", sub["close"] * 0)):
                    self._app_to(a, pd.Timestamp(ts), o, h, l, c, v)
                if len(a["dates"]) >= len(self.data[k]["dates"]):
                    self.data[k] = a
                    self.gap_fixed += 1

    def _app_to(self, a, ts, o, h, l, c, v):
        if ts.hour == 0 and ts.minute == 0:
            ts = ts - pd.Timedelta(seconds=1)
        dt = np.datetime64(ts.date(), "D")
        if a["dates"] and a["dates"][-1] >= dt:
            return
        a["dates"].append(dt); a["o"].append(float(o)); a["h"].append(float(h)); a["l"].append(float(l)); a["c"].append(float(c)); a["v"].append(float(v))

    def _add(self, k, ts, o, h, l, c, v):
        if ts.hour == 0 and ts.minute == 0:
            ts = ts - pd.Timedelta(seconds=1)
        dt = np.datetime64(ts.date(), "D")
        a = self.data[k]
        if a["dates"] and a["dates"][-1] >= dt:
            return
        a["dates"].append(dt); a["o"].append(float(o)); a["h"].append(float(h)); a["l"].append(float(l)); a["c"].append(float(c)); a["v"].append(float(v))

    def on_data(self, slice):
        for sym, bar in slice.bars.items():
            k = sym.value + "|" + str(sym.id)
            if k in self.data:
                self._add(k, pd.Timestamp(bar.end_time), bar.open, bar.high, bar.low, bar.close, bar.volume)

    def _holdeq(self, S, insts):
        win = {"DISC": (np.datetime64("2005-01-01"), np.datetime64("2017-12-31")), "VAL": (np.datetime64("2018-01-01"), np.datetime64("2023-12-31")),
               "HOLD": (np.datetime64("2024-01-01"), np.datetime64("2026-08-31"))}
        res, info, _ = run_universe(insts, self.cfgs, win, aux=self._aux())
        for wn in ("DISC", "VAL", "HOLD"):
            m = res.get(wn)
            if m is None:
                continue
            w = info[wn]
            S(f"H {wn}", f"rec {encode_txt(m, 0)} (s,s2,n,py,ar,dd,a) | {w[0]}..{w[1]} days {w[2]} BH_S {w[5]}")
        sha = hashlib.sha1(json.dumps(FROZEN, sort_keys=True).encode()).hexdigest()[:12]
        S("M batch", f"{BATCH} {ENGINE} HOLDEQ cand {len(FROZEN)} sha {sha} expect {CFG_SHA}")
        S("M time", f"total {round(time.time() - self.t0, 1)}s prefill {self.prefill_n} completed {self.gap_fixed} stocks {len(self.data)} usable {len(insts)}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])

    def _validate(self, S, insts):
        from sw_run import run_validate
        groups = {}
        for j, c in enumerate(self.cfgs):
            groups.setdefault((c["h"], c["u"], c["dir"]), []).append(j)
        win = {"DISC": (np.datetime64("2005-01-01"), np.datetime64("2017-12-31")), "VAL": (np.datetime64("2018-01-01"), np.datetime64("2023-12-31"))}
        out, gout, info = run_validate(insts, self.cfgs, self.cand, groups, win, aux=self._aux())
        f = lambda x, n=2: "NA" if (x is None or not np.isfinite(x)) else f"{x:.{n}f}"
        recs = []
        for i, k in enumerate(self.cand):
            r = out.get(k)
            if r is None:
                recs.append(f"{i}:NA"); continue
            recs.append(f"{i}:" + ",".join([f(r['s1.0']), f(r['s1.5']), f(r['s2.0']), f(r['s3.0']), f"{r['pyV']}/{r['nyV']}", str(int(r['nV'])),
                        f(r['aV']), f(r['sD']), f(r['skew']), f(r['kurt'], 1), f(r['p'], 4), f(r['maxshare']), f(r['s_exbest'])]))
        for i, c in enumerate(pack(recs, 198)[:30]):
            S(f"V{i:02d}", c)
        grs = [f"{k[0]}{k[1]}{'+' if k[2] > 0 else '-'}:{f(v['pbo'], 3)},{v['nc']},{f(v['med'])},{v['neff']},{v['K']}" for k, v in gout.items()]
        for i, c in enumerate(pack(grs, 198)[:10]):
            S(f"W{i:02d}", c)
        sha = hashlib.sha1(json.dumps(FROZEN, sort_keys=True).encode()).hexdigest()[:12]
        v = info.get("VAL") or ("-",) * 6
        S("M batch", f"{BATCH} {ENGINE} VALIDATE cand {len(FROZEN)} grid {len(self.cfgs)} sha {sha} expect {CFG_SHA}")
        S("M time", f"total {round(time.time() - self.t0, 1)}s prefill {self.prefill_n} completed {self.gap_fixed}")
        S("M u EQ", f"stocks seen {len(self.data)} usable {len(insts)} | VAL {v[0]}..{v[1]} days {v[2]} ann {v[3]} BH_S {v[5]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])

    def _emit_yrs(self, S, res, mats, end):
        from sw_run import year_table, year_summary, LAST_EX
        rows_all = year_table(mats[0], mats[1], LAST_EX["EX"], mats[3], mats[2], np.datetime64("2005-01-01"), end)
        recs, det = [], []
        for i, rows in enumerate(rows_all):
            if res.get("DISC") is None:
                recs.append(f"{i}:NA"); continue
            recs.append(f"{i}:" + encode_txt(res["DISC"], i).split(",")[0] + "," + str(int(round(res["DISC"]["py"][i] * 100))) + "|" + year_summary(rows))
            if i in DETAIL:
                det.append(f"{i}:" + " ".join(f"{y % 100:02d}:{int(round(r * 1e4))}:{e}:{e1}:{e6}" for y, r, e, e1, e6, n in rows))
        ch = pack(recs, 198) + ["#"] + pack(det, 198)
        for i, c in enumerate(ch[:42]):
            S(f"Y{i:02d}", c)
        sha = hashlib.sha1(json.dumps(FROZEN, sort_keys=True).encode()).hexdigest()[:12]
        S("M batch", f"{BATCH} {ENGINE} YRS n {len(self.cfgs)} detail {len(DETAIL)} sha {sha} expect {CFG_SHA} chunks {len(ch)}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        try:
            t_load = round(time.time() - self.t0, 1)
            self._complete_history()
            insts = []
            end = np.datetime64("2017-12-31") if MODE in ("SCREEN", "YRS") else np.datetime64("2026-08-31") if MODE == "HOLDEQ" else np.datetime64("2023-12-31")
            for k, a in self.data.items():
                if len(a["dates"]) < 300:
                    continue
                arr = {kk: np.array(v, dtype="datetime64[D]" if kk == "dates" else float) for kk, v in a.items()}
                ok = np.isfinite(arr["c"]) & (arr["c"] > 0) & (arr["o"] > 0)
                arr = {kk: v[ok] for kk, v in arr.items()}
                arr["h"] = np.maximum.reduce([arr["h"], arr["o"], arr["c"]]); arr["l"] = np.minimum.reduce([arr["l"], arr["o"], arr["c"]])
                d = prep({"cls": "EQ", "t": k, **arr})
                mem = np.zeros(len(d["dates"]), dtype=bool)
                for s0, s1 in self.member.get(k, []):
                    a0 = np.datetime64(s0, "D"); a1 = np.datetime64(s1, "D") if s1 else end
                    mem |= (d["dates"] >= a0) & (d["dates"] <= a1)
                d["w"] = np.where(mem, d["w"], np.nan)          # entries only while a universe member
                insts.append(d)
            if MODE == "VALIDATE":
                return self._validate(S, insts)
            if MODE == "HOLDEQ":
                return self._holdeq(S, insts)
            res, info, mats = run_universe(insts, self.cfgs, {"DISC": (np.datetime64("2005-01-01"), end)}, aux=self._aux())
            if MODE == "YRS":
                return self._emit_yrs(S, res, mats, end)
            recs = []
            for i in range(len(self.cfgs)):
                recs.append(encode_txt(res["DISC"], i) if res.get("DISC") else "NA,NA,NA,NA,NA,NA,NA")
            ch = pack(recs, 198)
            for i, c in enumerate(ch[:44]):
                S(f"Z{i:02d}", c)
            sha = hashlib.sha1(json.dumps(self.cfgs, sort_keys=True).encode()).hexdigest()[:12]
            w = info.get("DISC") or ("-",) * 6
            S("M batch", f"{BATCH} {ENGINE} EQSCREEN cfg {LO}:{HI} n {len(self.cfgs)} sha {sha} expect {CFG_SHA} chunks {len(ch)} recs {len(recs)}")
            S("M time", f"total {round(time.time() - self.t0, 1)}s collect {t_load}s engine {info.get('sec')}s prefill {self.prefill_n} completed {self.gap_fixed}")
            S("M u EQ", f"stocks seen {len(self.data)} usable {len(insts)} topN {TOPN} fund {len(self.fund)} {self._fcov()} | DISC {w[0]}..{w[1]} days {w[2]} ann {w[3]} BH_S {w[5]}")
        except Exception as e:
            import traceback
            self.err.append(f"END {type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-150:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
