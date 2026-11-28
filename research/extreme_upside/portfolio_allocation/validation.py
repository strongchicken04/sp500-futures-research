"""Unit tests for the P47 portfolio engine (strategy/quantconnect/inqc/xup_p47_engine.py).
Run: python3 research/extreme_upside/portfolio_allocation/validation.py   (no QC needed; synthetic data only)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "strategy", "quantconnect", "inqc"))
import xup_p47_engine as E

MD = np.arange(100, 200)          # market session dates (ordinals), index = market index


def panel(rows):
    """rows: list of (gs, date, open, close, low) -> arrays"""
    a = np.array(rows, dtype=float)
    return a[:, 1].astype(int), a[:, 0].astype(int), a[:, 2], a[:, 3], a[:, 4]


def coh(pc, filled=None, score=None, atr=None, H=None):
    pc = np.atleast_2d(np.asarray(pc, float))
    n, H = pc.shape
    return dict(filled=np.ones(n, bool) if filled is None else np.asarray(filled), pc=pc, po=np.ones_like(pc), pl=pc.copy(),
                sec=np.arange(n), score=np.ones(n) if score is None else np.asarray(score, float), pct=np.ones(n), dec=np.ones(n),
                atr=np.full(n, 0.1) if atr is None else np.asarray(atr, float), cal=np.arange(1, H + 1, dtype=float))


def test_no_lookahead_and_timestamps():
    # signal row i at market index m=5 (date 105); entry must be the row dated 106 (open), exit the close of 105+H
    rows = [(1, 100 + d, 10 + d, 10.5 + d, 9.5 + d) for d in range(0, 40)]
    D, GS, AO, AC, AL = panel(rows)
    p = E.position_path(5, 5, 10, D, GS, AO, AC, AL, MD)
    assert p["filled"] and abs(p["pc"][0] - AC[6] / AO[6]) < 1e-12, "entry must be the open of session m+1"
    assert abs(p["r"] - (AC[15] / AO[6] - 1)) < 1e-12, "exit must be the close of session m+H"
    # changing any row at or before the signal date must not change the outcome
    AC2 = AC.copy(); AC2[:6] *= 3; AO2 = AO.copy(); AO2[:6] *= 0.2
    p2 = E.position_path(5, 5, 10, D, GS, AO2, AC2, AL, MD)
    assert abs(p2["r"] - p["r"]) < 1e-12, "look-ahead: data <= t changed the outcome"


def test_missing_entry_is_cash():
    rows = [(1, 100, 10, 10, 10), (1, 102, 10, 11, 10)]       # no row on 101 -> not tradable at the entry open
    D, GS, AO, AC, AL = panel(rows)
    assert not E.position_path(0, 0, 5, D, GS, AO, AC, AL, MD)["filled"]


def test_missing_days_and_delisting():
    rows = [(1, 100, 10, 10, 10), (1, 101, 10, 11, 10), (1, 103, 12, 12, 11), (2, 120, 1, 1, 1)]   # 102 missing, delisted after 103
    D, GS, AO, AC, AL = panel(rows)
    p = E.position_path(0, 0, 6, D, GS, AO, AC, AL, MD)
    assert p["filled"] and p["delist"] and p["stale"] == 4
    assert abs(p["pc"][1] - 1.1) < 1e-12, "missing day uses the last close"
    assert abs(p["r"] - 0.2) < 1e-12, "delisted position exits at the last available close"


def test_corporate_action_adjusted():
    # raw 1:10 reverse split on day 103; adjusted = raw x AF is flat -> zero return
    raw_c = np.array([1.0, 1.0, 1.0, 10.0, 10.0, 10.0]); af = np.array([10, 10, 10, 1, 1, 1.0])
    rows = [(1, 100 + d, raw_c[d] * af[d], raw_c[d] * af[d], raw_c[d] * af[d]) for d in range(6)]
    D, GS, AO, AC, AL = panel(rows)
    assert abs(E.position_path(0, 0, 4, D, GS, AO, AC, AL, MD)["r"]) < 1e-12


def test_sizing_and_capital_conservation():
    w = E.slot_weights("EW", 16, 16)
    assert np.allclose(w * 8000, 500)
    w = E.slot_weights("ILLUS", 16, 16) * 8000
    assert np.allclose(w[:3], 1000) and np.allclose(w[3:], 5000 / 13) and abs(w.sum() - 8000) < 1e-9
    for s in E.SCHEMES:
        for N in E.NS:
            for n in (0, 1, N - 1, N):
                ww = E.slot_weights(s, N, n, np.linspace(1, 0.1, max(n, 1)), np.linspace(1, .5, max(n, 1)), np.arange(max(n, 1), 0, -1), np.linspace(.05, .3, max(n, 1)))
                assert len(ww) == max(min(n, N), 0) and ww.sum() <= 1 + 1e-9 and np.all(ww >= 0), (s, N, n)
    w = E.slot_weights("IVOL", 8, 8, atr=np.array([0.01, 1, 1, 1, 1, 1, 1, 1.0]))
    assert w.max() <= 2 / 8 + 1e-9 and w.min() >= 0.5 / 8 - 1e-9 and abs(w.sum() - 1) < 1e-9
    w = E.slot_weights("EW", 16, 10)
    assert abs(w.sum() - 10 / 16) < 1e-12, "fewer eligible -> unused slots stay cash"


def test_portfolio_accounting_and_no_overlap():
    c1 = coh([[1.1] * 5, [0.9] * 5])
    c2 = coh([[1.0] * 5, [1.2] * 5])
    r = E.run_portfolio([c1, c2], "EW", 2, u=0.5, c=0.0)
    # cohort 1: half the equity invested, +10% / -10% -> 0; cohort 2: +10% on half -> +5%
    assert abs(r["cr"][0]) < 1e-12 and abs(r["cr"][1] - 0.05) < 1e-12 and abs(r["E"][-1] - 8400) < 1e-9
    r2 = E.run_portfolio([c1, coh([[1.0] * 5, [5.0] * 5])], "EW", 2, u=0.5, c=0.0)
    assert r2["cr"][0] == r["cr"][0], "a later cohort cannot affect an earlier one"
    rc = E.run_portfolio([c2], "EW", 2, c=0.02)
    exp = 0.5 * (E.net_ret(0.0, 0.02) + E.net_ret(0.2, 0.02))
    assert abs(rc["cr"][0] - exp) < 1e-12, "cost convention"
    ex = E.run_portfolio([c2], "EW", 2, c=0.0, exclude={(0, 1)})
    assert abs(ex["cr"][0]) < 1e-12, "excluded position stays in cash"


def test_margin_accounting():
    # 3x, one position falls 40% on day 2 -> equity below 50% of required margin -> liquidated at the next open
    pc = np.array([[1.0, 0.6, 0.5, 0.5]])
    ch = coh(pc); ch["po"] = np.array([[1.0, 0.9, 0.55, 0.5]])
    r = E.run_portfolio([ch], "EW", 1, c=0.0, L=3)
    # day 2 close: E = 8000 + 24000*(0.6-1) = -1600 < 0.5*24000*0.6/3 -> liquidate at next open 0.55 -> 8000 - 10800 < 0 -> ruin
    assert r["closeouts"] == 1 and r["ruined"] and r["E"][-1] == 0.0
    r1 = E.run_portfolio([ch], "EW", 1, c=0.0, L=1)
    assert r1["closeouts"] == 0 and abs(r1["E"][-1] - 4000) < 1e-9, "1x: no margin, loss = price move"
    ch2 = coh(np.array([[1.0, 0.85, 0.80, 0.9]])); ch2["po"] = np.array([[1.0, 0.85, 0.82, 0.88]])
    r2 = E.run_portfolio([ch2], "EW", 1, c=0.0, L=2, fin=0.0)
    # 2x: day 2 close E = 8000 + 16000*(-0.2) = 4800 vs 0.5*16000*0.8/2 = 3200 -> no closeout; end 8000 + 16000*(-0.1) = 6400
    assert r2["closeouts"] == 0 and abs(r2["E"][-1] - 6400) < 1e-9
    r3 = E.run_portfolio([ch2], "EW", 1, c=0.0, L=2, fin=0.06)
    assert r3["E"][-1] < 6400, "financing reduces equity"


def test_determinism():
    rng = np.random.RandomState(0)
    allc = [dict(r=rng.normal(0, .1, 50), filled=np.ones(50, bool)) for _ in range(10)]
    a = E.random_portfolios(allc, 5, "EW", range(20))
    b = E.random_portfolios(allc, 5, "EW", range(20))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert np.array_equal(E.block_boot(np.arange(10.0)), E.block_boot(np.arange(10.0)))


def test_schedule():
    f = E.formation_indices(0, 100, 20)
    assert f == [0, 20, 40, 60, 80] and all(b - a == 20 for a, b in zip(f, f[1:])), "non-overlapping cohorts"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS", t.__name__)
    print(f"{len(tests)} tests passed")
