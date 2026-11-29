# Negative results database (updated 2026-11-29, after screen B001-B003 and validation F001)

Every implemented hypothesis is listed with its configuration count, where it failed and the evidence file.
- Screen = AP-1 gate S + AP-1a on DISC (`results/screen_DISC.csv`).
- Validation = gate V on VAL 2018-23, crypto 2021-23 (`results/validation_F001.txt`).
- No hypothesis has passed gate V, so every row below is a rejection or a non-validated state.

| H | family | configs | best DISC net Sharpe | gate-S pass | VAL best sV (frozen) | stage reached | class | note |
|---|---|---|---|---|---|---|---|---|
| H001 | A trend | 35 | 1.96 | 6 | 1.04 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H002 | A trend | 77 | 2.00 | 11 | 0.37 | validation (VAL) | 2 |  |
| H003 | A trend | 56 | 2.04 | 8 | 1.19 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H004 | A trend | 63 | 2.17 | 4 | 1.52 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H005 | A trend | 126 | 0.90 | 24 | 0.18 | validation (VAL) | 2 | DISC edge did not persist in VAL |
| H006 | A trend | 105 | 2.10 | 7 | 1.31 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H007 | B mean reversion | 90 | 0.70 | 4 | -0.28 | validation (VAL) | 2 | DISC edge did not persist in VAL |
| H008 | B mean reversion | 84 | 0.64 | 1 | -0.06 | validation (VAL) | 2 | DISC edge did not persist in VAL |
| H009 | B mean reversion | 18 | 0.49 | 0 |  | screen (DISC) | 1 |  |
| H010 | B mean reversion | 90 | 1.03 | 12 | 0.11 | validation (VAL) | 3 | DISC edge did not persist in VAL |
| H011 | B mean reversion | 30 | 0.47 | 0 |  | screen (DISC) | 1 |  |
| H012 | B mean reversion | 36 | 0.48 | 0 |  | screen (DISC) | 1 |  |
| H013 | B mean reversion | 84 | 0.74 | 0 |  | screen (DISC) | 1 |  |
| H014 | C breakout | 42 | 1.99 | 1 | 0.33 | validation (VAL) | 3 |  |
| H015 | C breakout | 56 | 1.38 | 0 |  | screen (DISC) | 1 |  |
| H016 | C breakout | 40 | 1.80 | 8 | 0.53 | validation (VAL) | 2 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H017 | C breakout | 36 | 0.74 | 5 | 0.19 | validation (VAL) | 2 | DISC edge did not persist in VAL |
| H018 | C breakout | 42 | 2.05 | 2 | 0.52 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H019 | D failed breakout | 63 | 0.50 | 0 |  | screen (DISC) | 1 |  |
| H020 | D failed breakout | 56 | 2.35 | 6 | 0.55 | validation (VAL) | 2 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H021 | D failed breakout | 42 | 0.94 | 0 |  | screen (DISC) | 1 |  |
| H022 | D failed breakout | 16 | 0.27 | 0 |  | screen (DISC) | 1 |  |
| H023 | E momentum | 64 | 0.64 | 2 | 0.48 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H024 | E momentum | 8 | 2.42 | 8 | 1.44 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H025 | E momentum | 45 | 2.41 | 8 | 0.96 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H026 | E momentum | 12 | 0.61 | 0 |  | screen (DISC) | 1 |  |
| H027 | E momentum | 80 | 0.84 | 18 | 0.48 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H028 | F volatility | 84 | 1.55 | 13 | 0.85 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H029 | F volatility | 12 | 0.58 | 0 |  | screen (DISC) | 1 |  |
| H030 | F volatility | 9 | 0.43 | 0 |  | screen (DISC) | 1 |  |
| H031 | F volatility | 40 | 0.54 | 0 |  | screen (DISC) | 1 |  |
| H032 | G volume | 20 | 0.73 | 2 | 0.28 | validation (VAL) | 2 |  |
| H033 | G volume | 16 | 0.39 | 0 |  | screen (DISC) | 1 |  |
| H034 | G volume | 60 | 1.80 | 0 |  | screen (DISC) | 1 |  |
| H035 | G volume | 56 | 0.58 | 0 |  | screen (DISC) | 1 |  |
| H036 | H price action | 21 | 0.74 | 0 |  | screen (DISC) | 1 |  |
| H037 | H price action | 42 | 2.04 | 3 | 0.97 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H038 | H price action | 42 | 1.59 | 6 | 0.79 | validation (VAL) | 2 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H039 | H price action | 84 | 0.24 | 0 |  | screen (DISC) | 1 |  |
| H040 | H price action | 60 | 0.90 | 13 | 0.12 | validation (VAL) | 3 | DISC edge did not persist in VAL |
| H043 | I multi-timeframe | 32 | 0.46 | 0 |  | screen (DISC) | 1 |  |
| H044 | J session | 7 | 0.78 | 0 |  | screen (DISC) | 1 |  |
| H045 | J session | 18 | 0.59 | 6 | 0.41 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H046 | J session | 6 | -0.33 | 0 |  | screen (DISC) | 1 |  |
| H047 | J session | 16 | 0.03 | 0 |  | screen (DISC) | 1 |  |
| H048 | K cross-asset | 36 | 0.71 | 2 | 0.44 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H049 | K cross-asset | 6 | 0.46 | 0 |  | screen (DISC) | 1 |  |
| H050 | K cross-asset | 24 | 0.18 | 0 |  | screen (DISC) | 1 |  |
| H052 | K cross-asset | 20 | 1.79 | 2 | 0.48 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |
| H053 | L regime | 24 | 0.35 | 0 |  | screen (DISC) | 1 |  |
| H054 | L regime | 12 | 0.52 | 0 |  | screen (DISC) | 1 |  |
| H056 | M novel | 60 | 0.92 | 0 |  | screen (DISC) | 1 |  |
| H057 | M novel | 30 | 1.26 | 0 |  | screen (DISC) | 1 |  |
| H059 | M novel | 168 | 2.28 | 4 | 1.20 | validation (VAL) | 3 | positive VAL but DSR < 0.95 (program trials N_eff 935) |

Not implemented in SWE-1.x (no result): H041, H042, H055, H058 (need hourly data), H060 (perp funding), H051 (BLOCKED: no rate data); single-stock (EQ) versions of H009/H017/H031-H034/H054/H056 DEFERRED.
