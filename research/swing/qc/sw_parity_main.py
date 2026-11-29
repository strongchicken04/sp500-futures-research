# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
import sys, json, hashlib
# endregion
# SWING PARITY test (infrastructure test, NOT an empirical experiment): runs the engine on deterministic synthetic
# data inside QC and prints the per-config metrics; tools/parity_check.py runs the identical computation locally and
# compares. No market data is used.
from sw_parity import parity_universe, parity_configs, WIN
from sw_run import run_universe
from sw_lib import encode_txt, pack
from grids import configs


class SwingParity(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2026, 8, 24)
        self.set_end_date(2026, 8, 25)
        self.set_cash(100000)
        self.add_equity("SPY", Resolution.DAILY)

    def on_end_of_algorithm(self):
        S = self.set_runtime_statistic
        try:
            insts, aux = parity_universe()
            cf = parity_configs(configs)
            res, info, (PG, PK, alld, ACT) = run_universe(insts, cf, WIN, aux=aux)
            recs = []
            for i in range(len(cf)):
                v = res["VAL"]
                vs = "NA" if not np.isfinite(v["s"][i]) else str(int(round(v["s"][i] * 100)))
                recs.append(encode_txt(res["DISC"], i) + "|" + vs + "," + str(int(v["n"][i])))
            ch = pack(recs, 198)
            for i, c in enumerate(ch[:40]):
                S(f"Z{i:02d}", c)
            for j in range(0, len(cf), max(1, len(cf) // 5))[:5]:
                S(f"X{j:03d}", f"{PG[j].sum():.12e},{(PG[j] ** 2).sum():.12e},{PK[j].sum():.12e}")
            sha = hashlib.sha1(json.dumps(cf, sort_keys=True).encode()).hexdigest()[:12]
            data_sha = hashlib.sha1(np.concatenate([x["c"] for x in insts]).round(10).tobytes()).hexdigest()[:12]
            S("M batch", f"PARITY n {len(cf)} cfgsha {sha} datasha {data_sha} chunks {len(ch)}")
            S("M ver", f"python {sys.version.split()[0]} numpy {np.__version__} pandas {pd.__version__}")
        except Exception as e:
            import traceback
            S("ERR", (type(e).__name__ + ":" + str(e)[:60] + traceback.format_exc()[-120:])[:200])
