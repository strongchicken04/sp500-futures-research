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


class SwingDataAudit(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2026, 8, 24)
        self.set_end_date(2026, 8, 27)
        self.set_cash(100000)
        self.syms = []
        for t in EQ:
            self.syms.append(("ETF/EQ", t, self.add_equity(t, Resolution.DAILY).symbol))
        for t, f in FUT:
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

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        out = []
        for cls, t, s in self.syms:
            row = {"cls": cls, "t": t}
            for res, start, lab in ((Resolution.DAILY, datetime(1998, 1, 1), "D"),):
                try:
                    st = self._stats(self.history(s, start, datetime(2026, 8, 28), res))
                except Exception as e:
                    st = {"err": type(e).__name__}
                row[lab] = st
            # intraday probes: hour bars over a year, minute bars on 3 sample days
            for lab, res, a, b in (("H2010", Resolution.HOUR, datetime(2010, 3, 1), datetime(2010, 3, 31)), ("H2025", Resolution.HOUR, datetime(2025, 3, 1), datetime(2025, 3, 31)),
                                   ("M2008", Resolution.MINUTE, datetime(2008, 3, 4), datetime(2008, 3, 5)), ("M2018", Resolution.MINUTE, datetime(2018, 3, 6), datetime(2018, 3, 7)),
                                   ("M2025", Resolution.MINUTE, datetime(2025, 3, 4), datetime(2025, 3, 5))):
                try:
                    h = self.history(s, a, b, res)
                    row[lab] = 0 if h is None else len(h)
                except Exception as e:
                    row[lab] = type(e).__name__[:6]
            out.append(row)
        for r in out:
            d = r["D"]
            if d is None:
                ds = "daily none"
            elif "err" in d:
                ds = "daily ERR " + d["err"]
            else:
                ds = f"daily n {d['n']} {d['first']}..{d['last']} dup {d['dup']} maxgap {d['maxgap']}d gaps>10d {d['gaps10']} zvol {100 * d['zvol']:.0f}% jumps>25% {d['jump']} nonpos {d['nonpos']} vol {d['hasvol']}"
            self.log(f"AUD {r['cls']} {r['t']}: {ds} | hour 2010-03 {r['H2010']} 2025-03 {r['H2025']} | minute 2008-03-04 {r['M2008']} 2018-03-06 {r['M2018']} 2025-03-04 {r['M2025']}")
        n_ok = sum(1 for r in out if r["D"] and "err" not in r["D"])
        S("AUDIT summary", f"instruments {len(out)} with daily data {n_ok}")
        # output-channel capacity probes
        for i in range(60):
            S(f"CAP stat {i:02d}", "x" * 190)
        self.debug("debug-channel probe")
        for i in range(40):
            self.log(f"CAPLOG {i:03d} " + "y" * 480)
