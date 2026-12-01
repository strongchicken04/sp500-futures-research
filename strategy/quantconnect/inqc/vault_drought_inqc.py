# region imports
from AlgorithmImports import *
# endregion
#
# VAULT BREAK DROUGHT DIAGNOSTIC (owner 2026-12-01: "3 weeks without a signal; Asia + London make the whole up move,
# the entry line ends up too high, NY never gets there"). Computed INSIDE QuantConnect on NQ minute bars 2010 ..
# data end (2026-09), aggregates only. Signal exactly as tested (vault_break_inqc.py, K 0.30, start C1000, first
# signal of the day): level = price at midnight CT + 0.30 x ATR15 (mean 00:00-17:00 CT range, last 15 sessions);
# VWAP from midnight CT; a 30-min candle closing 10:30..14:00 CT (opening 10:00..13:30 CT) above the level AND the
# VWAP. Descriptive only - no new rule is tested here.
# Session moves (CT): ASIA = Globex open (17:00 CT previous day) -> midnight; LONDON = midnight -> 08:30 CT;
# NYPRE = 08:30 -> 10:00 CT. Units: ATR15 (the same yardstick the level uses).

START = (2010, 1, 1)
END = (2026, 12, 31)
K = 0.30


class VaultDrought(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(1_000_000)
        self.f = self.add_future(Futures.Indices.NASDAQ_100_E_MINI, Resolution.MINUTE, fill_forward=False,
                                 data_normalization_mode=DataNormalizationMode.RAW,
                                 data_mapping_mode=DataMappingMode.OPEN_INTEREST,
                                 contract_depth_offset=0, extended_market_hours=True)
        self.f.set_filter(0, 180)
        self.ranges = []
        self.day = None
        self.rec = None
        self.days = []                 # one dict per trading day
        self.globex_open = None        # first price after 18:00 ET (17:00 CT)
        self.go_date = None
        self.c30 = None

    def _close_day(self):
        r = self.rec
        if r is not None and r.get("atr") and r.get("p0830") is not None and r.get("p1000") is not None:
            self.days.append(r)
        self.rec = None

    def on_data(self, data: Slice):
        bar = data.bars.get(self.f.symbol)
        if bar is None:
            return
        t = self.time
        m = t.hour * 60 + t.minute                    # ET, bar END
        o, h, l, c, v = float(bar.open), float(bar.high), float(bar.low), float(bar.close), float(bar.volume)
        if m > 18 * 60 and self.go_date != t.date():   # Globex re-open 18:00 ET = 17:00 CT
            self.go_date = t.date()
            self.globex_open = o
        if 60 < m <= 18 * 60 and self.day != t.date():  # midnight CT = 01:00 ET
            if self.rec is not None and self.rec.get("hi") is not None:
                self.ranges.append(self.rec["hi"] - self.rec["lo"])
                if len(self.ranges) > 15:
                    self.ranges.pop(0)
            self._close_day()
            self.day = t.date()
            atr = sum(self.ranges) / 15.0 if len(self.ranges) == 15 else None
            self.rec = {"date": t.date(), "mid": o, "hi": h, "lo": l, "pv": 0.0, "vv": 0.0, "atr": atr,
                        "gopen": self.globex_open, "p0830": None, "p1000": None, "sig": False, "lvl_hit": False,
                        "maxc": None, "first_sig_m": None, "p1400": None}
            self.c30 = None
        r = self.rec
        if r is None or self.day != t.date() or not (60 < m <= 18 * 60):
            return
        r["hi"], r["lo"] = max(r["hi"], h), min(r["lo"], l)
        r["pv"] += (h + l + c) / 3.0 * v
        r["vv"] += v
        vwap = r["pv"] / r["vv"] if r["vv"] > 0 else c
        if m == 9 * 60 + 30:
            r["p0830"] = c
        if m == 11 * 60:
            r["p1000"] = c
        if m == 15 * 60:
            r["p1400"] = c
        a = self.c30
        self.c30 = [o, h, l, c] if a is None else [a[0], max(a[1], h), min(a[2], l), c]
        if m % 30 != 0:
            return
        cc = self.c30[3]
        self.c30 = None
        if r["atr"] is None or not (11 * 60 + 30 <= m <= 15 * 60):
            return
        lvl = r["mid"] + K * r["atr"]
        r["maxc"] = cc if r["maxc"] is None else max(r["maxc"], cc)
        if cc > lvl:
            r["lvl_hit"] = True
            if cc > vwap and not r["sig"]:
                r["sig"] = True
                r["first_sig_m"] = m

    def on_end_of_algorithm(self):
        self._close_day()
        S = self.set_runtime_statistic
        D = self.days
        n = len(D)
        if n == 0:
            S("ERR", "no days")
            return
        sig = [1 if d["sig"] else 0 for d in D]
        S("A days", f"{n} trading days {D[0]['date']}..{D[-1]['date']} | signal days {sum(sig)} = {sum(sig) / n:.1%}")
        # by year
        ys = {}
        for d, s in zip(D, sig):
            ys.setdefault(d["date"].year, [0, 0])
            ys[d["date"].year][0] += 1
            ys[d["date"].year][1] += s
        S("B years", " ".join(f"{y % 100:02d}:{b / a:.0%}" for y, (a, b) in sorted(ys.items()))[:200])
        ms = {}
        for d, s in zip(D, sig):
            if d["date"].year >= 2025:
                k = (d["date"].year % 100, d["date"].month)
                ms.setdefault(k, [0, 0])
                ms[k][0] += 1
                ms[k][1] += s
        S("C months 25-26", " ".join(f"{y:02d}{mo:02d}:{b}/{a}" for (y, mo), (a, b) in sorted(ms.items()))[:200])
        # droughts (consecutive trading days without a signal)
        runs, cur = [], 0
        for s in sig:
            if s:
                if cur:
                    runs.append(cur)
                cur = 0
            else:
                cur += 1
        if cur:
            runs.append(cur)
        runs_sorted = sorted(runs, reverse=True)
        cnt = lambda x: sum(1 for z in runs if z >= x)
        S("D droughts", f"runs {len(runs)} | >=5 d {cnt(5)} >=10 d {cnt(10)} >=15 d {cnt(15)} >=20 d {cnt(20)} | longest {runs_sorted[:8]}")
        # per-year longest drought
        yl, cur, cy = {}, 0, None
        for d, s in zip(D, sig):
            y = d["date"].year
            cur = 0 if s else cur + 1
            yl[y] = max(yl.get(y, 0), cur)
        S("E longest by year", " ".join(f"{y % 100:02d}:{v}" for y, v in sorted(yl.items()))[:200])
        # why no signal
        ns = [d for d, s in zip(D, sig) if not s]
        never = sum(1 for d in ns if not d["lvl_hit"])
        S("F no-signal days", f"{len(ns)} | NY never closed above level {never} ({never / max(len(ns), 1):.0%}) | above level but below VWAP {len(ns) - never}")
        gaps = sorted((d["mid"] + K * d["atr"] - d["maxc"]) / d["atr"] for d in ns if not d["lvl_hit"] and d["maxc"] is not None)
        if gaps:
            q = lambda p: gaps[min(len(gaps) - 1, int(p * len(gaps)))]
            S("G miss distance", f"(level - best NY close)/ATR15 on never-hit days: median {q(0.5):.2f} p25 {q(0.25):.2f} p75 {q(0.75):.2f} p90 {q(0.9):.2f}")
        # conditional signal rate by session moves (ATR15 units)
        def bucket_rate(fn, edges, lab):
            out = []
            for lo, hi in edges:
                sel = [s for d, s in zip(D, sig) if fn(d) is not None and lo <= fn(d) < hi]
                out.append(f"[{lo:+.1f},{hi:+.1f}):{(sum(sel) / len(sel)) if sel else float('nan'):.0%} n{len(sel)}")
            S(lab, " ".join(out)[:200])
        E = ((-9, -0.5), (-0.5, -0.2), (-0.2, 0.2), (0.2, 0.5), (0.5, 9))
        asia = lambda d: (d["mid"] - d["gopen"]) / d["atr"] if d["gopen"] else None
        lond = lambda d: (d["p0830"] - d["mid"]) / d["atr"]
        nypre = lambda d: (d["p1000"] - d["p0830"]) / d["atr"]
        bucket_rate(asia, E, "H by ASIA move")
        bucket_rate(lond, E, "I by LONDON move")
        bucket_rate(nypre, E, "J by NY 08:30-10:00 move")
        # Asia AND London both up (> +0.2 ATR each) - the owner's pattern
        both = [(s, d) for d, s in zip(D, sig) if asia(d) is not None and asia(d) > 0.2 and lond(d) > 0.2]
        if both:
            nb = len(both); sb = sum(s for s, _ in both)
            share = nb / n
            rec = [s for s, d in both if d["date"].year >= 2025]
            S("K Asia+London up", f"days {nb} ({share:.0%} of all) signal rate {sb / nb:.0%} | since 2025: {len(rec)} days, signal {sum(rec) / max(len(rec), 1):.0%}")
        # owner's pattern v2: LONDON up (> +0.2 ATR) and NY 08:30-14:00 CT down or flat (< +0.1 ATR)
        def ny(d):
            return (d["p1400"] - d["p0830"]) / d["atr"] if d.get("p1400") is not None else None
        pat = [1 if (lond(d) > 0.2 and ny(d) is not None and ny(d) < 0.1) else 0 for d in D]
        pd_ = [s for d, s, q in zip(D, sig, pat) if q]
        S("N LondonUp+NYflat/down", f"days {sum(pat)} ({sum(pat) / n:.0%} of all) signal rate {sum(pd_) / max(len(pd_), 1):.0%} | LondonUp+NYup signal {sum(s for d, s in zip(D, sig) if lond(d) > 0.2 and ny(d) is not None and ny(d) >= 0.1) / max(1, sum(1 for d in D if lond(d) > 0.2 and ny(d) is not None and ny(d) >= 0.1)):.0%}")
        rl, cur = [], 0
        for q in pat:
            if q:
                cur += 1
            else:
                if cur:
                    rl.append(cur)
                cur = 0
        if cur:
            rl.append(cur)
        rs_ = sorted(rl, reverse=True)
        # share of pattern days within rolling 15-day windows: max
        mx = max(sum(pat[i:i + 15]) for i in range(0, max(1, n - 15)))
        S("O pattern streaks", f"consecutive pattern-day runs: longest {rs_[:6]} | >=3 d {sum(1 for z in rl if z >= 3)} >=5 d {sum(1 for z in rl if z >= 5)} | max pattern days in any 15-day window {mx}")
        ys2 = {}
        for d, q in zip(D, pat):
            ys2.setdefault(d["date"].year, [0, 0]); ys2[d["date"].year][0] += 1; ys2[d["date"].year][1] += q
        S("P pattern by year", " ".join(f"{y % 100:02d}:{b / a:.0%}" for y, (a, b) in sorted(ys2.items()))[:200])
        # ATR15 regime (% of price) terciles
        ap = sorted(d["atr"] / d["mid"] for d in D)
        t1, t2 = ap[len(ap) // 3], ap[2 * len(ap) // 3]
        def reg(d):
            x = d["atr"] / d["mid"]
            return 0 if x < t1 else 1 if x < t2 else 2
        rr = []
        for g in range(3):
            sel = [s for d, s in zip(D, sig) if reg(d) == g]
            rr.append(f"{['low', 'mid', 'high'][g]}:{sum(sel) / max(len(sel), 1):.0%}")
        S("L by ATR15 tercile", f"cuts {t1:.2%}/{t2:.2%} of price | " + " ".join(rr))
        # 2026 composition
        d26 = [(d, s) for d, s in zip(D, sig) if d["date"].year == 2026]
        if d26:
            al = [asia(d) for d, _ in d26 if asia(d) is not None]
            ll = [lond(d) for d, _ in d26]
            S("M 2026", f"days {len(d26)} signal {sum(s for _, s in d26) / len(d26):.0%} | mean ASIA {sum(al) / max(len(al), 1):+.2f} LONDON {sum(ll) / len(ll):+.2f} ATR | ATR15 {sum(d['atr'] / d['mid'] for d, _ in d26) / len(d26):.2%} of price")
