# SWING: souhrnný report 2026-11-29 (vše od posledního reportu + důvody zaseknutí)

Všechny empirické výsledky pocházejí z QuantConnect (projekt 40156751). Lokálně běžely pouze syntetické testy
korektnosti; ty nejsou důkazem o strategii. Zdrojové soubory jsou uvedené v závorkách.

## 1. Stav v číslech (`tools/counters.py`, registr)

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

## 2. Nové hypotézy a výsledky (QC)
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

## 3. Nalezené a opravené vady (poctivě)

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

## 4. Důvody zaseknutí / co blokuje

| Položka | Důvod | Co by to odblokovalo |
|---|---|---|
| **H088 pre-FOMC drift** | Kalendář plánovaných zasedání FOMC je na www.federalreserve.gov. Tento host **není povolený v síťové konfiguraci prostředí**: všech 23 požadavků skončilo chybou `getaddrinfo ENOTFOUND www.federalreserve.gov`. Data jsem záměrně nedoplňoval z paměti. | Povolit `www.federalreserve.gov` v nastavení prostředí (Network). Potom stáhnu kalendář a test proběhne v QC. |
| **H052 FX carry** | Chybí ověřená historie úrokových sazeb v QC (od začátku programu). | Zdroj historických krátkodobých sazeb dostupný v QC. |
| **Prospektivní sledování** | Data v QC končí **2026-09-01** (QC infra běh `audit_dataend`; SPY / ES / EURUSD / VIX 2026-09-01, BTC 2026-09-02). Holdout skončil 2026-08-27, takže nové out-of-sample okno má jen pár dní. | Počkat, až QC doplní data za podzim 2026, a pak spustit předregistrované sledování finalistů. |
| **Strukturální limit QC** | Jeden uzel B-MICRO (běhy jen za sebou), max ~44 statistik po 200 znacích, 10 000 orderů na backtest, žádné exporty dat. Výzkum to zpomaluje, ale nezastavuje. | Vyšší tarif QC (není nutné). |

Mimo tyto body výzkum nic neblokuje. Nejde o zaseknutí, ale o výsledek: dosavadní rodiny strategií nepřinesly
nic, co by prošlo nezávislou validací.

## 5. Další kroky (pokračuji automaticky)
1. H088, jakmile bude povolen web Fedu.
2. Další intradenní a hodinové mechanismy a další akciové faktory z fundamentů QC.
3. Prospektivní okno, až QC doplní data.
4. Udržovat registr, čítače, checkpointy a Mozek.

## 6. Přiložené soubory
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
