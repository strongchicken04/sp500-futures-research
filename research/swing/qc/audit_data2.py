# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
# endregion
#
# SWING Phase 1 data-availability audit (research/swing). Aggregates only: per-instrument bar counts, first/last dates,
# gaps, zero-volume shares, duplicate and jump counts. No price series leave QC.

EQ = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "GLD", "SLV", "USO", "UNG",
      "TLT", "IEF", "SHY", "HYG", "LQD", "EEM", "EFA", "FXI", "TQQQ", "SQQQ", "SPXL", "UVXY", "VXX", "AAPL", "MSFT"]
FUT = [("ES", Futures.Indices.SP_500_E_MINI), ("NQ", Futures.Indices.NASDAQ_100_E_MINI), ("YM", Futures.Indices.DOW_30_E_MINI),
       ("RTY", Futures.Indices.RUSSELL_2000_E_MINI), ("GC", Futures.Metals.GOLD), ("SI", Futures.Metals.SILVER), ("HG", Futures.Metals.COPPER),
       ("CL", Futures.Energies.CRUDE_OIL_WTI), ("NG", Futures.Energies.NATURAL_GAS), ("ZN", Futures.Financials.Y_10_TREASURY_NOTE),
       ("ZB", Futures.Financials.Y_30_TREASURY_BOND), ("6E", Futures.Currencies.EUR), ("6J", Futures.Currencies.JPY),
       ("ZC", Futures.Grains.CORN), ("ZS", Futures.Grains.SOYBEANS), ("ZW", Futures.Grains.WHEAT)]
FX = ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD", "EURJPY", "EURGBP", "USDCZK"]
CR = [("BTCUSD", Market.COINBASE), ("ETHUSD", Market.COINBASE), ("SOLUSD", Market.COINBASE), ("BTCUSDT", Market.BINANCE), ("ETHUSDT", Market.BINANCE)]
CRF = [("BTCUSDT", Market.BINANCE), ("ETHUSDT", Market.BINANCE)]
IDX = ["VIX", "SPX"]


class SwingDataAudit2(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2026, 5, 1)
        self.set_end_date(2026, 8, 27)
        self.set_cash(100000)
        self.syms = []
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        for t, f in [x for x in FUT if x[0] in ("ZC", "ZS", "ZW")]:
            s = self.add_future(f, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO,
                                data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0).symbol
            self.syms.append(("FUT", t, s))
        for t in FX:
            try:
                self.syms.append(("FX", t, self.add_forex(t, Resolution.DAILY, Market.OANDA).symbol))
            except Exception as e:
                self.log(f"FX add {t} failed {type(e).__name__}")
        for t, m in CR:
            try:
                self.syms.append(("CRYPTO", f"{t}@{m}", self.add_crypto(t, Resolution.DAILY, m).symbol))
            except Exception as e:
                self.log(f"CR add {t} failed {type(e).__name__}")
        for t, m in CRF:
            try:
                self.syms.append(("CRYPTOFUT", f"{t}-PERP@{m}", self.add_crypto_future(t, Resolution.DAILY, m).symbol))
            except Exception as e:
                self.log(f"CRF add {t} failed {type(e).__name__}")
        for t in IDX:
            try:
                self.syms.append(("INDEX", t, self.add_index(t, Resolution.DAILY).symbol))
            except Exception as e:
                self.log(f"IDX add {t} failed {type(e).__name__}")
        self.lines = []

    def _stats(self, df):
        if df is None or len(df) == 0:
            return None
        df = df.reset_index()
        tcol = "time" if "time" in df.columns else df.columns[1]
        t = pd.to_datetime(df[tcol])
        d = t.dt.normalize()
        c = df["close"].values.astype(float) if "close" in df.columns else np.full(len(df), np.nan)
        v = df["volume"].values.astype(float) if "volume" in df.columns else np.full(len(df), np.nan)
        dup = int(d.duplicated().sum())
        gaps = np.diff(d.values).astype("timedelta64[D]").astype(int) if len(d) > 1 else np.array([0])
        r = np.diff(np.log(np.where(c > 0, c, np.nan)))
        return dict(n=len(df), first=str(t.iloc[0].date()), last=str(t.iloc[-1].date()), dup=dup, maxgap=int(gaps.max()) if len(gaps) else 0,
                    gaps10=int((gaps > 10).sum()), zvol=float(np.mean(v == 0)) if np.isfinite(v).any() else -1.0,
                    jump=int((np.abs(r) > 0.25).sum()), nonpos=int((c <= 0).sum()), hasvol=int(np.isfinite(v).any()))

    def on_data(self, data):
        # chart-channel probe: 6 series, one point per day
        self.k = getattr(self, "k", 0) + 1
        for j in range(6):
            self.plot("CAP", f"s{j}", float(self.k * 10 + j))

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        for cls, t, s in self.syms:
            try:
                st = self._stats(self.history(s, datetime(1998, 1, 1), datetime(2026, 8, 28), Resolution.DAILY))
            except Exception as e:
                st = {"err": type(e).__name__}
            pr = []
            for lab, res, a, b in (("H10", Resolution.HOUR, datetime(2010, 3, 1), datetime(2010, 3, 31)), ("H25", Resolution.HOUR, datetime(2025, 3, 1), datetime(2025, 3, 31)),
                                   ("M18", Resolution.MINUTE, datetime(2018, 3, 6), datetime(2018, 3, 7)), ("M25", Resolution.MINUTE, datetime(2025, 3, 4), datetime(2025, 3, 5))):
                try:
                    h = self.history(s, a, b, res); pr.append(f"{lab}:{0 if h is None else len(h)}")
                except Exception as e:
                    pr.append(f"{lab}:{type(e).__name__[:6]}")
            if st is None:
                ds = "none"
            elif "err" in st:
                ds = "ERR " + st["err"]
            else:
                ds = f"n{st['n']} {st['first']}..{st['last']} dup{st['dup']} gap{st['maxgap']} g10:{st['gaps10']} zv{100 * st['zvol']:.0f} j{st['jump']} np{st['nonpos']} v{st['hasvol']}"
            S(f"D {cls} {t}", (ds + " | " + " ".join(pr))[:198])
        # perpetual funding (margin interest) availability
        for cls, t, s in self.syms:
            if cls == "CRYPTOFUT":
                try:
                    h = self.history(MarginInterestRate, s, datetime(2019, 1, 1), datetime(2026, 8, 28))
                    n = 0 if h is None else len(h)
                    first = str(h.index.get_level_values(-1)[0].date()) if n else "-"
                    S(f"F funding {t}", f"MarginInterestRate rows {n} first {first}")
                except Exception as e:
                    S(f"F funding {t}", f"ERR {type(e).__name__}")
        # runtime-stat length probes
        for L in (400, 1000, 3000):
            S(f"CAPLEN {L}", "z" * L)
