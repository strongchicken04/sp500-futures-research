# region imports
from AlgorithmImports import *
from datetime import datetime
# endregion
# SWING infrastructure check (category C): last available daily bar per asset class. No strategy, no exports.


class DataEnd(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2026, 11, 20)
        self.set_end_date(2026, 11, 28)
        self.set_cash(100000)
        self.s = {"SPY": self.add_equity("SPY", Resolution.DAILY).symbol,
                  "ES": self.add_future(Futures.Indices.SP_500_E_MINI, Resolution.DAILY).symbol,
                  "EURUSD": self.add_forex("EURUSD", Resolution.DAILY, Market.OANDA).symbol,
                  "BTCUSD": self.add_crypto("BTCUSD", Resolution.DAILY, Market.COINBASE).symbol,
                  "VIX": self.add_index("VIX", Resolution.DAILY).symbol}

    def on_end_of_algorithm(self):
        out = []
        for k, s in self.s.items():
            try:
                df = self.history(s, datetime(2026, 7, 1), datetime(2026, 11, 29), Resolution.DAILY)
                if df is None or len(df) == 0:
                    out.append(f"{k}:none"); continue
                df = df.reset_index()
                tcol = "time" if "time" in df.columns else df.columns[-1]
                out.append(f"{k}:{str(df[tcol].max())[:10]}:{len(df)}")
            except Exception as e:
                out.append(f"{k}:err {type(e).__name__}")
        self.set_runtime_statistic("A dataend", " ".join(out)[:200])
