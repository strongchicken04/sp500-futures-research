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

BATCH = "YRS2b"          # replaced by tools/make_batch.py
LO, HI = 0, 0                # config slice [LO, HI) of grids.configs(HYPS)
HYPS = None
CFG_SHA = "236e61961f8e"
MODE = "YRS"
NEFF_U = None                # NEFF mode: restrict to these universes (list) to keep a run short
FROZEN = [{"h": "H072", "u": "FX", "dir": -1, "base": "H018", "n": 50, "k": 1.5, "st": 3}, {"h": "H072", "u": "FX", "dir": 1, "base": "H067", "dd": 20, "H": 40, "st": 2}, {"h": "H004", "u": "FX", "dir": 1, "a": 20, "H": 40}, {"h": "H005", "u": "FX", "dir": -1, "k": 2, "x": 2, "H": 5}, {"h": "H061", "u": "FX", "dir": -1, "base": "H005", "k": 3, "x": 2, "H": 10, "st": 2}, {"h": "H072", "u": "FX", "dir": 1, "base": "H035", "n": 10, "H": 5, "st": 2}, {"h": "H072", "u": "FX", "dir": 1, "base": "H036", "H": 1, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H028", "k": 2.5, "H": 1, "st": 3}, {"h": "H072", "u": "FX", "dir": 1, "base": "H062", "p": 5, "n": 10, "H": 5, "st": 2}, {"h": "H072", "u": "FX", "dir": 1, "base": "H003", "n": 50, "m": 5, "st": 2}, {"h": "H061", "u": "FX", "dir": 1, "base": "H039", "w": 0.6, "n": 20, "H": 5, "st": 2}, {"h": "H072", "u": "FX", "dir": 1, "base": "H006", "n": 20, "c": 12, "H": 5, "st": 2}, {"h": "H061", "u": "FX", "dir": -1, "base": "H028", "k": 2.5, "H": 1, "st": 2}, {"h": "H061", "u": "FX", "dir": -1, "base": "H062", "p": 5, "n": 10, "H": 20, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H018", "n": 50, "k": 2, "st": 2}, {"h": "H061", "u": "FX", "dir": 1, "base": "H039", "w": 0.6, "n": 20, "H": 5, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H064", "k": 3, "q": 0.75, "H": 5, "st": 2}, {"h": "H071", "u": "FX", "dir": -1, "H": 5}, {"h": "H020", "u": "FX", "dir": 1, "H": 10, "tf": 1}, {"h": "H061", "u": "FX", "dir": 1, "base": "H059", "n": 5, "H": 3, "mode": "fade", "st": 2}, {"h": "H062", "u": "FX", "dir": -1, "p": 10, "n": 10, "H": 5}, {"h": "H072", "u": "FX", "dir": 1, "base": "H005", "k": 2, "x": 2, "H": 5, "st": 2}, {"h": "H072", "u": "FX", "dir": 1, "base": "H019", "n": 10, "H": 3, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H003", "n": 50, "m": 20, "st": 2}, {"h": "H062", "u": "FX", "dir": 1, "p": 5, "n": 5, "H": 20}, {"h": "H067", "u": "FX", "dir": -1, "dd": 20, "H": 40}, {"h": "H061", "u": "FX", "dir": 1, "base": "H006", "n": 20, "c": 12, "H": 10, "st": 2}, {"h": "H061", "u": "FX", "dir": -1, "base": "H019", "n": 10, "H": 10, "st": 3}, {"h": "H061", "u": "FX", "dir": 1, "base": "H013", "k": 3, "H": 3, "st": 3}, {"h": "H061", "u": "FX", "dir": 1, "base": "H059", "n": 3, "H": 5, "mode": "cont", "st": 3}, {"h": "H072", "u": "FX", "dir": 1, "base": "H037", "k": 5, "H": 20, "st": 2}, {"h": "H061", "u": "FX", "dir": -1, "base": "H005", "k": 3, "x": 1.5, "H": 5, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H064", "k": 5, "q": 0.65, "H": 3, "st": 2}, {"h": "H061", "u": "FX", "dir": 1, "base": "H003", "n": 100, "m": 5, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H039", "w": 0.6, "n": 20, "H": 3, "st": 2}, {"h": "H072", "u": "FX", "dir": -1, "base": "H008", "n": 20, "z": 1.5, "H": 10, "st": 3}, {"h": "H072", "u": "FX", "dir": -1, "base": "H067", "dd": 20, "H": 20, "st": 3}, {"h": "H072", "u": "FX", "dir": 1, "base": "H035", "n": 10, "H": 10, "st": 3}, {"h": "H061", "u": "FX", "dir": -1, "base": "H067", "dd": 10, "H": 10, "st": 3}, {"h": "H072", "u": "FX", "dir": -1, "base": "H014", "n": 100, "m": 10, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H064", "k": 3, "q": 0.75, "H": 3, "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H034", "v": 2, "n": 20, "H": 20, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H005", "k": 3, "x": 1, "H": 10, "st": 2}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H007", "p": 5, "t": 10, "H": 3, "st": 2}, {"h": "H062", "u": "CRY", "dir": 1, "p": 5, "n": 5, "H": 5}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H015", "p": 10, "n": 10, "H": 20, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H010", "n": 10, "s": 1, "H": 10, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H059", "n": 4, "H": 1, "mode": "fade", "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H006", "n": 10, "c": 6, "H": 20, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H031", "v": 3, "H": 3, "st": 2}, {"h": "H039", "u": "CRY", "dir": 1, "w": 0.6, "n": 20, "H": 3}, {"h": "H067", "u": "CRY", "dir": 1, "dd": 20, "H": 40}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H007", "p": 5, "t": 20, "H": 5, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H059", "n": 2, "H": 1, "mode": "cont", "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H007", "p": 3, "t": 5, "H": 3, "st": 3}, {"h": "H011", "u": "CRY", "dir": 1, "n": 3, "H": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H028", "k": 2.5, "H": 5, "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H015", "p": 10, "n": 20, "H": 10, "st": 2}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H013", "k": 1.5, "H": 5, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H010", "n": 20, "s": 2, "H": 10, "st": 2}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H064", "k": 5, "q": 0.65, "H": 3, "st": 2}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H005", "k": 2, "x": 1.5, "H": 5, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H057", "n": 3, "H": 5, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H018", "n": 20, "k": 3, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H016", "n": 7, "H": 3, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H011", "n": 4, "H": 5, "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H008", "n": 20, "z": 2, "H": 5, "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H018", "n": 20, "k": 3, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H056", "k": 2, "split": "lo", "H": 3, "st": 3}, {"h": "H014", "u": "CRY", "dir": 1, "n": 55, "m": 10}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H064", "k": 3, "q": 0.65, "H": 5, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H039", "w": 0.5, "n": 10, "H": 1, "st": 2}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H039", "w": 0.5, "n": 20, "H": 1, "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H010", "n": 20, "s": 2, "H": 5, "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H019", "n": 55, "H": 5, "st": 3}, {"h": "H018", "u": "CRY", "dir": 1, "n": 20, "k": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H059", "n": 3, "H": 5, "mode": "cont", "st": 3}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H025", "k": 40, "H": 20, "st": 3}, {"h": "H072", "u": "CRY", "dir": 1, "base": "H028", "k": 1.5, "H": 10, "st": 2}, {"h": "H061", "u": "CRY", "dir": 1, "base": "H037", "k": 5, "H": 10, "st": 3}, {"h": "H006", "u": "PERP", "dir": -1, "ver": "H081", "n": 10, "c": 8, "H": 10}, {"h": "H024", "u": "PERP", "dir": -1, "k": 14, "H": 7}, {"h": "H006", "u": "PERP", "dir": 1, "ver": "H081", "n": 20, "c": 8, "H": 10}, {"h": "H066", "u": "PERP", "dir": 1, "ver": "H081", "hs": [20, 120, 250]}, {"h": "H025", "u": "PERP", "dir": -1, "ver": "H081", "k": 20, "H": 10}, {"h": "H001", "u": "PERP", "dir": 1, "ver": "H081", "k": 120}, {"h": "H060", "u": "PERP", "dir": 1, "p": 90, "d": 3, "H": 10}, {"h": "H044", "u": "PERP", "dir": 1, "d": 5}, {"h": "H003", "u": "PERP", "dir": -1, "ver": "H081", "n": 100, "m": 20}, {"h": "H003", "u": "PERP", "dir": 1, "ver": "H081", "n": 50, "m": 20}, {"h": "H004", "u": "PERP", "dir": -1, "ver": "H081", "a": 25, "H": 10}, {"h": "H060", "u": "PERP", "dir": -1, "p": 95, "d": 1, "H": 1}, {"h": "H004", "u": "PERP", "dir": -1, "ver": "H081", "a": 20, "H": 20}, {"h": "H044", "u": "PERP", "dir": 1, "d": 6}, {"h": "H060", "u": "PERP", "dir": -1, "p": 90, "d": 1, "H": 10}, {"h": "H006", "u": "PERP", "dir": 1, "ver": "H081", "n": 20, "c": 6, "H": 10}, {"h": "H066", "u": "PERP", "dir": -1, "ver": "H081", "hs": [10, 60, 250]}, {"h": "H001", "u": "PERP", "dir": -1, "ver": "H081", "k": 60}, {"h": "H004", "u": "PERP", "dir": -1, "ver": "H081", "a": 30, "H": 40}, {"h": "H003", "u": "PERP", "dir": 1, "ver": "H081", "n": 20, "m": 20}, {"h": "H006", "u": "PERP", "dir": 1, "ver": "H081", "n": 20, "c": 6, "H": 5}, {"h": "H001", "u": "PERP", "dir": -1, "ver": "H081", "k": 120}, {"h": "H003", "u": "PERP", "dir": -1, "ver": "H081", "n": 50, "m": 5}, {"h": "H003", "u": "PERP", "dir": 1, "ver": "H081", "n": 200, "m": 5}, {"h": "H060", "u": "PERP", "dir": -1, "p": 95, "d": 3, "H": 5}, {"h": "H004", "u": "PERP", "dir": 1, "ver": "H081", "a": 20, "H": 20}, {"h": "H004", "u": "PERP", "dir": 1, "ver": "H081", "a": 25, "H": 10}, {"h": "H006", "u": "PERP", "dir": -1, "ver": "H081", "n": 20, "c": 6, "H": 10}, {"h": "H060", "u": "PERP", "dir": -1, "p": 90, "d": 1, "H": 3}, {"h": "H001", "u": "PERP", "dir": -1, "ver": "H081", "k": 250}, {"h": "H006", "u": "PERP", "dir": 1, "ver": "H081", "n": 10, "c": 6, "H": 10}, {"h": "H044", "u": "PERP", "dir": 1, "d": 3}, {"h": "H003", "u": "PERP", "dir": 1, "ver": "H081", "n": 100, "m": 5}, {"h": "H044", "u": "PERP", "dir": -1, "d": 1}, {"h": "H060", "u": "PERP", "dir": -1, "p": 90, "d": 3, "H": 1}, {"h": "H004", "u": "PERP", "dir": -1, "ver": "H081", "a": 20, "H": 40}, {"h": "H024", "u": "PERP", "dir": -1, "k": 28, "H": 7}, {"h": "H024", "u": "PERP", "dir": 1, "k": 28, "H": 7}, {"h": "H006", "u": "PERP", "dir": -1, "ver": "H081", "n": 20, "c": 12, "H": 20}, {"h": "H060", "u": "PERP", "dir": 1, "p": 95, "d": 1, "H": 5}]                  # VALIDATE mode: frozen candidate configs (registry/frozen/<F>.json), injected
ENGINE = "SWE-1.2"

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
M15_FUT = [("ES", Futures.Indices.SP_500_E_MINI), ("NQ", Futures.Indices.NASDAQ_100_E_MINI), ("GC", Futures.Metals.GOLD),
           ("CL", Futures.Energies.CRUDE_OIL_WTI), ("ZN", Futures.Financials.Y_10_TREASURY_NOTE)]
M15_ETF = ["SPY", "QQQ", "IWM"]
D = np.datetime64
WIN = {"SCREEN": {"FUT": {"DISC": (D("1998-01-01"), D("2017-12-31"))}, "ETF": {"DISC": (D("1998-01-01"), D("2017-12-31"))},
                  "FX": {"DISC": (D("1998-01-01"), D("2017-12-31"))}, "CRY": {"DISC": (D("2015-01-01"), D("2020-12-31"))},
                  "PERP": {"DISC": (D("2019-10-01"), D("2021-12-31"))}, "M15": {"DISC": (D("2010-01-01"), D("2017-12-31"))}},
       "VALIDATE": {u: {"DISC": (D("1998-01-01"), D("2017-12-31")), "VAL": (D("2018-01-01"), D("2023-12-31"))} for u in ("FUT", "ETF", "FX")}}
WIN["VALIDATE"]["CRY"] = {"DISC": (D("2015-01-01"), D("2020-12-31")), "VAL": (D("2021-01-01"), D("2023-12-31"))}
WIN["VALIDATE"]["M15"] = {"DISC": (D("2010-01-01"), D("2017-12-31")), "VAL": (D("2018-01-01"), D("2023-12-31"))}
WIN["PYA"] = WIN["SCREEN"]
WIN["YRS"] = WIN["SCREEN"]   # AP-1c audit: per-year tables of explicit configs on DISC
DETAIL = []                  # YRS: indices into FROZEN that get full per-year output (others: summary only)   # AP-1c re-evaluation of explicit configs on DISC (same windows / data ends as SCREEN)
WIN["VALIDATE"]["PERP"] = {"DISC": (D("2019-10-01"), D("2021-12-31")), "VAL": (D("2022-01-01"), D("2023-12-31"))}
HOLD_END = D("2026-08-31")
ENDS_P = {u: datetime(2026, 9, 1) for u in ("FUT", "ETF", "FX", "CRY", "PERP")}   # PORTFOLIO only: first holdout load
ENDS = {"PORTFOLIO": ENDS_P, "SCREEN": {"FUT": datetime(2018, 1, 1), "ETF": datetime(2018, 1, 1), "FX": datetime(2018, 1, 1), "CRY": datetime(2021, 1, 1),
                   "PERP": datetime(2022, 1, 1), "M15": datetime(2018, 1, 1)},
        "VALIDATE": {u: datetime(2024, 1, 1) for u in ("FUT", "ETF", "FX", "CRY", "PERP", "M15")}}     # holdout never loaded


class SwingBatch(QCAlgorithm):

    def initialize(self):
        if MODE == "PORTFOLIO":
            self.set_start_date(2026, 8, 24)        # history() cannot return data after the algorithm's current time
        else:
            self.set_start_date(2026, 7, 1)
        self.set_end_date(2026, 8, 27)
        self.set_cash(100000)
        _pool = FROZEN if MODE in ("VALIDATE", "SELECT", "PORTFOLIO", "PYA", "YRS") else configs(HYPS)[LO:HI]
        self.hourly = any(c["h"] in ("R042", "R043", "R058") for c in _pool)
        if self.hourly:
            self.set_time_zone(TimeZones.UTC)          # hourly runs: all timestamps in UTC (sw_hr cut-offs)
        self.add_equity("SPY", Resolution.DAILY)
        if MODE in ("SELECT", "PORTFOLIO", "PYA", "YRS"):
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
        self.syms = {"FUT": [], "ETF": [], "FX": [], "CRY": [], "PERP": [], "M15": []}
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
        if "M15" in self.load_set:
            for t, fu in M15_FUT:
                self.syms["M15"].append((t, self.add_future(fu, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO,
                                                            data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0).symbol))
            for t in M15_ETF:
                self.syms["M15"].append((t, self.add_equity(t, Resolution.DAILY).symbol))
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
        ends = ENDS["SCREEN" if MODE in ("NEFF", "PYA", "YRS") else "VALIDATE" if MODE == "SELECT" else MODE]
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
                icls = ("FUT" if t in dict(M15_FUT) else "ETF") if u == "M15" else u
                inst = {"cls": icls, "t": t, "dates": dates[keep], "o": o[keep], "h": h[keep], "l": l[keep], "c": c[keep], "v": v[keep]}
                if u == "PERP":
                    inst["fund"] = self._funding(s, inst["dates"], ends[u])
                if u == "M15":
                    mb = self._m15(s, datetime(2010, 1, 1), ends[u])
                    if mb is not None:
                        inst["mb"] = mb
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
        if any(c["h"] == "H082" for c in self.cfgs):
            self._carry(ends["FUT"])
        if self.vix is not None:
            vf = self._frame(self.vix, ends["ETF"])
            if vf is not None:
                vd = self._dates(vf["time"], self.shift)
                vc = vf["close"].values.astype(float)
                ok = np.isfinite(vc) & (vc > 0)
                self.aux["VIX"] = (vd[ok], vc[ok])
        self.meta["load_s"] = round(time.time() - self.t0, 1)
        self.loaded = True

    def _carry(self, end):
        """annualised log(front / second) from RAW continuous contracts (depth 0 and 1) -> aux 'CARRY:<t>' (H082)"""
        months = {"ES": 3, "NQ": 3, "YM": 3, "RTY": 3, "ZN": 3, "ZB": 3, "6E": 3, "6J": 3, "GC": 2, "SI": 2, "HG": 2,
                  "CL": 1, "NG": 1, "ZC": 2.4, "ZS": 1.7, "ZW": 2.4}
        n_ok = 0
        for t, s in self.syms["FUT"]:
            try:
                ser = []
                for depth in (0, 1):
                    df = self.history(s, datetime(1998, 1, 1), end, Resolution.DAILY, data_mapping_mode=DataMappingMode.OPEN_INTEREST,
                                      data_normalization_mode=DataNormalizationMode.RAW, contract_depth_offset=depth)
                    df = df.reset_index()
                    tcol = "time" if "time" in df.columns else df.columns[1]
                    df = df.sort_values(tcol).drop_duplicates(tcol, keep="last")
                    ser.append(pd.Series(df["close"].values.astype(float), index=self._dates(df[tcol], self.shift)))
                j = pd.concat(ser, axis=1, join="inner").dropna()
                j = j[(j.iloc[:, 0] > 0) & (j.iloc[:, 1] > 0)]
                if len(j) < 300:
                    continue
                car = np.log(j.iloc[:, 0].values / j.iloc[:, 1].values) * 12.0 / months.get(t, 3)
                self.aux["CARRY:" + t] = (j.index.values.astype("datetime64[D]"), car)
                n_ok += 1
            except Exception as e:
                self.err.append(f"carry {t} {type(e).__name__}:{str(e)[:40]}")
        self.meta["carry_n"] = n_ok

    def _m15(self, s, start, end):
        """15-minute regular-session bars from QC minute history, loaded quarter by quarter (aggregates only leave QC)"""
        from sw_m15 import minute_to_m15
        parts = []
        a = start
        try:
            while a < end:
                b_ = min(datetime(a.year + (a.month + 2) // 12, (a.month + 2) % 12 + 1, 1), end)
                df = self.history(s, a, b_, Resolution.MINUTE)
                a = b_
                if df is None or len(df) == 0:
                    continue
                df = df.reset_index()
                tcol = "time" if "time" in df.columns else df.columns[1]
                df = df.drop_duplicates(tcol, keep="last").sort_values(tcol)
                ts = pd.to_datetime(df[tcol]).values.astype("datetime64[m]") - np.timedelta64(1, "m")
                o, h, l, c = (df[k].values.astype(float) for k in ("open", "high", "low", "close"))
                v = df["volume"].values.astype(float) if "volume" in df.columns else np.zeros(len(df))
                ok = np.isfinite(c) & (c > 0) & (o > 0)
                mb = minute_to_m15(ts[ok], o[ok], h[ok], l[ok], c[ok], v[ok])
                if mb is not None:
                    parts.append(mb)
            if not parts:
                return None
            out = {k: np.concatenate([p_[k] for p_ in parts]) for k in parts[0]}
            o_ = np.argsort(out["t"], kind="stable"); out = {k: v[o_] for k, v in out.items()}
            keep = np.r_[True, out["t"][1:] != out["t"][:-1]]
            out = {k: v[keep] for k, v in out.items()}
            self.meta["m15_n"] = self.meta.get("m15_n", 0) + len(out["t"])
            return out
        except Exception as e:
            self.err.append(f"m15 {type(e).__name__}:{str(e)[:50]}")
            return None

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
        if MODE == "PORTFOLIO":                     # load at the end of the run so history reaches the data end
            return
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
        res, info, mats = run_universe(insts, cf, WIN[MODE][u], aux=self.aux)
        self.res[u] = (cf, res)
        if MODE == "YRS":
            from sw_run import year_table, LAST_EX
            a, z = WIN["YRS"][u]["DISC"]
            self.ytab = getattr(self, "ytab", {})
            for c, rows in zip(cf, year_table(mats[0], mats[1], LAST_EX["EX"], mats[3], mats[2], a, z)):
                self.ytab[json.dumps(c, sort_keys=True)] = rows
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
                wins["TAIL"] = (alld >= D("2026-07-02")) & (alld <= HOLD_END)
                rep = portfolio_report(alld, NET, COST, LIVE, wins)
                from sw_port import bench_report
                br = bench_report(alld, NET, LIVE, [c["u"] for c in self.cfgs], wins, rep["w1"])
                for wn, r in br.items():
                    S(f"P {wn} bench", "BH " + " ".join(f"{u}={f(v)}" for u, v in sorted(r["bh"].items())) +
                      f" | bmix S {f(r['bmix_s'])} | P1 appraisal {f(r['ap_p1'])} | each appraisal " + ",".join(f(x) for x in r["ap"]))
                S("P w", "w1 " + ",".join(f(x, 3) for x in rep["w1"]) + " | w2 " + ",".join(f(x, 3) for x in rep["w2"]))
                for wn in ("DISC", "VAL", "HOLD", "TAIL"):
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

    def _emit_yrs(self, S, sha):
        from sw_run import year_summary
        recs, det = [], []
        for i, c in enumerate(self.cfgs):
            cf, res = self.res.get(c["u"], (None, None))
            rows = getattr(self, "ytab", {}).get(json.dumps(c, sort_keys=True))
            if res is None or rows is None:
                recs.append(f"{i}:NA"); continue
            j = cf.index(c)
            recs.append(f"{i}:" + encode_txt(res["DISC"], j).split(",")[0] + "," + str(int(round(res["DISC"]["py"][j] * 100))) + "|" + year_summary(rows))
            if i in DETAIL:
                det.append(f"{i}:" + " ".join(f"{y % 100:02d}:{int(round(r * 1e4))}:{e}:{e1}:{e6}" for y, r, e, e1, e6, n in rows))
        ch = pack(recs, 198) + ["#"] + pack(det, 198)
        for i, c in enumerate(ch[:42]):
            S(f"Y{i:02d}", c)
        S("M batch", f"{BATCH} {ENGINE} YRS n {len(self.cfgs)} detail {len(DETAIL)} sha {sha} expect {CFG_SHA} chunks {len(ch)}")
        if self.err:
            S("ERR", " ; ".join(self.err)[:200])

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
        sha = hashlib.sha1(json.dumps(self.cfgs if MODE not in ("VALIDATE", "SELECT", "PORTFOLIO", "PYA", "YRS") else FROZEN, sort_keys=True).encode()).hexdigest()[:12]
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
        if MODE == "YRS":
            return self._emit_yrs(S, sha)
        recs = []
        for c in self.cfgs:
            cf, res = self.res.get(c["u"], (None, None))
            if res is None or res.get("DISC") is None:
                recs.append("NA,NA,NA,NA,NA,NA")
                continue
            j = cf.index(c)
            recs.append(encode_txt(res["DISC"], j) + (f",{res['DISC']['pya'][j]:.3f},{int(res['DISC']['nya'][j])}" if MODE == "PYA" else ""))
        chunks = pack(recs, maxlen=198)
        for i, ch in enumerate(chunks[:44]):
            S(f"Z{i:02d}", ch)
        S("M batch", f"{BATCH} {ENGINE} {MODE} cfg {LO}:{HI} n {len(self.cfgs)} sha {sha} expect {CFG_SHA} chunks {len(chunks)} recs {len(recs)}")
        S("M time", (f"total {round(time.time() - self.t0, 1)}s load {self.meta.get('load_s')} conv {self.meta.get('conv')} " +
                     " ".join(f"{k}: {v}" for k, v in self.meta.items() if k.startswith(("fund", "hb_n", "m15_n", "carry_n"))))[:200])
        for k, v in self.meta.items():
            if k.startswith("u "):
                S("M " + k, v[:200])
        if self.err or self.meta.get("hlfix"):
            S("ERR" if self.err else "M hlfix", (" ; ".join(self.err) + " hl " + ",".join(self.meta.get("hlfix", [])))[:200])
