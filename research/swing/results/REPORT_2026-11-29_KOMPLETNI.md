# SWING – kompletní report 2026-11-29 (jeden soubor)

Obsah: Souhrnný report a důvody zaseknutí; Příloha A: Nezávislý audit AP-1c; Příloha B: Roční výsledky dotčených konfigurací (QC YRS1b); Příloha C: Tabulka 14 dotčených konfigurací (CSV); Příloha D: Validace F006 (kandidáti AP-1d); Příloha E: Validace F007 (H089); Příloha F: Průběžný report H082–H084; Příloha G: Checkpoint 006; Příloha H: Celková zpráva programu (FINAL_REPORT, dodatky A1–A9)


---

# Souhrnný report a důvody zaseknutí
*(zdroj: `results/REPORT_2026-11-29_SOUHRN.md`)*

## SWING: souhrnný report 2026-11-29 (vše od posledního reportu + důvody zaseknutí)

Všechny empirické výsledky pocházejí z QuantConnect (projekt 40156751). Lokálně běžely pouze syntetické testy
korektnosti; ty nejsou důkazem o strategii. Zdrojové soubory jsou uvedené v závorkách.

### 1. Stav v číslech (`tools/counters.py`, registr)

| Položka | Hodnota |
|---|---|
| Konfigurace spočtené v QC | **13 333** (všechny COMPLETED) |
| Registrované hypotézy | **H001–H091**; blokované H052 a H088 |
| Mechanismy | **32** (M01–M32) a konstrukce C01 / X01 |
| Kandidáti validovaní na VAL 2018–2023 | **110** |
| Prošlo gate V | **0** |
| Holdout finalisté | 6 (dříve, beze změny) |
| QC běhy, empirické | screen 74, validace 10, NEFF 9, výběr 1, holdout 5, přepočty a audit 11 |
| QC běhy, rekonciliace (LEAN ordery) | 27 |
| QC běhy, infrastruktura | 5 (+7 neplatných / bez metrik) |

**Závěr: nic k obchodování.** Žádný kandidát neprošel nezávislou validací s korekcí na počet testů. Laťka DSR
odpovídá ročnímu Sharpe ≈ 1,84 na VAL.

### 2. Nové hypotézy a výsledky (QC)
Všechny hypotézy byly předregistrované před prvním během. Sloupec gate S je podle původního AP-1.

| Hypotéza | Mechanismus | Konfig. | Nejlepší DISC Sharpe | Gate S | VAL |
|---|---|---|---|---|---|
| H082 futures carry | M25 | 8 | 0,54 (XS) | 0 | – |
| H083 low-risk market-neutral | M26 | 24 | FUT 0,66 | 0 (AP-1d: 3) | **0/3** |
| H084 sezónnost kalendářního měsíce | M27 | 18 | FUT 0,17; EQ záporné | 0 | – |
| H085 value (akcie) | M28 | 6 | −0,07 | 0 | – |
| H086 ziskovost (akcie) | M29 | 4 | 0,52 (plató 0,29) | 0 | – |
| H087 value + momentum (akcie) | C01 | 2 | 0,25 | 0 | – |
| H089 variance risk premium timing | M31 | 36 | FUT 0,63 | **4** | **0/3** |
| H090 FX seance (hodinové) | M32 | 6 | −1,42 | 0 | – |
| H091 trend zajištěný indexem (short strana) | C01 | 16 | FUT short 0,45 | 0 | – |
| H088 pre-FOMC drift | M30 | 0 | – | **BLOKOVÁNO** | – |

**Validace**

| Sada | Kandidáti | Výsledek |
|---|---|---|
| F006 (H083 FUT ×3, H023, tag AP-1d) | 4 | VAL Sharpe −0,23 / −0,29 / −0,40 / 0,19 → 0/4 |
| F007 (H089) | 3 | VAL Sharpe 0,30 / 0,22 / 0,13; appraisal ≤ 0 (jen beta) → 0/3 |

**H083 FUT po letech ve VAL** (popisně, QC YRSV1):
- 2021: −6 až −8 %;
- **2022: −9,5 až −11,1 %** (výprodej dluhopisů);
- nejlepším rokem v DISC byl 2008 (long dluhopisy / short komodity). Šlo o režim, ne o trvalou anomálii.

### 3. Nalezené a opravené vady (poctivě)

**1. Velikost market-neutral portfolií (engine SWE-1.2)**
- Počet pozic na stranu se počítal z všech instrumentů, které kdy byly v panelu (u akcií ~2 100), místo z
  aktuálně dostupných (~500).
- Na akciích s q = 0,2 proto 29 konfigurací vůbec neobchodovalo a q = 0,1 drželo ~42 % universa místo 10 %.
- Opraveno a dotčené dávky přepočteny se stejnými hashi (B014E3, B015E3, B017E3, B018E3, B019E3).
- Závěry se nezměnily (`EXECUTION_SEMANTICS.md` §9).

**2. Kritérium let v gate S (audit AP-1c)**
- Na průřezových futures se nedalo splnit. Data v QC začínají pro většinu futures až v letech 2007–2012, takže
  strop podílu kladných let byl 10/19 = 0,53 < 0,55.
- AP-1c (počítat jen roky s expozicí) jsem **zamítl**, protože odměňoval strategie, které neobchodují z vlastní
  volby (korelace 0,72).
- Nahradil jsem ho AP-1d: roky podle dostupnosti dat, nezávisle na signálu, minimálně 8 let. Je to úprava po
  výsledcích a je tak označená.
- Původní klasifikace jsou trvale uložené (`results/AP1C_AUDIT.md`, `results/gateS_AP1_snapshot_SWE11_2026-11-29.csv`).

**3. Technické**
- Limit 32 000 znaků na soubor v QC: konfigurace se teď vkládají jako indexy.
- Limit 200 znaků na statistiku: detail po letech se posílá po jednotlivých položkách.
- `pgrep` ve skriptu našel sám sebe: řešeno skriptem v souboru.
- Párování PYA podle ID přes různé verze enginu: opraveno.

**4. Anomálie H030 v roce 2012 není chyba**
- Celý výnos připadá na jediný den, 31. 12. 2012: rally po dohodě o fiskálním útesu (QC diagnostika YRSD1).

### 4. Důvody zaseknutí / co blokuje

| Položka | Důvod | Co by to odblokovalo |
|---|---|---|
| **H088 pre-FOMC drift** | Kalendář plánovaných zasedání FOMC je na www.federalreserve.gov. Tento host **není povolený v síťové konfiguraci prostředí**: všech 23 požadavků skončilo chybou `getaddrinfo ENOTFOUND www.federalreserve.gov`. Data jsem záměrně nedoplňoval z paměti. | Povolit `www.federalreserve.gov` v nastavení prostředí (Network). Potom stáhnu kalendář a test proběhne v QC. |
| **H052 FX carry** | Chybí ověřená historie úrokových sazeb v QC (od začátku programu). | Zdroj historických krátkodobých sazeb dostupný v QC. |
| **Prospektivní sledování** | Data v QC končí **2026-09-01** (QC infra běh `audit_dataend`; SPY / ES / EURUSD / VIX 2026-09-01, BTC 2026-09-02). Holdout skončil 2026-08-27, takže nové out-of-sample okno má jen pár dní. | Počkat, až QC doplní data za podzim 2026, a pak spustit předregistrované sledování finalistů. |
| **Strukturální limit QC** | Jeden uzel B-MICRO (běhy jen za sebou), max ~44 statistik po 200 znacích, 10 000 orderů na backtest, žádné exporty dat. Výzkum to zpomaluje, ale nezastavuje. | Vyšší tarif QC (není nutné). |

Mimo tyto body výzkum nic neblokuje. Nejde o zaseknutí, ale o výsledek: dosavadní rodiny strategií nepřinesly
nic, co by prošlo nezávislou validací.

### 5. Další kroky (pokračuji automaticky)
1. H088, jakmile bude povolen web Fedu.
2. Další intradenní a hodinové mechanismy a další akciové faktory z fundamentů QC.
3. Prospektivní okno, až QC doplní data.
4. Udržovat registr, čítače, checkpointy a Mozek.

### 6. Přiložené soubory
| Soubor | Obsah |
|---|---|
| `results/AP1C_AUDIT.md` | Nezávislý audit AP-1c (12 bodů, tabulky, doporučení) |
| `results/ap1c_audit_years.txt` | Přesné roční výsledky dotčených konfigurací |
| `results/ap1c_audit_detail.csv` | Tabulka 14 dotčených konfigurací |
| `results/validation_F006.txt` | Validace F006 |
| `results/validation_F007.txt` | Validace F007 |
| `results/REPORT_H082_H084_AP1c.md` | Předchozí průběžný report |
| `checkpoints/CHECKPOINT_006.md` | Checkpoint |
| `FINAL_REPORT.md` | Celková zpráva s dodatky A1–A9 |

---

# Příloha A: Nezávislý audit AP-1c
*(zdroj: `results/AP1C_AUDIT.md`)*

## Independent methodological audit of amendment AP-1c (2026-11-29)

### Evidence

**QC runs.** All runs are in project 40156751 and are recorded in `results/qc_validate_raw.txt`.
- PYA1: AP-1c re-evaluation, 14/14 configurations exactly reproduced.
- YRS1b: per-year detail.
- YRS2a / YRS2b / YRS3 / YRS4 / YRS5: stratified sample.
- All runs are VALID, and their sha matches the config list.

**Engine.** SWE-1.2, snapshot sha1 in `registry/batches/YRS_engine_sha1.txt`.

**Sample.** Seed 20261129, stored in `registry/batches/AP1C_audit.json`. 294 configurations in total:
- 14 affected configurations;
- 40 each from FUT, ETF, FX, CRY and PERP;
- 30 HR (hourly module), 20 M15 and 30 EQ.

**Local evidence (synthetic, category D, rule mechanics only).** `tests/test_ap1c.py` and
`results/ap1c_synthetic.txt`.

**Tables.** `results/ap1c_audit_tables.txt`, `results/ap1c_audit_detail.csv` and `results/ap1c_audit_years.txt`
(exact per-year numbers).

**Original record.** `results/gateS_AP1_snapshot_SWE11_2026-11-29.csv` is an immutable byte copy of the AP-1
screen. In the live screen `pass` is always AP-1; amendments live only in tag columns.

Only aggregate statistics left QC: per-configuration yearly net return, exposed days and tradable-instrument days.
No security-level data left QC.

### 1. Original results preserved (point 1)
- The original gate-S classification of every configuration is frozen in the snapshot file.
- No `pass` value was or will be changed by AP-1c.
- The 14 affected configurations were AP-1 FAIL (years criterion only) and remain AP-1 FAIL in every record.

### 2. Definitions compared (point 3)
All definitions use the registered 55 % threshold. The window is the engine's DISC window: calendar days on which
any configuration of the run has a tradable instrument.

| Name | Numerator / denominator | Status |
|---|---|---|
| ORIG | positive years / window years | AP-1 as registered |
| AP1C | positive years / years with ≥ 1 exposed day | AP-1c as registered |
| A20 | positive years with ≥ 20 exposed days / years with ≥ 20 exposed days | exposure-threshold variant |
| ELIG | positive eligible years / eligible years | proposed (AP-1d) |

**ELIG eligibility.**
- A year is eligible if it has ≥ 126 window days on which the configuration has at least `m_required` tradable
  instruments.
- A tradable instrument has a bar and a finite volatility weight, i.e. ≥ 252 bars of history.
- `m_required` (`sw_run.m_required`) is 6 for market-neutral `xs_ls` constructions, 2 × top for top-n rankings,
  and 1 otherwise.
- ELIG does **not** depend on the signal, positions or returns. It depends only on data availability.

**Missing data.** A day without a bar or without 252 bars of history is not tradable for that instrument. Years
before an instrument's data start are therefore not eligible.

**Exposure threshold.** AP-1c as registered counts one exposed day as enough. The audit shows this is the defect
(section 5).

**ELIG threshold sensitivity (T = 1 / 63 / 126 / 189 eligible days).**
- The decision is identical for all 14 configurations at every threshold.
- The only exception is the two CRY overlays: their partial first year 2015 (about 100 eligible days) drops out at
  T ≥ 126. Both fail under every threshold.

### 3. Side by side, all 14 affected configurations (point 2)
Exact per-year values are in `results/ap1c_audit_years.txt`.
- SWE-1.1 values are the original screen numbers. The PYA1 columns are the original AP-1c computation.
- SWE-1.2 values come from the leg-size-corrected engine. They are identical to SWE-1.1 for every non-market-neutral
  configuration.

| Experiment | Registry hyp. | Universe | SWE-1.1 S / py | PYA1 pya (n) | SWE-1.2 S | ORIG | AP1C | ELIG (nE) | Other criteria (SWE-1.2) |
|---|---|---|---|---|---|---|---|---|---|
| E-B002-0801 | H029 FX −1 | FX | 0.52 / 0.53 | 0.53 (15) | 0.52 | 8/15 F | 8/15 F | 8/15 F (15) | yes |
| E-B003-0798 | H023 | FUT | 0.59 / 0.42 | 0.80 (10) | 0.59 | 8/19 F | 8/10 P | 8/10 P (10) | yes |
| E-B003-0802 | H023 | FUT | 0.55 / 0.47 | 0.90 (10) | 0.55 | 9/19 F | 9/10 P | 9/10 P (10) | yes |
| E-B003-0937 | H030 | ETF | 0.58 / 0.53 | 0.71 (14) | 0.58 | 10/19 F | 10/14 P | 10/19 F (19) | yes |
| E-B003-0941 | H030 | ETF | 0.52 / 0.53 | 0.71 (14) | 0.52 | 10/19 F | 10/14 P | 10/19 F (19) | yes |
| E-B003-0945 | H030 | ETF | 0.51 / 0.53 | 0.83 (12) | 0.51 | 10/19 F | 10/12 P | 10/19 F (19) | yes |
| E-B005-0806 | H061[H020] | CRY | 1.13 / 0.50 | 0.50 (6) | 1.13 | 3/6 F | 3/6 F | 2/5 F (5) | yes |
| E-B009-0268 | H072[H020] | CRY | 1.15 / 0.50 | 0.50 (6) | 1.15 | 3/6 F | 3/6 F | 2/5 F (5) | yes |
| E-B010-1482 | H061[H064] | FX | 0.65 / 0.53 | 0.53 (15) | 0.65 | 8/15 F | 8/15 F | 8/15 F (15) | yes |
| E-B014-0025 | H076 | FUT | 0.53 / 0.47 | 0.90 (10) | **0.49** | 7/19 F | 7/10 P | 7/10 P (10) | **no** (S < 0.5 after fix) |
| E-B018-0015 | H083 | FUT | 0.74 / 0.53 | 1.00 (10) | 0.66 | 10/19 F | 10/10 P | 10/10 P (10) | yes |
| E-B018-0017 | H083 | FUT | 0.66 / 0.53 | 1.00 (10) | 0.64 | 9/19 F | 9/10 P | 9/10 P (10) | yes |
| E-B018-0019 | H083 | FUT | 0.67 / 0.47 | 0.90 (10) | 0.53 | 8/19 F | 8/10 P | 8/10 P (10) | yes |
| E-B018-0020 | H083 | FUT | 0.50 / 0.42 | 0.80 (10) | **0.47** | 7/19 F | 7/10 P | 7/10 P (10) | **no** (S < 0.5 after fix) |

Legend: P = meets the 55 % threshold, F = does not. "Other criteria" covers S ≥ 0.5, trades ≥ 100, 2× cost S > 0,
plateau ≥ 0.30 and appraisal ≥ 0.30.

### 4. Minimum-history sensitivity (point 4)
This section is descriptive sensitivity analysis, not an acceptance criterion.

All ELIG passes have exactly 10 eligible years (FUT cross-sectional constructions become feasible in 2008). Counts
of configurations passing ELIG with at least m eligible years:

| m | Passing |
|---|---|
| 5 | 7 |
| 8 | 7 |
| 10 | 7 |
| 12 | 0 |

Of these, under SWE-1.2 with all other criteria met: 5, 5, 5, 0. The decision is therefore stable for m ≤ 10, and
any m ≥ 11 rejects all of them. "12 years" cannot be met by any cross-sectional FUT construction in this data set.

### 5. Does the adjustment favour short histories, late listings or asset classes? (points 5 and 6)

**Stratified random sample** (n = 270 untagged configurations, QC runs YRS2a–YRS5):

| Stratum | n | Mean window years | Mean exposed years | Mean eligible years | Uplift AP1C − ORIG | Uplift ELIG − ORIG | FAIL→PASS on years: AP1C / ELIG |
|---|---|---|---|---|---|---|---|
| CRY | 40 | 6.0 | 5.4 | 5.0 | +0.047 | +0.015 | 6 / 6 |
| EQ | 30 | 13.0 | 12.7 | 13.0 | +0.006 | 0.000 | 1 / 0 |
| ETF | 40 | 19.0 | 18.7 | 18.9 | +0.008 | −0.001 | 0 / 0 |
| FUT | 40 | 19.0 | 18.1 | 19.0 | +0.022 | 0.000 | 2 / 0 |
| FX | 40 | 15.0 | 14.1 | 15.0 | +0.033 | 0.000 | 1 / 0 |
| HR | 30 | 7.7 | 7.6 | 7.5 | +0.005 | −0.002 | 0 / 0 |
| M15 | 20 | 8.0 | 8.0 | 8.0 | 0.000 | 0.000 | 0 / 0 |
| PERP | 40 | 2.0 | 1.9 | 2.0 | 0.000 | 0.000 | 0 / 0 |

**Decomposition** (T3, n = 278):
- corr(AP1C uplift, data-inactive years) = **0.18**;
- corr(AP1C uplift, choice-inactive years) = **0.72**;
- 37 sampled configurations have choice-inactive years (2.7 on average).

**Findings**
1. **AP-1c as registered mainly rewards strategies that are flat by choice, not data shortage.** Its uplift tracks
   years in which the instruments were tradable but the strategy held nothing.
   - Example: H030 (VIX-regime event entries, ETF). In 2004–2017 it had 1–163 exposed days a year. AP-1c lifts it
     from 10/19 to 10/14 (0.71 → pass), although every one of the 19 years was tradable. ELIG keeps 10/19 (fail).
   - The same mechanism appears in synthetic case B (`tests/test_ap1c.py`): 4 hand-picked active years give
     AP1C = 1.00 and ELIG = 0.21.
2. **ELIG changes nothing where data are complete.** Within the sample, the ELIG uplift is exactly 0 for EQ, FUT, FX,
   M15 and PERP, and ≈ 0 for ETF and HR.
   - It changes the denominator only where the configuration's data truly start later:
     - cross-sectional FUT constructions that need 6–10 instruments (feasible from 2008);
     - the partial first crypto year 2015 (< 126 tradable days because of the 252-bar warm-up).
   - The CRY effect (6 flips among 40, 2 with S ≥ 0.5) is the one asset-class-specific bias of ELIG. It removes a
     ~4-month first year. It is reported, not hidden; with T = 1 instead of 126 the partial year stays in.
3. **Consistency (point 6).** The same code path (`sw_run.year_table`, `m_required`) was applied to EQ, ETF, FUT,
   FX, CRY, PERP, HR and M15 configurations in QC. The metric is applicable everywhere; no asset class is excluded.
4. **Late-listed securities.**
   - In single-instrument configurations, the engine window already excludes years in which the universe has no
     data (synthetic case A0; engine mask `ACT.max > 0`). The original rule therefore penalises only:
     - configurations that need more instruments than the universe has;
     - configurations that need auxiliary data with a later start (hourly / 15-minute data, carry).
   - Inside U-EQ the universe is point-in-time and the window starts in 2005 for every stock configuration. EQ shows
     no data-inactive years.

### 6. Is the 55 % threshold still meaningful with a smaller denominator? (point 7)
Exact binomial probabilities of meeting ≥ 55 % positive years (`results/ap1c_synthetic.txt`):

| n years | Required | P(pass) null (p = 0.5) | P(pass) at annual SR 0.5 | P(pass) at annual SR 0.75 |
|---|---|---|---|---|
| 5 | 3/5 | 0.500 | 0.825 | 0.920 |
| 6 | 4/6 | 0.344 | 0.728 | 0.866 |
| 8 | 5/8 | 0.363 | 0.790 | 0.916 |
| 10 | 6/10 | 0.377 | 0.835 | 0.946 |
| 12 | 7/12 | 0.387 | 0.868 | 0.965 |
| 19 | 11/19 | 0.324 | 0.902 | 0.985 |

- With 10 instead of 19 years, the criterion is slightly easier to pass by chance (0.377 vs 0.324) and slightly less
  powerful.
- With 5 years it is a coin flip (0.50) and carries almost no information.
- Conclusion: 55 % stays meaningful only with a minimum number of eligible years. With ≥ 8 years the null pass rate
  stays within 0.30–0.39, the same band as the original 19-year case.
- The years criterion is a weak, secondary filter in any case. The Sharpe, plateau, appraisal and gate-V criteria
  carry the evidential weight.

### 7. FAIL→PASS counts and multiple-testing impact (point 8)
**Over the 14 affected configurations**

| Rule | Passes on years | Passes on all gate-S criteria (SWE-1.2) |
|---|---|---|
| ORIG | 0 | 0 |
| AP1C | 10 | 8 |
| A20 | 10 | – |
| ELIG | 7 | **5** (H023 ×2; H083 FUT ×3) |
| ELIG with ≥ 8 years | 7 | 5 |

- **Program-wide:** no other configuration can change, because AP-1c / ELIG can only affect configurations that fail
  on years alone. The audit enumerated that set exhaustively from the screen.
- **Effective trials.** AP-1c and ELIG add no configurations, so N_eff = 3,427 and N_raw are unchanged. The DSR
  benchmark is unchanged too.
  - It is the expected maximum Sharpe of N_eff trials: per-day SR₀ = 0.116, i.e. an **annual Sharpe of 1.84** on
    VAL. Adding 10 or 100 trials leaves it at 1.84.
- **Effect on gate V.** Up to 4 more candidates enter gate V: H083 FUT ×3, plus H023 ×1 because H023 already used 2 of
  its 3 frozen slots. The BH-FDR family grows from 103 to 107 validated candidates.
  - None of the gate-V thresholds changes.

### 8. Tagging and independence of gate V (points 9 and 10)
- Every configuration affected by the years amendment carries the tag `AP-1c` and, if promoted under the
  modification, `AP-1d`. This applies in the screen file (`ap1c`, `pass_ap1c`, `pass_ap1d`), in frozen sets, in
  validation tables and in reports.
- Gate V is unchanged: VAL Sharpe ≥ 0.40, 2× costs > 0, DSR ≥ 0.95 with program N_eff, PBO and the years-in-VAL rule.
- Passing gate S through an amendment is never presented as validation. A VAL result of an AP-1d candidate is
  reported as gate-V evidence only if it passes the unchanged gate V.

### 9. Skeptical assessment (point 11)

**Strongest argument against AP-1c (and any denominator change)**
- The change was conceived after the gate-S outcomes were known, and after seeing that an attractive candidate (H083
  FUT) failed only on this criterion. Registration before recomputation removes the *calculation* degree of
  freedom, not the *selection* degree of freedom: the analyst knew which way the change would push.
- AP-1c as registered is also mechanically biased. It turns "chose not to trade" into "not counted" and rewards
  sparse event strategies (corr 0.72; H030 ETF; synthetic case B).
- A shorter denominator weakens an already weak criterion (binomial table).
- The 126-day and `m_required` choices are further researcher degrees of freedom.

**Strongest argument for an eligibility-based correction**
- The original criterion is not a property of the strategy; it is a property of QC's data coverage.
  - For any cross-sectional FUT construction it is mechanically capped at 10/19 = 0.53 < 0.55. It cannot be met
    even by a strategy that is positive in every feasible year (H083 FUT vol/60: 10 positive of 10).
  - A criterion that no outcome can satisfy does not test the hypothesis.
- ELIG is signal-independent, so it cannot reward inactivity by choice.
- It is computable ex ante from data availability alone and applies uniformly to every universe.
- It changes exactly the cases with real data gaps: zero uplift in complete-data strata.
- It leaves every gate-V safeguard, N_eff and the DSR benchmark untouched.

### 10. Synthetic verification (point 12)
`tests/test_ap1c.py`, local, synthetic data only:

| Case | Setup | ORIG | AP1C | ELIG | As intended |
|---|---|---|---|---|---|
| A | late data start (2011) in a batch whose window starts 1999 | 0.37 F | 1.00 P | 1.00 P | yes |
| A0 | same configuration alone; the engine window starts 2011 | 1.00 | 1.00 | 1.00 | yes (no penalty exists) |
| B | tradable from 1999, trades by choice in 4 positive years | 0.21 F | **1.00 P** | 0.21 F | AP1C wrong, ELIG right |
| C | zero drift, always exposed | 0.47 | 0.47 | 0.47 | identical, as required |
| D | market-neutral needing 6 instruments, 6th listed 2008 | 0.53 F | 1.00 P | 1.00 P (nE = 10) | yes |

### 11. Recommendation

1. **Reject AP-1c as registered** (exposure-based denominator). It rewards strategies that are flat by choice, not data
   shortage. Its PYA1 results stay in the record for transparency, but they confer no status.
2. **Replace it with AP-1d** (eligibility-based, signal-independent):
   - eligible year = ≥ 126 window days with ≥ `m_required` tradable instruments;
   - at least **8 eligible years** required;
   - 55 % threshold unchanged;
   - applied uniformly; candidates tagged `AP-1d`.
   - The 8-year minimum keeps the null pass rate in the original band (section 6). The sensitivity table shows the
     decision is the same for 5–10 years.
   - This is a post-result amendment and is labelled as such. It is a correction of an infeasible criterion, not a
     new evidential claim.
3. **Consequence**
   - AP-1d gate-S passes: H083 FUT (E-B018-0015, -0017, -0019) and H023 FUT (E-B003-0798; 1 slot left, max-3 rule).
   - E-B003-0802 (H023) is excluded only by the max-3 rule.
   - H030 ETF ×3 does **not** pass. Its AP-1c pass came from choice-inactivity.
   - H076 FUT and H083 FUT E-B018-0020 fail other criteria after the leg-size fix.
   - The candidates go to an unchanged gate V on VAL 2018–2023, which includes the 2022 bond sell-off.
   - The VAL report states the AP-1d tag next to every result.
4. **H030 ETF 2012: resolved, no defect** (QC diagnostic run YRSD1, `results/qc_tests_raw.txt`).
   - The whole 2012 return of the three configurations falls on **2012-12-31**: portfolio +300 bp, all 4 index ETFs
     exposed, largest close-to-close move in the universe that day +293 bp (the fiscal-cliff rally).
   - The entry came from a VIX-regime signal at the 2012-12-28 close, so 2012 shows exactly one exposed day.
   - The +3.00 % equals the vol-scaled position (leverage up to 2× in low volatility) times the move. This is a real
     market event, not an accounting artefact.

---

# Příloha B: Roční výsledky dotčených konfigurací (QC YRS1b)
*(zdroj: `results/ap1c_audit_years.txt`)*

```
Per-year QC tables (run YRS1b): yy net_return_bp exposed_days days_with_m_required_tradable (m_required in brackets)
ELIG threshold sensitivity: eligible = days with m_required tradable instruments >= T, for T = 1 / 63 / 126 / 189

H029 FX -1 k=1.5;H=3 [m=1] S=0.52
   03:+339:120:267 04:+694:164:314 05:+258:209:312 06:-11:187:313 07:-83:220:313 08:+460:205:314 09:-225:195:313 10:+225:199:312 11:+370:178:312 12:-35:194:314 13:-114:182:312 14:-283:198:313 15:+305:174:313 16:+570:187:311 17:-146:213:312
   ORIG 8/15 | AP1C 8/15 | ELIG T=1: 8/15=0.53 | T=63: 8/15=0.53 | T=126: 8/15=0.53 | T=189: 8/15=0.53
H023 FUT +1 k=120;s=0;top=5 [m=10] S=0.59
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+345:249:252 09:+216:241:252 10:+764:236:252 11:+285:238:252 12:-19:246:254 13:+880:258:258 14:+280:258:258 15:-621:258:258 16:+668:258:258 17:+778:257:257
   ORIG 8/19 | AP1C 8/10 | ELIG T=1: 8/10=0.80 | T=63: 8/10=0.80 | T=126: 8/10=0.80 | T=189: 8/10=0.80
H023 FUT +1 k=120;s=5;top=5 [m=10] S=0.55
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+324:249:252 09:+193:241:252 10:+896:236:252 11:+90:238:252 12:+131:246:254 13:+719:258:258 14:+173:258:258 15:-562:258:258 16:+519:258:258 17:+792:257:257
   ORIG 9/19 | AP1C 9/10 | ELIG T=1: 9/10=0.90 | T=63: 9/10=0.90 | T=126: 9/10=0.90 | T=189: 9/10=0.90
H030 ETF +1 p=80;k=1;H=5 [m=1] S=0.58
   99:+0:0:252 00:+0:0:252 01:+0:0:248 02:+0:0:252 03:+0:0:252 04:-8:5:252 05:+831:34:252 06:+433:55:251 07:+1027:141:251 08:-523:113:253 09:-11:10:252 10:+331:40:252 11:-354:66:252 12:+300:1:250 13:+1805:39:252 14:+666:53:252 15:+1355:85:252 16:+960:36:252 17:+773:26:251
   ORIG 10/19 | AP1C 10/14 | ELIG T=1: 10/19=0.53 | T=63: 10/19=0.53 | T=126: 10/19=0.53 | T=189: 10/19=0.53
H030 ETF +1 p=80;k=3;H=10 [m=1] S=0.52
   99:+0:0:252 00:+0:0:252 01:+0:0:248 02:+0:0:252 03:+0:0:252 04:+403:10:252 05:+979:45:252 06:-192:73:251 07:+827:163:251 08:-381:121:253 09:-247:20:252 10:+162:50:252 11:-501:89:252 12:+300:1:250 13:+2009:49:252 14:+684:71:252 15:+893:105:252 16:+1145:50:252 17:+1623:41:251
   ORIG 10/19 | AP1C 10/14 | ELIG T=1: 10/19=0.53 | T=63: 10/19=0.53 | T=126: 10/19=0.53 | T=189: 10/19=0.53
H030 ETF +1 p=90;k=3;H=3 [m=1] S=0.51
   99:+0:0:252 00:+0:0:252 01:+0:0:248 02:+0:0:252 03:+0:0:252 04:+0:0:252 05:+372:15:252 06:+105:30:251 07:+412:67:251 08:+1235:64:253 09:+0:0:252 10:-243:28:252 11:-229:30:252 12:+300:1:250 13:+710:11:252 14:+67:32:252 15:+992:41:252 16:+681:21:252 17:+536:9:251
   ORIG 10/19 | AP1C 10/12 | ELIG T=1: 10/19=0.53 | T=63: 10/19=0.53 | T=126: 10/19=0.53 | T=189: 10/19=0.53
H061[H020] CRY +1 base=H020;H=2;tf=1;st=2 [m=1] S=1.13
   15:+807:15:100 16:+2625:63:366 17:+1030:80:365 18:-149:32:365 19:-98:43:365 20:-53:76:366
   ORIG 3/6 | AP1C 3/6 | ELIG T=1: 3/6=0.50 | T=63: 3/6=0.50 | T=126: 2/5=0.40 | T=189: 2/5=0.40
H072[H020] CRY +1 base=H020;H=2;tf=1;st=2 [m=1] S=1.15
   15:+807:15:100 16:+2661:63:366 17:+1059:80:365 18:-214:32:365 19:-98:43:365 20:-37:76:366
   ORIG 3/6 | AP1C 3/6 | ELIG T=1: 3/6=0.50 | T=63: 3/6=0.50 | T=126: 2/5=0.40 | T=189: 2/5=0.40
H061[H064] FX +1 base=H064;k=5;q=0.75;H=10;st=3 [m=1] S=0.65
   03:+1494:251:267 04:+1081:312:314 05:-25:240:312 06:-138:208:313 07:-44:238:313 08:+346:187:314 09:-27:191:313 10:-379:194:312 11:-285:230:312 12:+208:196:314 13:-141:232:312 14:+338:207:313 15:+164:248:313 16:+269:204:311 17:+54:212:312
   ORIG 8/15 | AP1C 8/15 | ELIG T=1: 8/15=0.53 | T=63: 8/15=0.53 | T=126: 8/15=0.53 | T=189: 8/15=0.53
H076 FUT +1 k=120;s=0;q=0.33 [m=6] S=0.49
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+786:249:252 09:-147:258:258 10:+443:259:258 11:+135:258:258 12:-35:257:256 13:+1452:258:258 14:+619:258:258 15:-652:259:258 16:+561:258:258 17:+527:257:257
   ORIG 7/19 | AP1C 7/10 | ELIG T=1: 7/10=0.70 | T=63: 7/10=0.70 | T=126: 7/10=0.70 | T=189: 7/10=0.70
H083 FUT +1 measure=vol;k=60;q=0.33 [m=6] S=0.66
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+1131:249:252 09:+35:258:258 10:+148:259:258 11:+740:258:258 12:+154:257:256 13:+315:258:258 14:+472:258:258 15:+407:259:258 16:+256:258:258 17:+927:257:257
   ORIG 10/19 | AP1C 10/10 | ELIG T=1: 10/10=1.00 | T=63: 10/10=1.00 | T=126: 10/10=1.00 | T=189: 10/10=1.00
H083 FUT +1 measure=vol;k=250;q=0.33 [m=6] S=0.64
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+816:249:252 09:-5:258:258 10:+3:259:258 11:+872:258:258 12:+471:257:256 13:+405:258:258 14:+620:258:258 15:+222:259:258 16:+270:258:258 17:+855:257:257
   ORIG 9/19 | AP1C 9/10 | ELIG T=1: 9/10=0.90 | T=63: 9/10=0.90 | T=126: 9/10=0.90 | T=189: 9/10=0.90
H083 FUT +1 measure=beta;k=60;q=0.33 [m=6] S=0.53
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+1702:249:252 09:-405:258:258 10:+200:259:258 11:+608:258:258 12:-181:257:256 13:+94:258:258 14:+384:258:258 15:+183:259:258 16:+259:258:258 17:+1069:257:257
   ORIG 8/19 | AP1C 8/10 | ELIG T=1: 8/10=0.80 | T=63: 8/10=0.80 | T=126: 8/10=0.80 | T=189: 8/10=0.80
H083 FUT +1 measure=beta;k=250;q=0.2 [m=6] S=0.47
   99:+0:0:0 00:+0:0:0 01:+0:0:0 02:+0:0:0 03:+0:0:0 04:+0:0:0 05:+0:0:0 06:+0:0:0 07:+0:0:0 08:+890:249:252 09:-305:258:258 10:+84:259:258 11:+548:258:258 12:+146:257:256 13:-118:258:258 14:+123:258:258 15:+462:259:258 16:-126:258:258 17:+610:257:257
   ORIG 7/19 | AP1C 7/10 | ELIG T=1: 7/10=0.70 | T=63: 7/10=0.70 | T=126: 7/10=0.70 | T=189: 7/10=0.70
```

---

# Příloha C: Tabulka 14 dotčených konfigurací (CSV)
*(zdroj: `results/ap1c_audit_detail.csv`)*

```
id,reg,u,dir,params,tags,SWE11_S,SWE11_py,SWE11_gateS,PYA1_pya,PYA1_nya,SWE12_S,ORIG,AP1C,A20,ELIG,nY,nA1,nE,pass_ORIG,pass_AP1C,pass_A20,pass_ELIG,ELIG>=5,ELIG>=8,ELIG>=10,ELIG>=12,other_crit_SWE12
E-B005-0806,H061[H020],CRY,1,base=H020;H=2;tf=1;st=2,orig14+swe12,1.13,0.5,0,0.5,6,1.13,0.5,0.5,0.4,0.4,6,6,5,0,0,0,0,0,0,0,0,yes
E-B009-0268,H072[H020],CRY,1,base=H020;H=2;tf=1;st=2,orig14+swe12,1.15,0.5,0,0.5,6,1.15,0.5,0.5,0.4,0.4,6,6,5,0,0,0,0,0,0,0,0,yes
E-B003-0937,H030,ETF,1,p=80;k=1;H=5,orig14+swe12,0.58,0.53,0,0.714,14,0.58,0.526,0.714,0.818,0.526,19,14,19,0,1,1,0,0,0,0,0,yes
E-B003-0941,H030,ETF,1,p=80;k=3;H=10,orig14+swe12,0.52,0.53,0,0.714,14,0.52,0.526,0.714,0.667,0.526,19,14,19,0,1,1,0,0,0,0,0,yes
E-B003-0945,H030,ETF,1,p=90;k=3;H=3,orig14+swe12,0.51,0.53,0,0.833,12,0.51,0.526,0.833,0.75,0.526,19,12,19,0,1,1,0,0,0,0,0,yes
E-B003-0798,H023,FUT,1,k=120;s=0;top=5,orig14+swe12,0.59,0.42,0,0.8,10,0.59,0.421,0.8,0.8,0.8,19,10,10,0,1,1,1,1,1,1,0,yes
E-B003-0802,H023,FUT,1,k=120;s=5;top=5,orig14+swe12,0.55,0.47,0,0.9,10,0.55,0.474,0.9,0.9,0.9,19,10,10,0,1,1,1,1,1,1,0,yes
E-B014-0025,H076,FUT,1,k=120;s=0;q=0.33,orig14,0.53,0.47,0,0.9,10,0.49,0.368,0.7,0.7,0.7,19,10,10,0,1,1,1,1,1,1,0,no
E-B018-0015,H083,FUT,1,measure=vol;k=60;q=0.33,orig14+swe12,0.74,0.53,0,1.0,10,0.66,0.526,1.0,1.0,1.0,19,10,10,0,1,1,1,1,1,1,0,yes
E-B018-0017,H083,FUT,1,measure=vol;k=250;q=0.33,orig14+swe12,0.66,0.53,0,1.0,10,0.64,0.474,0.9,0.9,0.9,19,10,10,0,1,1,1,1,1,1,0,yes
E-B018-0019,H083,FUT,1,measure=beta;k=60;q=0.33,orig14+swe12,0.67,0.47,0,0.9,10,0.53,0.421,0.8,0.8,0.8,19,10,10,0,1,1,1,1,1,1,0,yes
E-B018-0020,H083,FUT,1,measure=beta;k=250;q=0.2,orig14,0.5,0.42,0,0.8,10,0.47,0.368,0.7,0.7,0.7,19,10,10,0,1,1,1,1,1,1,0,no
E-B002-0801,H029,FX,-1,k=1.5;H=3,orig14+swe12,0.52,0.53,0,0.533,15,0.52,0.533,0.533,0.533,0.533,15,15,15,0,0,0,0,0,0,0,0,yes
E-B010-1482,H061[H064],FX,1,base=H064;k=5;q=0.75;H=10;st=3,orig14+swe12,0.65,0.53,0,0.533,15,0.65,0.533,0.533,0.533,0.533,15,15,15,0,0,0,0,0,0,0,0,yes
```

---

# Příloha D: Validace F006 (kandidáti AP-1d)
*(zdroj: `results/validation_F006.txt`)*

```
Hypothesis IDs are registry IDs (tools/id_map.py; configurations keep code labels, see registry/ID_MAPPING.md)
VALIDATION F006: 4 frozen candidates; N_eff (program, NEFF run) 3129, N_raw 12889; var(SR per period, DISC) 0.001039
runs: F006V_p1: OK | F006V_p1 SWE-1.2 VALIDATE cand 4 grid 24 sha e4e69226fab7 expect e4e69226fab7 vchunks 2 gchunks 1 | total 32.3s load 24.2 | n_inst 16 K 24 cand 4 | VAL 2018-01-02..2023-12-29 days 1549 ann 258.7 BH_S 0.42
NEFF: K 1874 valid 1793 neff_all 165 neff_all_0.5 68 groups 44 | K 160 valid 157 neff_all 47 neff_all_0.5 29 groups 18 | K 4339 valid 4339 neff_all 352 neff_all_0.5 172 groups 128 | K 4278 valid 4236 neff_all 405 neff_all_0.5 208 groups 116 | K 2406 valid 2364 neff_all 281 neff_all_0.5 135 groups 62
gate V pass: 0; class 4: 0; class 3: 0; class 2: 4

reg         u     d params                          sD     sV    sV2    sV3   yrs    nV    aV       p  PSR0   DSR   PBO  mxsh   exb cls failed
H023        FUT  +1 k=120;s=0;top=5               0.59   0.19   0.14   0.10   3/6   336 -0.06  0.2209  0.68  0.00  0.34  0.67  0.07 2   SV>=0.40;DSR>=0.95;PBO<=0.30;years>=4/6;maxshare<=0.5
H083        FUT  +1 measure=vol;k=250;q=0.33      0.64  -0.23  -0.26  -0.30   3/6   162 -0.10  0.6317  0.29  0.00  0.31   nan -0.34 2   SV>=0.40;SV2x>0;DSR>=0.95;PBO<=0.30;years>=4/6;maxshare<=0.5;ex-best>0
H083        FUT  +1 measure=vol;k=60;q=0.33       0.66  -0.29  -0.33  -0.38   3/6   255 -0.14  0.7186  0.24  0.00  0.31   nan -0.43 2   SV>=0.40;SV2x>0;DSR>=0.95;PBO<=0.30;years>=4/6;maxshare<=0.5;ex-best>0
H083        FUT  +1 measure=beta;k=60;q=0.33      0.53  -0.40  -0.44  -0.48   2/6   324 -0.25  0.8086  0.17  0.00  0.31   nan -0.52 2   SV>=0.40;SV2x>0;DSR>=0.95;PBO<=0.30;years>=4/6;maxshare<=0.5;ex-best>0
```

---

# Příloha E: Validace F007 (H089)
*(zdroj: `results/validation_F007.txt`)*

```
Hypothesis IDs are registry IDs (tools/id_map.py; configurations keep code labels, see registry/ID_MAPPING.md)
VALIDATION F007: 3 frozen candidates; N_eff (program, NEFF run) 3165, N_raw 12925; var(SR per period, DISC) 0.001039
runs: F007V_p1: OK | F007V_p1 SWE-1.2 VALIDATE cand 3 grid 18 sha 113834903f8d expect 113834903f8d vchunks 2 gchunks 1 | total 40.3s load 37.2 | n_inst 25 K 9 cand 1 | VAL 2018-01-02..2023-12-29 days 1509 ann 252.0 BH_S 0.56 | n_inst 16 K 9 cand 2 | VAL 2018-01-02..2023-12-29 days 1547 ann 258.4 BH_S 0.44
NEFF: K 1874 valid 1793 neff_all 165 neff_all_0.5 68 groups 44 | K 160 valid 157 neff_all 47 neff_all_0.5 29 groups 18 | K 4339 valid 4339 neff_all 352 neff_all_0.5 172 groups 128 | K 4278 valid 4236 neff_all 405 neff_all_0.5 208 groups 116 | K 2406 valid 2364 neff_all 281 neff_all_0.5 135 groups 62
gate V pass: 0; class 4: 0; class 3: 0; class 2: 3

reg         u     d params                          sD     sV    sV2    sV3   yrs    nV    aV       p  PSR0   DSR   PBO  mxsh   exb cls failed
H089        FUT  +1 p=0.5;H=60                    0.63   0.30   0.29   0.28   4/6    94 -0.00  0.1954  0.77  0.00  0.53  0.54  0.16 2   SV>=0.40;DSR>=0.95;PBO<=0.30;maxshare<=0.5
H089        ETF  +1 p=0.7;H=20                    0.57   0.22   0.20   0.19   3/6   184 -0.30  0.2954  0.70  0.00  0.71  0.57  0.12 2   SV>=0.40;DSR>=0.95;PBO<=0.30;years>=4/6;maxshare<=0.5
H089        FUT  +1 p=0.5;H=5                     0.59   0.13   0.08   0.03   3/6   640 -0.09  0.3583  0.62  0.00  0.53  0.86 -0.04 2   SV>=0.40;DSR>=0.95;PBO<=0.30;years>=4/6;maxshare<=0.5;ex-best>0
```

---

# Příloha F: Průběžný report H082–H084
*(zdroj: `results/REPORT_H082_H084_AP1c.md`)*

## SWING: průběžný report, 2026-11-29 (H082–H084 a amendment AP-1c)

Všechna čísla pocházejí z běhů v QuantConnect: projekt 40156751, okno DISC, náklady C1.
Lokální běhy sloužily jen k syntetickým testům korektnosti a nezapočítávají se jako experimenty.

### 1. Čísla

| Položka | Hodnota |
|---|---|
| Registrované konfigurace | **13 263** (COMPLETED 13 249, QUEUED 14 = B019 EQ, běží) |
| Registrované hypotézy | **H001–H084** (nové v této části: H082, H083, H084) |
| Mechanismy | **M01–M27 + C01 + X01** (nové v této části: M26 low-risk, M27 sezónnost) |
| QC běhy (A, empirické) | screen 64, validace 8, NEFF 5, výběr finalistů 1, holdout 5 |
| Kandidáti validovaní na VAL / prošlí gate V | 103 / **0** (beze změny) |
| Prošlí gate S celkem | 716 (beze změny; nové hypotézy 0) |

### 2. Nové experimenty (QC, DISC)

#### H082: futures carry (roll yield), dávka B017, E-B017-0000…0007
Carry = ln(front / druhý kontrakt) na RAW cenách. Načetl se pro 15 z 15 futures. Look-ahead test: 0 porušení.

| Varianta | DISC Sharpe | Appraisal | Gate S |
|---|---|---|---|
| XS market-neutral, q=0.33, sm 20 | 0.47 | 0.48 | ✗ (S < 0.50) |
| XS q=0.33, sm 1 | 0.46 | 0.47 | ✗ |
| XS q=0.2 | 0.22 / 0.35 | – | ✗ |
| TS long (kladný carry) | 0.15 / 0.03 | – | ✗ |
| TS short (záporný carry) | −0.06 / −0.06 | – | ✗ |

**Výsledek: 0 z 8 prošlo.** Průřezový carry vychází kladně, ale je těsně pod prahem.

#### H083: market-neutral low-risk (BAB / low-vol), dávka B018 (ETF, FUT) a B019 (EQ, běží)

| Universe | n | DISC Sharpe (rozsah) | Appraisal | Podíl kladných let | Gate S |
|---|---|---|---|---|---|
| **FUT** | 8 | **0.45 – 0.74** (všech 8 kladných) | 0.46 – 0.76 | 0.32 – 0.53 | 0/8 (kritérium let) |
| ETF | 8 | −0.14 – 0.48 | – | – | 0/8 |
| EQ | 8 | běží (B019) | | | |

Nejlepší: E-B018-0015, FUT vol k=60 q=0.33, S 0.74, appraisal 0.76, maxDD 8.4 %.

#### H084: průřezová sezónnost (Heston–Sadka), B018 a B019

| Universe | n | DISC Sharpe | Gate S |
|---|---|---|---|
| ETF | 6 | −0.54 – −0.03 | 0/6 |
| FUT | 6 | −0.18 – 0.21 | 0/6 |
| EQ | 6 | běží (B019) | |

**Sezónnost na ETF a FUT nefunguje (záporná).**

### 3. Nové zjištění: vada kritéria gate S (amendment AP-1c)

**Problém.** Kritérium „kladný výnos v ≥ 55 % let DISC“ dělí počtem všech let 1999–2017. Futures data v QC ale začínají
takto:
- ES 1998, NQ 1999;
- YM, CL, NG, ZN, ZB, 6E, 6J a obilniny 2007;
- SI a HG 2011, GC 2012, RTY 2017.

Průřezové strategie na FUT proto 9 z 19 let vůbec neobchodují. Podíl kladných let tak nemůže přesáhnout 10/19 = 0.53.
**H083 FUT má 0.53, tj. byla kladná v každém roce, kdy obchodovala.**

**Řešení.** Amendment AP-1c je registrovaný a commitnutý **předtím**, než se nová statistika spočítala:
- Kritérium let se počítá jen přes **aktivní roky** (roky s alespoň jedním dnem expozice).
- Hodnota může jen stoupnout, takže amendment umí změnit FAIL na PASS, nikdy obráceně.
- Platí jednotně pro celý program: všechny konfigurace, které splnily všechna ostatní kritéria gate S a neprošly jen
  kvůli letům. To je **14 konfigurací**: H083 FUT 4×, H029 ETF 3×, H023 FUT 2×, H028 FX, H061 CRY, H072 CRY, H061 FX,
  H076 FUT.
- Přepočet běží v QC jako běh PYA1 (připraven, odstartuje po B019). Původní statistiky screenu se musí reprodukovat
  přesně, jinak je běh neplatný.
- Kandidáti, kteří projdou jen díky AP-1c, budou všude označeni „AP-1c“.
- Gate V se nemění. DSR s efektivním počtem pokusů celého programu zůstává rozhodujícím filtrem.

### 4. Kontrola poctivosti

Ve výsledcích H083 FUT je zjevné riziko. Low-vol na futures znamená převážně **long dluhopisy a měny, short energie a
kovy**. DISC 1999–2017 byla dlouhá býčí perioda dluhopisů, takže část výsledku může být režimový artefakt. Rozhodne
okno VAL 2018–2023, které obsahuje propad dluhopisů v roce 2022 a je zatím nedotčené.

### 5. Infrastruktura

- **Kód.** x082, x083 a x084 jsou v `qc/sw_xs.py`. Loader carry je v `sw_main._carry`. Metrika aktivních let a režim
  PYA jsou v engine (`sw_lib.window_metrics`, `sw_main`). `tools/pya.py` provádí AP-1c a kontrolu reprodukce.
  Do čítačů přibyla třída „AP-1c re-evaluation“.
- **Lokální syntetické testy.** Look-ahead perturbace ukázaly 0 porušení (ETF 31 testů, FUT 19, FX 6). Engine testy
  prošly.
- **Registr.** Hypotézy H082–H084 jsou předregistrované před prvním během. Literatura L25–L27 (Frazzini–Pedersen 2014,
  Ang et al. 2006, Heston–Sadka 2008) je ověřená webovým vyhledáváním.

### 6. Další kroky (pokračuji automaticky)

1. Dokončit B019 (H083 a H084 na EQ) a zapsat je do screenu.
2. PYA1, tj. přepočet AP-1c pro 14 konfigurací. Případní noví kandidáti půjdou do freeze F006 a pak do validace na VAL
   s aktualizovaným NEFF.
3. Kandidát pro třídu ≥ 4 musí projít order-level backtestem v LEAN.
4. Další málo pokryté oblasti:
   - více EQ hypotéz;
   - hodinové a 15minutové mechanismy;
   - zajištěný short side;
   - NEFF pro novější konfigurace.

---

# Příloha G: Checkpoint 006
*(zdroj: `checkpoints/CHECKPOINT_006.md`)*

## CHECKPOINT 006 (2026-11-29)

### Counts (registry-backed; `tools/counters.py`)
| Item | Value |
|---|---|
| Configurations (all COMPLETED in QC) | 13,317 |
| Registered hypotheses | H001–H090 (H052 and H088 blocked) |
| Mechanisms | 32, plus constructions C01 and X01 |
| Frozen candidates validated on VAL | 110 |
| Passed gate V | **0** |

### Since CHECKPOINT 005
**Hypotheses and results**

| Hypothesis | Result |
|---|---|
| H082 futures carry | 0/8 |
| H083 low risk | AP-1 0/24; AP-1d admitted 3 FUT configurations → VAL 0/3, 2022 −10 % |
| H084 seasonality | 0/18 |
| H085–H087 value / profitability / value + momentum (EQ, QC fundamentals) | 0/12 |
| H089 variance-risk-premium timing | 4 gate-S passes → F007 VAL 0/3 (VAL S ≤ 0.30, appraisal ≤ 0) |
| H090 FX session seasonality | 0/6 |
| H088 pre-FOMC drift | BLOCKED (calendar host not in network allowlist) |

**Engine and methods**
- Market-neutral leg-size defect fixed (SWE-1.2); affected batches re-evaluated (E3).
- Independent audit of AP-1c (`results/AP1C_AUDIT.md`): AP-1c rejected, AP-1d adopted. The original AP-1
  classifications are preserved in an immutable snapshot.
- NEFF recomputed including H076–H087: N_eff 3,129.

**Data**
- QC data end checked (infrastructure run `audit_dataend`): last daily bars 2026-09-01 / 09-02.
- No prospective window yet (holdout ended 2026-08-27).

### Next
- Hedged short-side constructions; further intraday mechanisms.
- H088, once the FOMC calendar source is allowed.
- Prospective tracking once QC data extend materially beyond 2026-09.

---

# Příloha H: Celková zpráva programu (FINAL_REPORT, dodatky A1–A9)
*(zdroj: `FINAL_REPORT.md`)*

## SWING: multi-asset systematic swing research. Final report, session 1 (2026-11-28/29)

**Scope.** Research and simulation only. No live orders, no broker connection, no money moved.

**Data hygiene.** All computation ran inside QuantConnect. Only aggregate statistics left QC; there were no data
exports.

**Evidence vocabulary (§3.1).** Nothing in this report is "trading-ready". The best evidence level reached is
*exploratory / promising (class 3) with holdout information*.

### 1. Answer in one paragraph
- **Search.** 72 pre-registered hypotheses were tested across 13 families and 5 universes (futures, ETFs, spot FX,
  crypto spot, crypto perpetuals), long and short, from hourly to weekly bars, as **12,837 configurations** (all
  COMPLETED). The effective number of independent trials is ≈ 3,051.
- **Screen.** 693 configurations passed the DISC screen (≤ 2017; crypto ≤ 2020).
- **Validation.** 93 frozen candidates were validated on 2018–2023 (crypto 2021–2023). **None passed the
  pre-registered validation gate.** The deflated Sharpe ratio is the binding criterion: best 0.22 against a 0.95
  requirement.
- **Holdout.** A pre-registered portfolio of 6 decorrelated class-3 finalists was evaluated once on the untouched
  holdout (2024-01 .. 2026-08). P1 (equal risk) earned a **net Sharpe of 1.13 (0.87 at 2× costs), maximum drawdown
  4.6 %**, so it passes gate H. But its **appraisal ratio vs an equal-risk buy-and-hold mix of the same universes is
  only 0.06** (the benchmark mix earned Sharpe 1.34 over the same period). The holdout result is mostly market
  exposure, not demonstrated skill.
- **Overall.** No validated, diversified, alpha-generating swing portfolio was found. The evidence is a set of
  promising but statistically unproven trend-type rules (crypto and ETFs, long side), plus a strong set of negative
  results.

### 2. What was executed
| Item | Count |
|---|---|
| Hypotheses registered (`registry/hypotheses.csv`) | 72 (60 initial + 12 in Phase 5) |
| Hypotheses with executed configurations | 71 (H052 FX carry BLOCKED: no rate data) |
| Configurations COMPLETED | **12,837** (0 failed; 60 with zero trades, Sharpe undefined) |
| Of which exit-stop overlays (H061 fixed ATR stop, H072 trailing ATR stop on every event hypothesis) | 9,736 (76 %) |
| Effective trials (correlation > 0.7 clustering of DISC streams, summed over groups) | 3,051 (FUT 390, ETF 332, FX 278, CRY 165, PERP 28 at universe level) |
| QC backtests | 69, of which 68 usable; B001 run 1 produced no metrics because QC rejected its statistics (audit 2, screen and re-evaluation 56, validation 3, NEFF 5, SELECT 1, holdout 2) |
| Families (§5 A–M) | all 13 + overlay family |
| Universes | FUT 16, ETF 25, FX 9, CRY 3, PERP 2 (single-stock universe DEFERRED) |
| Directions | long 7,414 · short 5,423 |
| Timeframes | daily 12,651 · weekly + daily 81 · hourly / 4h → daily 105 (15-minute bars not tested) |
| Holding horizons | 1 – 40 sessions plus signal-driven |

**On the 10,000 target.** It was reached mainly through the two pre-registered exit-overlay hypotheses. They are
genuine, distinct exit designs (L21: stops help only under conditional persistence), but they are *variants* of
existing entries. The effective trial count (3,051) is the honest measure of search breadth.

### 3. Discovery screen (DISC, gate S of AP-1 + AP-1a)
- **Pass rate.** 693 / 12,837 (5.4 %). On synthetic random walks the same engine passes the Sharpe criterion for
  1.4–1.7 % of configurations.
- **By universe (configurations / pass):** CRY 1,874 / 398 · ETF 4,279 / 213 · FX 2,386 / 55 · FUT 4,236 / 20 ·
  PERP 62 / 7.
- **By direction:** long 667 passes, short 26. Short-side rules almost never survive.
  - The best shorts were FX range-expansion fades (registry H029, FX, Sharpe 0.75–0.77).
  - Futures overall: only 20 passes.
- **Benchmark context (AP-1a, equal-risk buy-and-hold in DISC):** ETF 0.60, FUT 0.00, FX 0.19, CRY 1.76, PERP 2.1.
  A long-only rule had to beat these through the appraisal criterion.

### 4. Validation (VAL 2018–2023; crypto 2021–2023; perpetuals 2022–2023)
| Frozen set | Candidates | Gate V pass | Class 4 | Class 3 | Class 2 | Program trials used for DSR |
|---|---|---|---|---|---|---|
| F001 (commit 0f06a2d) | 72 | 0 | 0 | 33 | 39 | N_eff 935 |
| F002 (commit 8ac0d75) | 21 | 0 | 0 | 11 | 10 | N_eff 3,051 |

**Strongest VAL performers** (all long, all class 3; `results/validation_F00*.txt`):

| Registry | Universe | Mechanism | VAL Sharpe (1× / 3× costs) | Years + | Appraisal vs BH | PSR(0) | DSR | PBO |
|---|---|---|---|---|---|---|---|---|
| H066 | CRY | multi-horizon trend agreement (10/60/250) | 1.67 / 1.45 | 3/3 | 1.48 | 1.00 | 0.20 | 0.83 |
| H004 | CRY | ADX-confirmed trend | 1.52 / 1.33 | 2/3 | 1.31 | 1.00 | 0.22 | 0.13 |
| H024 | CRY | 1–4-week momentum | 1.44 / 1.13 | 2/3 | 1.23 | 0.99 | 0.19 | 0.62 |
| H042 | CRY | daily trend + 4h breakout | 1.42 / 0.79 | 2/3 | 1.18 | 1.00 | 0.08 | 0.38 |
| H006 | CRY | higher-high / higher-low persistence | 1.31 / 0.79 | 2/3 | 1.04 | 0.99 | 0.13 | 0.18 |
| H018 | ETF | Keltner breakout | 0.52 / 0.41 | 4/6 | 0.28 | – | 0.01 | 0.02 |
| H003 / H023 / H028 | ETF | trend, cross-sectional momentum, volatility-managed TSMOM | 0.48 | 4–5/6 | 0.13–0.20 | – | ≈ 0 | 0.27–0.51 |

- **Single-test vs program-level significance.** PSR(0) ≈ 1 shows that many results would look significant as single
  tests. The DSR, which accounts for 935–3,051 effective trials, removes that significance.
- **Sensitivity (non-binding).** DSR stays ≤ 0.21 even with N = 72 (the VAL candidates only) or with
  universe-specific V[SR].

### 5. Portfolio and holdout (PP-1, `registry/portfolio_protocol.md`, `results/portfolio_FINAL_PORT2.txt`)
- **Finalists.**
  - Pool: 25 candidates (class 3, one per hypothesis × universe, chosen by DISC Sharpe).
  - Correlation pruning (> 0.60 on DISC+VAL) left 6, frozen in commit 433bff6 before the holdout:
    - crypto: H024 momentum, H064 close-location persistence, H029 range-expansion continuation;
    - ETF: H041 weekly trend + daily RSI2 pullback, H028 volatility-managed TSMOM, H046 turn-of-month.
- **Holdout runs.**
  - Run 1 was truncated at 2026-07-01, because QC `history()` stops at the algorithm time.
  - The technical re-run used identical finalists and weights; its execution note was committed before the run.

| Window | P1 S (1× / 2×) | P2 S (1× / 2×) | P1 max DD | Benchmark mix S | P1 appraisal | Average pairwise correlation |
|---|---|---|---|---|---|---|
| DISC | 1.31 / 1.17 | 1.38 / 1.26 | 4.2 % | 0.98 | 0.89 | 0.21 |
| VAL (VAL-informed selection) | 1.00 / 0.78 | 1.26 / 1.02 | 6.1 % | 0.74 | 0.68 | 0.23 |
| **HOLD 2024-01 .. 2026-08** | **1.13 / 0.87** | 0.72 / 0.42 | 4.6 % | 1.34 | **0.06** | 0.27 |

**HOLD per finalist**

| Finalist | Sharpe (1× / 2×) | Appraisal vs own-universe BH |
|---|---|---|
| H024 CRY | 0.65 / 0.43 | 0.42 |
| H064 CRY | 0.57 / 0.35 | 0.38 |
| H029 CRY | −0.07 / −0.30 | −0.33 |
| **H041 ETF** | **2.03 / 1.79** | **1.08** |
| H028 ETF | 1.56 / 1.50 | −0.18 |
| H046 ETF | 0.11 / −0.06 | −1.09 |

Benchmark buy-and-hold Sharpe in HOLD: ETF 1.84, CRY 0.51.

**Gate H (as pre-registered):** P1 passes (S > 0 at 1× and 2×).

**Skeptical review (§23):**
1. HOLD was a strong equity bull market. Equal-risk buy-and-hold of the same universes beat P1 (1.34 vs 1.13), and
   P1's alpha against that mix is ~0.
2. Only one finalist, H041, shows positive alpha in HOLD (appraisal 1.08). It is one rule out of 12,837
   configurations, and in VAL it was weak (Sharpe 0.15, appraisal −0.20).
3. Crypto finalists shrank from VAL (≈ 1.0–1.2) to HOLD (≈ 0.6) and depend on 2–3 highly correlated instruments.
4. The holdout drawdown overlap was high (0.77 on the standardised diagnostic), so diversification is weaker than the
   correlation of 0.27 suggests.
5. **Classification: every finalist stays class 3.** None passed gate V, so "class 4 with holdout support" is not
   available. Class 5–6 requires prospective data after 2026-08-27, which does not exist yet.

### 6. Robust negative results (`negative_results.md`)
- **ETF short-horizon mean reversion** (RSI2, Bollinger, pullback-in-trend, stretch, weekly trend + RSI2) is
  DISC-strong (0.6–0.9) and collapses in VAL (≤ 0.18, several negative). The edge did not persist after 2017.
- **Short side:** almost no rule survives costs and the screen in any universe. Crypto shorts on perpetuals fail even
  after funding income.
- **Futures:** 20 of 4,236 configurations passed the screen; none reached class 3.
- **Volume, price-action, failed-breakout, cross-asset and regime families:** 2–9 screen passes each, with no
  validated survivor.
- **Exit overlays** (H061 / H072): they do not rescue failing entries. Top overlay candidates validated at
  0.5–0.9 VAL Sharpe, below their bases.
- **Hourly multi-timeframe** (H042, H043, H058): positive only on crypto. Futures and FX are negative.

### 7. Process integrity (anti-cheating §24)
**Pre-registration and freezing**
- Hypotheses, the acceptance protocol (AP-1), its amendment (AP-1a, written before any metric was opened), the
  portfolio protocol (PP-1) and every batch were committed before their results. F001, F002 and FINAL were frozen
  before their evaluation runs. Commit hashes are in STATUS.md and the git log.

**Data separation**
- Screening runs never loaded validation or holdout data: history was truncated at the DISC end.
- Holdout data was loaded only by the two portfolio runs.

**Corrections disclosed**
1. QC rejected encoded statistics (B001 run 1).
2. Hypothesis labels were shifted by one from H027 on (`registry/ID_MAPPING.md`); computations were unaffected.
3. Hourly configurations had pre-2010 flat days; fixed before their metrics were opened (B011E).
4. A draft F002 ignored the max-3-per-hypothesis rule; it was discarded before it was committed or run.
5. Holdout run 1 was truncated by the QC history-time limit; a re-run was done with identical specifications.

**Reproducibility**
- B001 re-evaluated under engine SWE-1.1 reproduced SWE-1.0 exactly (0 differences over 572 configurations).
- Look-ahead perturbation tests found 0 violations: locally on all hypotheses, and inside QC on real data, one per
  hypothesis × direction × universe.

### 8. Limitations (`limitations.md`, 18 items)
Key ones:
- Equity borrow and FX financing costs are assumptions.
- The single-stock universe was not built.
- 15-minute bars were not tested.
- The crypto VAL window is short (3 years; perpetuals 2 years).
- The partially contaminated holdout for index futures and US equities is moot here: no futures finalist reached the
  holdout.
- Perpetual funding is aggregated per day.
- Hourly daily-close cut-offs are assumptions.

### 9. Continuation package
- **Resume:** `checkpoints/CHECKPOINT_003.md`.
- **Most useful next steps:**
  1. Prospective shadow tracking of the 6 finalists and of H041 / H066 once QC data extends beyond 2026-08-27.
     Frozen specifications are in `registry/frozen/FINAL.json` and `F00*.json`. This is the only route to class 5.
  2. A beta-neutral test of H041 and the crypto trend rules, i.e. trading the excess over the universe benchmark, to
     separate skill from exposure.
  3. A single-stock universe with point-in-time selection (needed for the cross-sectional reversal and volume
     families).
  4. FX carry, if a rates dataset becomes available (H052).
- **Owner reminder:** no class authorises live trading.

---
## Addendum (2026-11-29, after the owner's QC-execution clarification)

### A1. Execution architecture safeguards (`EXECUTION_SEMANTICS.md`, `results/counters.txt`)
**Where the experiments ran**
- All empirical experiments ran in QuantConnect on QC data: 12,985 configurations, all COMPLETED, all traced to VALID
  QC runs with matching configuration hashes.
- Local code was used only for synthetic, unit, look-ahead and infrastructure tests, and nothing local is counted as
  an experiment.

**Separate counters (QC runs)**

| Category | Runs |
|---|---|
| A. Empirical | screen 57, validation 4, effective-trial (NEFF) 5, finalist selection 1, holdout 3 |
| B. LEAN reconciliation | 23 |
| C. Infrastructure | 3 |
| Invalid / no metrics | 4 |
| D. Local test suites (synthetic only) | 5 |

**Parity.** Identical deterministic synthetic input, locally vs in QC: 150 / 150 configuration records identical,
and stream checksums equal to 13 significant digits (`results/parity_PARITY1.txt`).

**LEAN order-level reconciliation**
- 8 single-instrument cases with real LEAN orders: market-on-open, stop entries, protective stops, futures rolls,
  shorts.
  - Equity, ETF and crypto agree within 0.03 Sharpe (correlation 0.95–1.00).
  - **Futures are optimistic in the engine:** 0.95 vs LEAN 0.82.
- All 6 PP-1 finalists were re-run order-level on their full universes. They agree within about 0.1 Sharpe in every
  window. Online vs offline targets show 0 mismatches over about 400k instrument-days.
- **Effect on conclusions:** none (`results/reconciliation*.txt`).

### A2. Scope gaps closed (all in QC)
**Single-stock universe U-EQ**
- Built with LEAN universe selection: monthly point-in-time top 500 by dollar volume, price ≥ $5, delisted names
  included. 2,114 stocks in DISC; 2,968 for 2005–2026.
- 116 configurations of the registered EQ hypotheses.

**Correction (disclosed in `registry/ID_MAPPING.md`, `EXECUTION_SEMANTICS.md` §8)**
- The first EQ engine collected prices only while a stock was a universe member. Open positions therefore jumped
  data gaps after removal.
- The defect was found by the order-level LEAN confirmation (LEAN VAL Sharpe 0.71 vs 1.48 in the EQ engine).
- Fix: complete histories plus a general simulator guard for gaps > 10 days (no such gaps exist in the
  futures / ETF / FX / crypto data). The B012 / F003 / HOLDEQ1 numbers are superseded.

**Corrected results**
- Screen (B012E2): 20 EQ gate-S passes, all long.
- **Registry H033 (volume dry-up pullback in uptrend):**
  - DISC 0.77 (not 1.49); VAL 0.70, 0.35 at 3× costs, 5/6 years positive; appraisal 0.45; DSR 0.00; PBO 0.39.
  - Order-level LEAN on VAL 2018–23: Sharpe 0.71 vs engine 0.74 (correlation 0.998).
  - EQ holdout (contaminated: looked at under the defect first): Sharpe 0.50 (0.32 at 2× costs), **appraisal −0.34**
    against EQ buy-and-hold Sharpe 1.18.
  - Class 3, no alpha out of sample.
- **F004** (candidates new under the corrected screen: Lehmann reversal ×3, H034 ×1): 0 / 4 pass gate V. VAL Sharpe
  −0.00 … 0.29.

**15-minute timeframe**
- 401,090 regular-session 15-minute bars built in QC from minute data (ES NQ GC CL ZN SPY QQQ IWM, 2010–2017).
- 3 new pre-registered hypotheses (H073 opening-range swing breakout, H074 VWAP reclaim, H075 late-day momentum held
  overnight), 32 configurations.
- **0 gate-S passes:** the best is H074 long, Sharpe 0.58, failing appraisal and plateau.

### A3. Updated totals
| Item | Value |
|---|---|
| Registered hypotheses | 75; 74 executed (H052 FX carry still BLOCKED, no rates data) |
| Configurations completed | 12,985; effective trials ≈ 3,199 |
| Gate S | 713 pass |
| Validated candidates | 100 (F001–F004; F003 re-run as F003R2); **gate V pass 0** |
| Timeframes covered | 15-minute, hourly / 4h, daily, weekly |
| Universes | futures, ETFs, spot FX, crypto spot, perpetuals, single stocks |
| QC runs (`results/counters.txt`) | A empirical: screen 59, validation 7, NEFF 5, selection 1, holdout 5 |
| | B LEAN reconciliation: 27 |
| | C infrastructure: 4 |
| | invalid / no metrics: 5 |

**Conclusion unchanged.** No strategy passes the pre-registered validation gate. The best out-of-sample performers
are long-side trend / pullback rules whose holdout results are explained mostly by market exposure in 2024–26.
Nothing is trading-ready, and no class authorises live trading.

### A4. Open items
1. **Effective trials for the 148 EQ / 15-minute configurations** were added at raw count (conservative).
2. **Prospective tracking** of the frozen finalists needs QC data after 2026-08-27.
3. **H052 FX carry** needs a rates dataset.
4. **Order-level confirmation of H033 EQ:** done (RECEQ1b–4b). The rule does not qualify for prospective tracking
   anyway (no out-of-sample alpha).

### A5. Continued research after the progress audit (2026-11-29)
**Market-neutral / combined long-short constructions (H076–H080)**
- New constructions of existing mechanisms: 130 configurations on ETF / futures / FX / single stocks.
- **0 gate-S passes.**
  - Best: cross-sectional momentum, futures 0.53 / FX 0.54; ETF residual momentum 0.43.
  - On single stocks: market-neutral momentum 0.15, residual momentum 0.07, 52-week-high ranking −0.09.
  - The classic combined long/short TSMOM on 15 futures earns only 0.21 net in 1999–2017.
- This supports the main conclusion: the long-only survivors' performance was largely market exposure.

**Perpetual trend family (H081, both directions, actual funding)**
- 98 configurations. Shorts are all negative in DISC (2020–21).
- 3 long gate-S passes (F005), all failing validation in 2022–23 (VAL Sharpe −0.09 … 0.53, 1/2 years).

**Totals**
- 13,213 configurations; 80 of 81 registered hypotheses have executed configurations (H052 blocked).
- 103 validated candidates; **0 pass gate V**.

### Addendum A6 (2026-11-29): carry, low-risk, seasonality, fundamentals, a sizing defect and the AP-1c audit

All runs in QC project 40156751. Detailed files:
- `results/REPORT_H082_H084_AP1c.md` (interim report);
- `results/AP1C_AUDIT.md` (audit);
- `results/validation_F006.txt`;
- `EXECUTION_SEMANTICS.md` §9 (sizing defect).

**New hypotheses (pre-registered before any run).** Gate-S passes as registered (AP-1):

| Hypothesis | Mechanism | Universe | Configs | Best DISC net Sharpe | Gate S (AP-1) |
|---|---|---|---|---|---|
| H082 futures carry (TS / XS) | M25 | FUT | 8 | XS 0.54 | 0 |
| H083 market-neutral low risk (vol / beta) | M26 | FUT / ETF / EQ | 24 | FUT 0.66, EQ 0.47, ETF 0.40 | 0 |
| H084 calendar-month seasonality | M27 | FUT / ETF / EQ | 18 | FUT 0.17; EQ −0.19 … −0.92 | 0 |
| H085 value (EY / BP / combo) | M28 | EQ | 6 | −0.07 | 0 |
| H086 profitability (GP/A, ROE) | M29 | EQ | 4 | ROE q 0.1: 0.52 (plateau 0.29) | 0 |
| H087 value + momentum | C01 | EQ | 2 | 0.25 | 0 |

**Defect found and fixed (engine SWE-1.2).**
- Market-neutral legs were sized on the full panel count instead of the instruments that could be ranked that day.
  As a result, 29 EQ configurations never traded.
- B014, B015, B017, B018 and B019 were re-evaluated with the same hashes (E3).
- No conclusion changed: no affected configuration passes gate S.

**AP-1c audit.**
- AP-1c (years criterion over exposed years) is **rejected**: it rewards strategies that are flat by choice.
- It is replaced by **AP-1d**: signal-independent data eligibility, at least 8 eligible years, a post-result
  amendment labelled as such.
- AP-1d admits 5 configurations. 4 were frozen (F006, max-3 rule): H083 FUT ×3 and H023 FUT ×1.

**Validation F006** (VAL 2018–2023, unchanged gate V, N_eff 3,129 including H076–H087):

| Candidate | VAL Sharpe | 2× costs | Years + | Appraisal | Class |
|---|---|---|---|---|---|
| H023 FUT top 5, k 120 | 0.19 | 0.14 | 3/6 | −0.06 | 2 |
| H083 FUT vol 60, q 0.33 | −0.29 | −0.33 | 3/6 | −0.14 | 2 |
| H083 FUT vol 250, q 0.33 | −0.23 | −0.26 | 3/6 | −0.10 | 2 |
| H083 FUT beta 60, q 0.33 | −0.40 | −0.44 | 2/6 | −0.25 | 2 |

- Descriptive VAL years for H083 FUT (QC YRSV1): 2021 −6 to −8 %, **2022 −9.5 to −11.1 %**.
- The DISC edge (best year 2008) was the long-bond / short-commodity regime. It reversed in the 2021–22 bond
  sell-off.

**Totals**
- 13,275 configurations; 87 registered hypotheses (H052 blocked); 29 mechanisms plus constructions C01 and X01.
- 107 validated candidates; **0 pass gate V**. Nothing is tradable.

### Addendum A7 (2026-11-29): variance-risk-premium timing (H089); pre-FOMC drift (H088) blocked

**H088 pre-FOMC drift (M30): BLOCKED.**
- The official FOMC calendar (www.federalreserve.gov) is not reachable from this environment's network allowlist.
- The dates were deliberately not reconstructed from memory. No configuration was run.

**H089 variance-risk-premium timing (M31; B021, 36 configurations).**
- Signal: VIX² minus 21-day realised variance of the index, percentile-ranked over 750 days.
- Gate S (AP-1, no amendment): **4 passes**, all on the long side.
  - FUT: p 0.5, H 60: S 0.63, appraisal 0.66; p 0.5, H 5: S 0.59.
  - ETF: p 0.7, H 20: S 0.57; p 0.7, H 5: S 0.53.
- The short-side control is negative throughout (S −0.23 … −0.75), consistent with the mechanism.
- **Validation F007** (VAL 2018–2023, N_eff 3,129 + 36 conservatively): **0/3 pass gate V**.
  - VAL Sharpe 0.30 / 0.22 / 0.13; appraisal −0.00 / −0.30 / −0.09; DSR 0.00.
  - In VAL the timing adds no alpha over holding the index: what remains is beta.

**Totals**
- 13,311 configurations; 89 registered hypotheses (H052 and H088 blocked); 31 mechanisms.
- 110 validated candidates; **0 pass gate V**.

### Addendum A8 (2026-11-29): FX trading-session seasonality (H090, hourly)
- **Mechanism.** M32, after Breedon–Ranaldo 2013: short a pair while its base currency's home session is open, long
  while the quote currency's is open.
- **Setup.** Fixed UTC windows; OANDA hourly bars 2010–2017; B022, 6 configurations.
- **Result: 0/6.**
  - Hypothesised sign: DISC net Sharpe −3.05 … −3.84.
  - Mirror control: −1.42 … −1.81.
  - With equal costs, the gross effect of the hypothesised sign is negative: (net₊ − net₋)/2 < 0. The published
    pattern did not hold in 2010–2017 on these data.
  - 2–4 transactions per day make every variant strongly negative after costs.
- **Totals.** 13,317 configurations; 90 registered hypotheses (2 blocked); 32 mechanisms; 110 validated; **0 pass
  gate V**.

### Addendum A9 (2026-11-29): index-hedged time-series momentum (H091, hedged short side)
- **Construction.** C01 on M01. Each instrument trades its own k-day trend sign. Every open position is hedged by an
  equal-risk opposite position in the index instrument (SPY / ES). B023, 16 configurations.
- **Result: 0/16 pass gate S.**
  - Best: FUT short-hedged (short trend, long ES), DISC net Sharpe 0.29 / 0.40 / 0.43 / 0.45 (k 20 / 60 / 120 / 250),
    appraisal up to 0.45. Below the 0.50 threshold.
  - The equal-risk hedge is not beta-neutral, so part of this is long-ES drift.
  - FUT long-hedged: −0.25 … −0.44. ETF both sides: −0.04 … −0.26.
- **Conclusion.** Hedging the market drift does not reveal a usable short-side trend edge in these universes.
- **Totals.** 13,333 configurations; 91 registered hypotheses (2 blocked); 32 mechanisms plus constructions; 110
  validated; **0 pass gate V**.
