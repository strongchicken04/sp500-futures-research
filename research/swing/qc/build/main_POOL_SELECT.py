# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
import time, json, hashlib
from datetime import datetime, timedelta
# endregion
#
# SWING batch engine SWE-1 (research/swing). One backtest = one batch of pre-registered configurations.
# Loads daily data in QC, evaluates configurations in memory and emits ONLY aggregate metrics per configuration
# (portfolio-level, per window) via runtime statistics. No security-level data, signals or trades leave QC.
# Holdout discipline: SCREEN mode loads history only up to the end of the discovery window, so validation and holdout
# data are never loaded.
from sw_lib import encode_txt, pack
from sw_run import prep, run_universe, lookahead_suite
from grids import configs

BATCH = "POOL_SELECT"          # replaced by tools/make_batch.py
LO, HI = 0, 0                # config slice [LO, HI) of grids.configs(HYPS)
HYPS = None
CFG_SHA = "49e7409f3a4f"
MODE = "SELECT"
NEFF_U = None                # NEFF mode: restrict to these universes (list) to keep a run short
FROZEN = [{"h": "H024", "u": "CRY", "dir": 1, "k": 21, "H": 14}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H037", "k": 3, "H": 10, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H025", "k": 10, "H": 20, "st": 2}, {"h": "R042", "u": "CRY", "dir": 1, "n": 10, "H": 2}, {"h": "H059", "u": "CRY", "dir": 1, "n": 3, "H": 5, "mode": "cont"}, {"h": "R043", "u": "CRY", "dir": 1, "H": 3}, {"h": "H004", "u": "CRY", "dir": 1, "a": 20, "H": 10}, {"h": "H006", "u": "CRY", "dir": 1, "n": 20, "c": 8, "H": 5}, {"h": "H003", "u": "CRY", "dir": 1, "n": 20, "m": 5}, {"h": "H064", "u": "CRY", "dir": 1, "k": 3, "q": 0.75, "H": 5}, {"h": "H066", "u": "CRY", "dir": 1, "hs": [10, 60, 250]}, {"h": "H001", "u": "CRY", "dir": 1, "k": 20}, {"h": "H069", "u": "CRY", "dir": 1, "H": 10}, {"h": "H052", "u": "CRY", "dir": 1, "n": 20, "e": 0.4}, {"h": "H028", "u": "CRY", "dir": 1, "k": 1.5, "H": 3}, {"h": "H040", "u": "ETF", "dir": 1, "n": 20, "t": 10, "H": 10}, {"h": "H010", "u": "ETF", "dir": 1, "n": 5, "s": 1, "H": 10}, {"h": "H027", "u": "ETF", "dir": 1, "k": 250, "tv": 10, "lb": 20}, {"h": "H003", "u": "ETF", "dir": 1, "n": 100, "m": 5}, {"h": "H048", "u": "ETF", "dir": 1, "k": 1, "H": 10}, {"h": "H063", "u": "ETF", "dir": 1, "k": 5, "H": 5}, {"h": "H014", "u": "ETF", "dir": 1, "n": 20, "m": 20}, {"h": "H018", "u": "ETF", "dir": 1, "n": 50, "k": 1.5}, {"h": "H023", "u": "ETF", "dir": 1, "k": 250, "s": 0, "top": 5}, {"h": "H045", "u": "ETF", "dir": 1, "k1": 2, "k2": 4}]                  # VALIDATE mode: frozen candidate configs (registry/frozen/<F>.json), injected
ENGINE = "SWE-1.1"

ETF = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "GLD", "SLV", "USO", "UNG",
       "TLT", "IEF", "SHY", "HYG", "LQD", "EEM", "EFA", "FXI"]
FUT = [("ES", Futures.Indices.SP_500_E_MINI), ("NQ", Futures.Indices.NASDAQ_100_E_MINI), ("YM", Futures.Indices.DOW_30_E_MINI),
       ("RTY", Futures.Indices.RUSSELL_2000_E_MINI), ("GC", Futures.Metals.GOLD), ("SI", Futures.Metals.SILVER), ("HG", Futures.Metals.COPPER),
       ("CL", Futures.Energies.CRUDE_OIL_WTI), ("NG", Futures.Energies.NATURAL_GAS), ("ZN", Futures.Financials.Y_10_TREASURY_NOTE),
       ("ZB", Futures.Financials.Y_30_TREASURY_BOND), ("6E", Futures.Currencies.EUR), ("6J", Futures.Currencies.JPY),
       ("ZC", Futures.Grains.CORN), ("ZS", Futures.Grains.SOYBEANS), ("ZW", Futures.Grains.WHEAT)]
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "EURJPY", "EURGBP"]
CRY = ["BTCUSD", "ETHUSD", "SOLUSD"]
PERP = ["BTCUSDT", "ETHUSDT"]
D = np.datetime64
WIN = {"SCREEN": {"FUT": {"DISC": (D("1998-01-01"), D("2017-12-31"))}, "ETF": {"DISC": (D("1998-01-01"), D("2017-12-31"))},
                  "FX": {"DISC": (D("1998-01-01"), D("2017-12-31"))}, "CRY": {"DISC": (D("2015-01-01"), D("2020-12-31"))},
                  "PERP": {"DISC": (D("2019-10-01"), D("2021-12-31"))}},
       "VALIDATE": {u: {"DISC": (D("1998-01-01"), D("2017-12-31")), "VAL": (D("2018-01-01"), D("2023-12-31"))} for u in ("FUT", "ETF", "FX")}}
WIN["VALIDATE"]["CRY"] = {"DISC": (D("2015-01-01"), D("2020-12-31")), "VAL": (D("2021-01-01"), D("2023-12-31"))}
WIN["VALIDATE"]["PERP"] = {"DISC": (D("2019-10-01"), D("2021-12-31")), "VAL": (D("2022-01-01"), D("2023-12-31"))}
HOLD_END = D("2026-08-31")
ENDS_P = {u: datetime(2026, 9, 1) for u in ("FUT", "ETF", "FX", "CRY", "PERP")}   # PORTFOLIO only: first holdout load
ENDS = {"PORTFOLIO": ENDS_P, "SCREEN": {"FUT": datetime(2018, 1, 1), "ETF": datetime(2018, 1, 1), "FX": datetime(2018, 1, 1), "CRY": datetime(2021, 1, 1),
                   "PERP": datetime(2022, 1, 1)},
        "VALIDATE": {u: datetime(2024, 1, 1) for u in ("FUT", "ETF", "FX", "CRY", "PERP")}}     # holdout never loaded


class SwingBatch(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2026, 7, 1)
        self.set_end_date(2026, 8, 27)
        self.set_cash(100000)
        _pool = FROZEN if MODE in ("VALIDATE", "SELECT", "PORTFOLIO") else configs(HYPS)[LO:HI]
        self.hourly = any(c["h"] in ("R042", "R043", "R058") for c in _pool)
        if self.hourly:
            self.set_time_zone(TimeZones.UTC)          # hourly runs: all timestamps in UTC (sw_hr cut-offs)
        self.add_equity("SPY", Resolution.DAILY)
        if MODE in ("SELECT", "PORTFOLIO"):
            self.cfgs = list(FROZEN)
        elif MODE == "NEFF":
            self.cfgs = [c for c in configs() if NEFF_U is None or c["u"] in NEFF_U]
        elif MODE == "VALIDATE":
            keys = set((c["h"], c.get("base"), c["u"], c["dir"]) for c in FROZEN)
            self.cfgs = [c for c in configs() if (c["h"], c.get("base"), c["u"], c["dir"]) in keys]
            self.cand = [self.cfgs.index(c) for c in FROZEN]
        else:
            self.cfgs = configs(HYPS)[LO:HI]
        self.need = sorted(set(c["u"] for c in self.cfgs))
        self.load_set = sorted(set(self.need) | ({"FUT"} if any(c["h"] == "H050" for c in self.cfgs) else set()))
        self.syms = {"FUT": [], "ETF": [], "FX": [], "CRY": [], "PERP": []}
        if "FUT" in self.load_set:
            for t, f in FUT:
                self.syms["FUT"].append((t, self.add_future(f, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO,
                                                            data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0).symbol))
        if "ETF" in self.need:
            for t in ETF:
                self.syms["ETF"].append((t, self.add_equity(t, Resolution.DAILY).symbol))
        if "FX" in self.need:
            for t in FX:
                self.syms["FX"].append((t, self.add_forex(t, Resolution.DAILY, Market.OANDA).symbol))
        if "CRY" in self.need:
            for t in CRY:
                self.syms["CRY"].append((t, self.add_crypto(t, Resolution.DAILY, Market.COINBASE).symbol))
        if "PERP" in self.load_set:
            for t in PERP:
                self.syms["PERP"].append((t, self.add_crypto_future(t, Resolution.DAILY, Market.BINANCE).symbol))
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol if "ETF" in self.need else None
        self.data = {}
        self.aux = {}
        self.queue = list(self.need) if MODE not in ("SELECT", "PORTFOLIO") else []
        self.res = {}
        self.meta = {}
        self.err = []
        self.t0 = time.time()
        self.loaded = False
        self.shift = None

    # ---------------------------------------------------------------- data
    def _frame(self, s, end):
        df = self.history(s, datetime(1998, 1, 1), end, Resolution.DAILY)
        if df is None or len(df) == 0:
            return None
        df = df.reset_index()
        tcol = "time" if "time" in df.columns else df.columns[1]
        df = df.rename(columns={tcol: "time"})
        df = df.sort_values("time").drop_duplicates("time", keep="last")
        return df

    def _dates(self, times, conv):
        t = pd.to_datetime(times)
        mid = (t.dt.hour == 0) & (t.dt.minute == 0)
        if conv == "end":            # bar stamped with its end time (next midnight) -> trading date = previous day
            t = t.where(~mid, t - pd.Timedelta(seconds=1))
        return t.dt.normalize().values.astype("datetime64[D]")

    def _load(self):
        ends = ENDS["SCREEN" if MODE == "NEFF" else "VALIDATE" if MODE == "SELECT" else MODE]
        # date convention from SPY: choose the variant with no weekend dates
        spy = self._frame(self.syms["ETF"][0][1] if self.syms["ETF"] else self.securities["SPY"].symbol, ends["ETF"])
        wk = {}
        for conv in ("end", "start"):
            dd = pd.DatetimeIndex(self._dates(spy["time"], conv))
            wk[conv] = int((dd.dayofweek >= 5).sum())
        self.shift = "end" if wk["end"] <= wk["start"] else "start"
        self.meta["conv"] = f"{self.shift} wkend(end)={wk['end']} wkend(start)={wk['start']}"
        for u in self.load_set:
            insts = []
            for t, s in self.syms[u]:
                try:
                    df = self._frame(s, ends[u])
                except Exception as e:
                    self.err.append(f"{u}:{t}:{type(e).__name__}")
                    continue
                if df is None or len(df) < 300:
                    continue
                dates = self._dates(df["time"], self.shift)
                o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
                v = df["volume"].values.astype(float) if "volume" in df.columns else np.zeros(len(df))
                ok = np.isfinite(o) & np.isfinite(h) & np.isfinite(l) & np.isfinite(c) & (c > 0) & (o > 0) & (h > 0) & (l > 0)
                bad_hl = int(((h < np.maximum(o, c) - 1e-9) | (l > np.minimum(o, c) + 1e-9))[ok].sum())
                o, h, l, c, v, dates = o[ok], h[ok], l[ok], c[ok], np.nan_to_num(v[ok]), dates[ok]
                h = np.maximum.reduce([h, o, c]); l = np.minimum.reduce([l, o, c])
                keep = np.r_[True, dates[1:] != dates[:-1]]
                inst = {"cls": u, "t": t, "dates": dates[keep], "o": o[keep], "h": h[keep], "l": l[keep], "c": c[keep], "v": v[keep]}
                if u == "PERP":
                    inst["fund"] = self._funding(s, inst["dates"], ends[u])
                if self.hourly and u in ("FUT", "FX", "CRY"):
                    hb = self._hourly(s, ends[u], datetime(2015, 1, 1) if u == "CRY" else datetime(2010, 1, 1))
                    if hb is not None:
                        inst["hb"] = hb
                insts.append(prep(inst))
                if bad_hl:
                    self.meta.setdefault("hlfix", []).append(f"{t}:{bad_hl}")
            self.data[u] = insts
            for x in insts:
                self.aux[x["t"]] = (x["dates"], x["c"])
        if self.vix is not None:
            vf = self._frame(self.vix, ends["ETF"])
            if vf is not None:
                vd = self._dates(vf["time"], self.shift)
                vc = vf["close"].values.astype(float)
                ok = np.isfinite(vc) & (vc > 0)
                self.aux["VIX"] = (vd[ok], vc[ok])
        self.meta["load_s"] = round(time.time() - self.t0, 1)
        self.loaded = True

    def _hourly(self, s, end, start):
        """hourly bars with START times (UTC); aggregates only ever leave QC"""
        try:
            df = self.history(s, start, end, Resolution.HOUR)
            if df is None or len(df) == 0:
                return None
            df = df.reset_index()
            tcol = "time" if "time" in df.columns else df.columns[1]
            df = df.sort_values(tcol).drop_duplicates(tcol, keep="last")
            t = (pd.to_datetime(df[tcol]).values.astype("datetime64[h]") - np.timedelta64(1, "h"))
            o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
            ok = np.isfinite(o) & np.isfinite(c) & (c > 0) & (o > 0) & np.isfinite(h) & np.isfinite(l)
            h = np.maximum.reduce([h, o, c]); l = np.minimum.reduce([l, o, c])
            self.meta["hb_n"] = self.meta.get("hb_n", 0) + int(ok.sum())
            return {"t": t[ok], "o": o[ok], "h": h[ok], "l": l[ok], "c": c[ok]}
        except Exception as e:
            self.err.append(f"hourly {type(e).__name__}:{str(e)[:50]}")
            return None

    def _funding(self, s, dates, end):
        """daily sum of perpetual funding rates (QC MarginInterestRate), aligned to bar dates; 0 where missing"""
        out = np.zeros(len(dates))
        try:
            fdf = self.history(MarginInterestRate, s, datetime(2019, 1, 1), end)
            if fdf is None or len(fdf) == 0:
                self.err.append(f"no funding {s.value}")
                return out
            fdf = fdf.reset_index()
            tcol = "time" if "time" in fdf.columns else fdf.columns[1]
            vcol = [c for c in fdf.columns if "rate" in str(c).lower()]
            vcol = vcol[0] if vcol else [c for c in fdf.columns if c not in (tcol, "symbol")][-1]
            ft = pd.to_datetime(fdf[tcol]).dt.normalize().values.astype("datetime64[D]")
            fv = pd.to_numeric(fdf[vcol], errors="coerce").fillna(0).values
            ser = pd.Series(fv).groupby(ft).sum()
            idx = np.searchsorted(ser.index.values.astype("datetime64[D]"), dates)
            hit = (idx < len(ser)) & (ser.index.values.astype("datetime64[D]")[np.clip(idx, 0, len(ser) - 1)] == dates)
            out[hit] = ser.values[idx[hit]]
            self.meta["fund " + s.value[:7]] = f"n {len(fdf)} days {int(hit.sum())} mean/day {out[hit].mean():.6f} col {vcol}"
        except Exception as e:
            self.err.append(f"funding {type(e).__name__}:{str(e)[:60]}")
        return out

    # ---------------------------------------------------------------- processing, one universe per data step
    def on_data(self, slice):
        try:
            if not self.loaded:
                self._load()
                return
            if self.queue:
                self._process(self.queue.pop(0))
        except Exception as e:
            import traceback
            self.err.append(f"{type(e).__name__}:{str(e)[:80]}:{traceback.format_exc()[-300:]}")

    def _process(self, u):
        if MODE == "VALIDATE":
            return self._validate(u)
        if MODE == "NEFF":
            return self._neff(u)
        cf = [c for c in self.cfgs if c["u"] == u]
        insts = self.data.get(u, [])
        if not insts:
            self.err.append(f"no data {u}")
            return
        res, info, _ = run_universe(insts, cf, WIN[MODE][u], aux=self.aux)
        self.res[u] = (cf, res)
        la = lookahead_suite(insts, cf, self.aux)
        w = info.get("DISC") or ("-",) * 6
        self.meta[f"u {u}"] = (f"n_inst {len(insts)} K {info['K']} {info['sec']}s | DISC {w[0]}..{w[1]} days {w[2]} ann {w[3]} "
                               f"BH_S {w[5]} | lookahead tests {len(la)} violations {sum(1 for v in la.values() if v > 0)} untestable {sum(1 for v in la.values() if v < 0)}")

    def _validate(self, u):
        from sw_run import run_validate
        ii = [k for k, c in enumerate(self.cfgs) if c["u"] == u]
        cf = [self.cfgs[k] for k in ii]
        cand = [ii.index(k) for k in self.cand if self.cfgs[k]["u"] == u]
        groups = {}
        for j, c in enumerate(cf):
            groups.setdefault((c["h"] + ("/" + c["base"] if c.get("base") else ""), c["u"], c["dir"]), []).append(j)
        out, gout, info = run_validate(self.data[u], cf, cand, groups, WIN[MODE][u], aux=self.aux)
        self.vres = getattr(self, "vres", {})
        self.gres = getattr(self, "gres", {})
        for j, rec in out.items():
            self.vres[ii[j]] = rec
        self.gres.update(gout)
        v = info.get("VAL") or ("-",) * 6
        self.meta[f"u {u}"] = f"n_inst {len(self.data[u])} K {len(cf)} cand {len(cand)} | VAL {v[0]}..{v[1]} days {v[2]} ann {v[3]} BH_S {v[5]}"

    def _neff(self, u):
        from sw_val import eff_trials
        cf = [c for c in self.cfgs if c["u"] == u]
        res, info, (PG, PK, alld, ACT) = run_universe(self.data[u], cf, WIN["SCREEN"][u], aux=self.aux)
        a, z = WIN["SCREEN"][u]["DISC"]
        m = (alld >= a) & (alld <= z) & (ACT.max(axis=0) > 0)
        R = (PG - PK)[:, m]
        ok = np.isfinite(R).all(axis=1) & (R.std(axis=1) > 0)
        groups = {}
        for j, c in enumerate(cf):
            if ok[j]:
                groups.setdefault((c["h"], c["dir"]), []).append(j)
        self.gres = getattr(self, "gres", {})
        for (h, dr), ii in groups.items():
            self.gres[(h, u, dr)] = {"neff": eff_trials(R[ii]), "K": len(ii)}
        self.meta[f"u {u}"] = f"K {len(cf)} valid {int(ok.sum())} neff_all {eff_trials(R[ok])} neff_all_0.5 {eff_trials(R[ok], 0.5)} groups {len(groups)}"

    def _emit_port(self, S, sha):
        from sw_port import streams, prune, portfolio_report
        try:
            def wof(u):
                w = dict(WIN["VALIDATE"][u])
                if MODE == "PORTFOLIO":
                    w["HOLD"] = (D("2024-01-01"), HOLD_END)
                return w
            alld, NET, COST, LIVE = streams(self.cfgs, self.data, self.aux, wof)
            f = lambda x, n=2: "NA" if (x is None or not np.isfinite(x)) else f"{x:.{n}f}"
            if MODE == "SELECT":
                m = alld <= D("2023-12-31")
                kept = prune(list(range(len(self.cfgs))), NET, LIVE, m, 0.6, 12)
                S("K kept", ",".join(str(i) for i in kept))
                S("M batch", f"{BATCH} {ENGINE} SELECT pool {len(self.cfgs)} kept {len(kept)} sha {sha} expect {CFG_SHA}")
            else:
                wins = {"DISC": alld <= D("2017-12-31"), "VAL": (alld >= D("2018-01-01")) & (alld <= D("2023-12-31")),
                        "HOLD": (alld >= D("2024-01-01")) & (alld <= HOLD_END)}
                rep = portfolio_report(alld, NET, COST, LIVE, wins)
                S("P w", "w1 " + ",".join(f(x, 3) for x in rep["w1"]) + " | w2 " + ",".join(f(x, 3) for x in rep["w2"]))
                for wn in ("DISC", "VAL", "HOLD"):
                    r = rep.get(wn)
                    if not r:
                        continue
                    for tag in ("P1", "P2"):
                        a, b_ = r[f"{tag}x1"], r[f"{tag}x2"]
                        S(f"P {wn} {tag}", f"S {f(a['s'])} S2x {f(b_['s'])} cagr {f(a['cagr'], 3)} vol {f(a['vol'], 3)} maxdd {f(a['dd'], 3)} "
                                           f"worstM {f(r[tag + '_worstm'], 3)} | abl " + ",".join(f(x) for x in r[tag + "_abl"]))
                    S(f"P {wn} div", f"corr avg {f(r['corr_avg'])} max {f(r['corr_max'])} ddoverlap {f(r['dd_overlap'])} divratio {f(r['div_ratio'])}")
                    S(f"P {wn} each", "S " + ",".join(f(x) for x in r["each"]) + " | 2x " + ",".join(f(x) for x in r["each2"]))
                S("M batch", f"{BATCH} {ENGINE} PORTFOLIO finalists {len(self.cfgs)} sha {sha} expect {CFG_SHA} days {len(alld)} last {str(alld[-1])}")
        except Exception as e:
            import traceback
            self.err.append(f"PORT {type(e).__name__}:{str(e)[:60]}:{traceback.format_exc()[-200:]}")
            S("M batch", f"{BATCH} {ENGINE} {MODE} FAILED sha {sha} expect {CFG_SHA}")
        S("M time", f"total {round(time.time() - self.t0, 1)}s load {self.meta.get('load_s')}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])

    def _emit_validate(self, S):
        f = lambda x, n=2: "NA" if (x is None or not np.isfinite(x)) else f"{x:.{n}f}"
        recs = []
        for k in self.cand:
            r = self.vres.get(k)
            if r is None:
                recs.append(f"{self.cand.index(k)}:NA")
                continue
            recs.append(f"{self.cand.index(k)}:" + ",".join([f(r['s1.0']), f(r['s1.5']), f(r['s2.0']), f(r['s3.0']), f"{r['pyV']}/{r['nyV']}",
                        str(int(r['nV'])), f(r['aV']), f(r['sD']), f(r['skew']), f(r['kurt'], 1), f(r['p'], 4), f(r['maxshare']), f(r['s_exbest'])]))
        ch = pack(recs, 198)
        for i, c in enumerate(ch[:30]):
            S(f"V{i:02d}", c)
        grs = [f"{k[0]}{k[1]}{'+' if k[2] > 0 else '-'}:{f(v['pbo'], 3)},{v['nc']},{f(v['med'])},{v['neff']},{v['K']}" for k, v in self.gres.items()]
        gch = pack(grs, 198)
        for i, c in enumerate(gch[:12]):
            S(f"W{i:02d}", c)
        return len(ch), len(gch)

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        try:
            if not self.loaded:
                self._load()
            while self.queue:
                self._process(self.queue.pop(0))
        except Exception as e:
            import traceback
            self.err.append(f"END {type(e).__name__}:{str(e)[:80]}:{traceback.format_exc()[-300:]}")
        sha = hashlib.sha1(json.dumps(self.cfgs if MODE not in ("VALIDATE", "SELECT", "PORTFOLIO") else FROZEN, sort_keys=True).encode()).hexdigest()[:12]
        if MODE in ("SELECT", "PORTFOLIO"):
            return self._emit_port(S, sha)
        if MODE == "NEFF":
            grs = [f"{k[0]}{k[1]}{'+' if k[2] > 0 else '-'}:{v['neff']}/{v['K']}" for k, v in self.gres.items()]
            ch = pack(grs, 198)
            for i, c in enumerate(ch[:40]):
                S(f"N{i:02d}", c)
            S("M batch", f"{BATCH} {ENGINE} NEFF configs {len(self.cfgs)} groups {len(grs)} chunks {len(ch)}")
            for k, v in self.meta.items():
                if k.startswith("u "):
                    S("M " + k, v[:200])
            if self.err:
                S("ERR", " ; ".join(self.err)[:200])
            return
        if MODE == "VALIDATE":
            nv, ng = self._emit_validate(S)
            S("M batch", f"{BATCH} {ENGINE} {MODE} cand {len(FROZEN)} grid {len(self.cfgs)} sha {sha} expect {CFG_SHA} vchunks {nv} gchunks {ng}")
            S("M time", f"total {round(time.time() - self.t0, 1)}s load {self.meta.get('load_s')}")
            for k, v in self.meta.items():
                if k.startswith("u "):
                    S("M " + k, v[:200])
            if self.err:
                S("ERR", " ; ".join(self.err)[:200])
            return
        recs = []
        for c in self.cfgs:
            cf, res = self.res.get(c["u"], (None, None))
            if res is None or res.get("DISC") is None:
                recs.append("NA,NA,NA,NA,NA,NA")
                continue
            recs.append(encode_txt(res["DISC"], cf.index(c)))
        chunks = pack(recs, maxlen=198)
        for i, ch in enumerate(chunks[:44]):
            S(f"Z{i:02d}", ch)
        S("M batch", f"{BATCH} {ENGINE} {MODE} cfg {LO}:{HI} n {len(self.cfgs)} sha {sha} expect {CFG_SHA} chunks {len(chunks)} recs {len(recs)}")
        S("M time", (f"total {round(time.time() - self.t0, 1)}s load {self.meta.get('load_s')} conv {self.meta.get('conv')} " +
                     " ".join(f"{k}: {v}" for k, v in self.meta.items() if k.startswith(("fund", "hb_n"))))[:200])
        for k, v in self.meta.items():
            if k.startswith("u "):
                S("M " + k, v[:200])
        if self.err or self.meta.get("hlfix"):
            S("ERR" if self.err else "M hlfix", (" ; ".join(self.err) + " hl " + ",".join(self.meta.get("hlfix", [])))[:200])
