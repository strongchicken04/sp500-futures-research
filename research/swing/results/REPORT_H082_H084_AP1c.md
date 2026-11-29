# SWING: průběžný report, 2026-11-29 (H082–H084 a amendment AP-1c)

Všechna čísla pocházejí z běhů v QuantConnect: projekt 40156751, okno DISC, náklady C1.
Lokální běhy sloužily jen k syntetickým testům korektnosti a nezapočítávají se jako experimenty.

## 1. Čísla

| Položka | Hodnota |
|---|---|
| Registrované konfigurace | **13 263** (COMPLETED 13 249, QUEUED 14 = B019 EQ, běží) |
| Registrované hypotézy | **H001–H084** (nové v této části: H082, H083, H084) |
| Mechanismy | **M01–M27 + C01 + X01** (nové v této části: M26 low-risk, M27 sezónnost) |
| QC běhy (A, empirické) | screen 64, validace 8, NEFF 5, výběr finalistů 1, holdout 5 |
| Kandidáti validovaní na VAL / prošlí gate V | 103 / **0** (beze změny) |
| Prošlí gate S celkem | 716 (beze změny; nové hypotézy 0) |

## 2. Nové experimenty (QC, DISC)

### H082: futures carry (roll yield), dávka B017, E-B017-0000…0007
Carry = ln(front / druhý kontrakt) na RAW cenách. Načetl se pro 15 z 15 futures. Look-ahead test: 0 porušení.

| Varianta | DISC Sharpe | Appraisal | Gate S |
|---|---|---|---|
| XS market-neutral, q=0.33, sm 20 | 0.47 | 0.48 | ✗ (S < 0.50) |
| XS q=0.33, sm 1 | 0.46 | 0.47 | ✗ |
| XS q=0.2 | 0.22 / 0.35 | – | ✗ |
| TS long (kladný carry) | 0.15 / 0.03 | – | ✗ |
| TS short (záporný carry) | −0.06 / −0.06 | – | ✗ |

**Výsledek: 0 z 8 prošlo.** Průřezový carry vychází kladně, ale je těsně pod prahem.

### H083: market-neutral low-risk (BAB / low-vol), dávka B018 (ETF, FUT) a B019 (EQ, běží)

| Universe | n | DISC Sharpe (rozsah) | Appraisal | Podíl kladných let | Gate S |
|---|---|---|---|---|---|
| **FUT** | 8 | **0.45 – 0.74** (všech 8 kladných) | 0.46 – 0.76 | 0.32 – 0.53 | 0/8 (kritérium let) |
| ETF | 8 | −0.14 – 0.48 | – | – | 0/8 |
| EQ | 8 | běží (B019) | | | |

Nejlepší: E-B018-0015, FUT vol k=60 q=0.33, S 0.74, appraisal 0.76, maxDD 8.4 %.

### H084: průřezová sezónnost (Heston–Sadka), B018 a B019

| Universe | n | DISC Sharpe | Gate S |
|---|---|---|---|
| ETF | 6 | −0.54 – −0.03 | 0/6 |
| FUT | 6 | −0.18 – 0.21 | 0/6 |
| EQ | 6 | běží (B019) | |

**Sezónnost na ETF a FUT nefunguje (záporná).**

## 3. Nové zjištění: vada kritéria gate S (amendment AP-1c)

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

## 4. Kontrola poctivosti

Ve výsledcích H083 FUT je zjevné riziko. Low-vol na futures znamená převážně **long dluhopisy a měny, short energie a
kovy**. DISC 1999–2017 byla dlouhá býčí perioda dluhopisů, takže část výsledku může být režimový artefakt. Rozhodne
okno VAL 2018–2023, které obsahuje propad dluhopisů v roce 2022 a je zatím nedotčené.

## 5. Infrastruktura

- **Kód.** x082, x083 a x084 jsou v `qc/sw_xs.py`. Loader carry je v `sw_main._carry`. Metrika aktivních let a režim
  PYA jsou v engine (`sw_lib.window_metrics`, `sw_main`). `tools/pya.py` provádí AP-1c a kontrolu reprodukce.
  Do čítačů přibyla třída „AP-1c re-evaluation“.
- **Lokální syntetické testy.** Look-ahead perturbace ukázaly 0 porušení (ETF 31 testů, FUT 19, FX 6). Engine testy
  prošly.
- **Registr.** Hypotézy H082–H084 jsou předregistrované před prvním během. Literatura L25–L27 (Frazzini–Pedersen 2014,
  Ang et al. 2006, Heston–Sadka 2008) je ověřená webovým vyhledáváním.

## 6. Další kroky (pokračuji automaticky)

1. Dokončit B019 (H083 a H084 na EQ) a zapsat je do screenu.
2. PYA1, tj. přepočet AP-1c pro 14 konfigurací. Případní noví kandidáti půjdou do freeze F006 a pak do validace na VAL
   s aktualizovaným NEFF.
3. Kandidát pro třídu ≥ 4 musí projít order-level backtestem v LEAN.
4. Další málo pokryté oblasti:
   - více EQ hypotéz;
   - hodinové a 15minutové mechanismy;
   - zajištěný short side;
   - NEFF pro novější konfigurace.
