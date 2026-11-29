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

BATCH = "B012_p1"
LO, HI = 12837, 12953
CFG_SHA = "7c2fe837b5d2"
ENGINE = "SWE-1.1"
TOPN = 500


class SwingEq(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2005, 1, 1)
        self.set_end_date(2017, 12, 31)
        self.set_cash(100000)
        self.t0 = time.time()
        self.cfgs = configs()[LO:HI]
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self.select)
        self.last_month = None
        self.data = {}          # symbol str -> dict of lists
        self.member = {}        # symbol str -> list of [start, end] dates
        self.prefill_n = 0
        self.err = []

    def select(self, fundamental):
        m = (self.time.year, self.time.month)
        if m == self.last_month:
            return Universe.UNCHANGED
        self.last_month = m
        f = [x for x in fundamental if x.has_fundamental_data and x.price >= 5 and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        return [x.symbol for x in f[:TOPN]]

    def on_securities_changed(self, changes):
        d = self.time.date()
        for sec in changes.added_securities:
            k = sec.symbol.value + "|" + str(sec.symbol.id)
            self.member.setdefault(k, []).append([d, None])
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

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        try:
            t_load = round(time.time() - self.t0, 1)
            insts = []
            end = np.datetime64("2017-12-31")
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
            res, info, _ = run_universe(insts, self.cfgs, {"DISC": (np.datetime64("2005-01-01"), end)})
            recs = []
            for i in range(len(self.cfgs)):
                recs.append(encode_txt(res["DISC"], i) if res.get("DISC") else "NA,NA,NA,NA,NA,NA,NA")
            ch = pack(recs, 198)
            for i, c in enumerate(ch[:44]):
                S(f"Z{i:02d}", c)
            sha = hashlib.sha1(json.dumps(self.cfgs, sort_keys=True).encode()).hexdigest()[:12]
            w = info.get("DISC") or ("-",) * 6
            S("M batch", f"{BATCH} {ENGINE} EQSCREEN cfg {LO}:{HI} n {len(self.cfgs)} sha {sha} expect {CFG_SHA} chunks {len(ch)} recs {len(recs)}")
            S("M time", f"total {round(time.time() - self.t0, 1)}s collect {t_load}s engine {info.get('sec')}s prefill {self.prefill_n}")
            S("M u EQ", f"stocks seen {len(self.data)} usable {len(insts)} topN {TOPN} | DISC {w[0]}..{w[1]} days {w[2]} ann {w[3]} BH_S {w[5]}")
        except Exception as e:
            import traceback
            self.err.append(f"END {type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-150:]}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])
