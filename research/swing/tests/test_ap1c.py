"""AP-1c audit, point 12: synthetic demonstration of the years criterion under different listing dates.
Local, synthetic data only (category D): checks the RULE MECHANICS, never strategy evidence.

Definitions compared (DISC 1999-2017, 19 calendar years):
  ORIG   positive years / all window years                          (AP-1 as registered)
  AP1C   positive years / years with >= 1 exposed day                (AP-1c as registered)
  ELIG   positive years / data-eligible years (>= 126 days on which the configuration has >= m tradable instruments;
         m = 1 single-instrument, m = 6 market-neutral)             (proposed modification, signal-independent)
Cases:
  A  always-long, positive drift; the configuration can trade only from 2011 (late listing / late auxiliary data) while
     the batch window starts 1999 because other configurations trade earlier -> ORIG fails, AP1C and ELIG pass
  A0 the same configuration alone in a run: the engine window itself starts 2011 (window mask = days on which ANY
     configuration of the run has a tradable instrument) -> all three rules agree (no penalty)
  B  instrument listed 1999, strategy trades only in 4 hand-picked positive years (flat by CHOICE otherwise)
       -> AP1C passes with 4/4 = 1.00 (rewards inactivity), ELIG fails with 4/19, ORIG fails
  C  listed 1999, symmetric zero-drift returns, always exposed       -> all three identical (no listing effect)
  D  two-leg market-neutral needing 6 instruments; 6th instrument listed 2008 -> ORIG capped at 10/19, ELIG over 10
Also: exact binomial pass probabilities of the 55 % threshold as the denominator changes."""
import sys
import numpy as np
from math import comb
sys.path.insert(0, "../qc")
from sw_run import year_table, year_summary

alld = np.arange(np.datetime64("1999-01-01"), np.datetime64("2018-01-01")).astype("datetime64[D]")
alld = alld[np.is_busday(alld)]
yrs = alld.astype("datetime64[Y]").astype(int) + 1970
T = len(alld)
rng = np.random.default_rng(12)
A0, Z0 = np.datetime64("1999-01-01"), np.datetime64("2017-12-31")


def rules(rows, m_req_col):
    """rows from year_table; m_req_col 3 (>=1 instrument) or 4 (>=6 instruments)"""
    nY = len(rows); pos = sum(r[1] > 0 for r in rows)
    act = [r for r in rows if r[2] >= 1]
    eli = [r for r in rows if r[m_req_col] >= 126]
    out = {"ORIG": pos / nY, "AP1C": sum(r[1] > 0 for r in act) / max(len(act), 1), "ELIG": sum(r[1] > 0 for r in eli) / max(len(eli), 1),
           "nY": nY, "nA": len(act), "nE": len(eli)}
    out["pass"] = {k: out[k] >= 0.55 for k in ("ORIG", "AP1C", "ELIG")}
    return out


def case(listed, signal, drift, m_need=1, n_inst=1, extra_listing=None, ref=False):
    """build PG/PK/EX/ACT for one configuration (ref=True adds a second, always-tradable configuration from 1999 that
    defines the batch window, as in a real mixed batch; row 0 is the tested configuration)"""
    ACT = np.zeros((1, T))
    lst = [listed] * n_inst if extra_listing is None else extra_listing
    for d in lst:
        ACT[0] += (alld >= np.datetime64(d)).astype(float)
    tradable = ACT[0] >= m_need
    EX = (tradable & signal).astype(float)[None, :]
    r = drift + rng.normal(0, 0.006, T)
    PG = (r * EX[0])[None, :]
    PK = np.zeros((1, T))
    if ref:
        PG, PK, EX = np.vstack([PG, np.zeros(T)]), np.vstack([PK, np.zeros(T)]), np.vstack([EX, np.zeros(T)])
        ACT = np.vstack([ACT, np.ones(T)])
    return PG, PK, EX, ACT


res = {}
# A: late listing, always long, positive drift
PG, PK, EX, ACT = case("2011-01-01", np.ones(T, bool), 0.0012, ref=True)
res["A"] = rules(year_table(PG, PK, EX, ACT, alld, A0, Z0)[0], 3)
PG, PK, EX, ACT = case("2011-01-01", np.ones(T, bool), 0.0012)
res["A0"] = rules(year_table(PG, PK, EX, ACT, alld, A0, Z0)[0], 3)
# B: early listing, trades only in 4 years that are positive by construction (flat by choice otherwise)
sig = np.isin(yrs, [2003, 2006, 2009, 2013])
PG, PK, EX, ACT = case("1999-01-01", sig, 0.0015)
res["B"] = rules(year_table(PG, PK, EX, ACT, alld, A0, Z0)[0], 3)
# C: early listing, zero drift, always exposed
PG, PK, EX, ACT = case("1999-01-01", np.ones(T, bool), 0.0)
res["C"] = rules(year_table(PG, PK, EX, ACT, alld, A0, Z0)[0], 3)
# D: market-neutral needing 6 instruments; listings 1999, 1999, 2007, 2007, 2007, 2008
PG, PK, EX, ACT = case(None, np.ones(T, bool), 0.0008, m_need=6, extra_listing=["1999-01-01"] * 2 + ["2007-01-01"] * 3 + ["2008-01-01"])
res["D"] = rules(year_table(PG, PK, EX, ACT, alld, A0, Z0)[0], 4)

for k, v in res.items():
    print(f"case {k}: ORIG {v['ORIG']:.2f} AP1C {v['AP1C']:.2f} ELIG {v['ELIG']:.2f} | nY {v['nY']} nA {v['nA']} nE {v['nE']} | pass {v['pass']}")
assert not res["A"]["pass"]["ORIG"] and res["A"]["pass"]["AP1C"] and res["A"]["pass"]["ELIG"]
assert res["B"]["pass"]["AP1C"] and not res["B"]["pass"]["ELIG"] and not res["B"]["pass"]["ORIG"]
assert res["C"]["ORIG"] == res["C"]["AP1C"] == res["C"]["ELIG"]
assert res["A0"]["ORIG"] == res["A0"]["AP1C"] == res["A0"]["ELIG"] and res["A0"]["nY"] == 7
assert res["D"]["nE"] == 10 and res["D"]["ORIG"] <= 10 / 19 + 1e-9
print("year_summary format:", year_summary(year_table(PG, PK, EX, ACT, alld, A0, Z0)[0]))


# exact binomial: P(pass) = P(X >= ceil(0.55 n)) for X ~ Bin(n, p); p = 0.5 null, p = Phi(SR_annual) alternatives
def ppass(n, p):
    k0 = int(np.ceil(0.55 * n - 1e-12))
    return sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(k0, n + 1)), k0


from math import erf, sqrt
Phi = lambda x: 0.5 * (1 + erf(x / sqrt(2)))
print("\nn  need  P(pass|null p=.5)  P(pass|SR .5, p=%.3f)  P(pass|SR .75, p=%.3f)" % (Phi(0.5), Phi(0.75)))
for n in (5, 6, 8, 10, 12, 15, 19):
    a, k0 = ppass(n, 0.5)
    b, _ = ppass(n, Phi(0.5))
    c, _ = ppass(n, Phi(0.75))
    print(f"{n:2d}  {k0:2d}/{n:<2d}  {a:.3f}               {b:.3f}                 {c:.3f}")
