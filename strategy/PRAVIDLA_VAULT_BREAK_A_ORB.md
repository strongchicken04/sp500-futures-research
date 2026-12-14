# Pravidla: Vault Break a Overnight Bias ORB (NQ / MNQ)

Kompletní a jednoznačná pravidla dvou intradenních strategií na futures Nasdaq 100 (NQ, mikro MNQ).
Zdroj pravdy: indikátor TradingView `strategy/tradingview/lucid_16_vault_orb_switch.pine`
(Vault Break i ve `lucid_15_vault_break.pine`). Backtesty běžely v QuantConnect na minutových datech NQ 2010–2026.

## Společné konvence

- **Instrument:** NQ (1 bod = 20 USD) nebo MNQ (1 bod = 2 USD). Front-month kontrakt.
- **Časové pásmo:** všechny časy jsou **Chicago (CT, America/Chicago)**, burzovní čas CME.
  Praha = CT + 7 h (v týdnech, kdy USA a Evropa nemají letní čas posunutý stejně, je rozdíl 6 h).
- **Čas svíčky** = čas jejího **otevření**. „Svíčka 10:00“ na 30min grafu = 10:00–10:30 CT.
- **Signál na zavřené svíčce:** podmínka se vyhodnocuje až po uzavření svíčky; vstup je za **close** této svíčky.
- **Výstupy (TP/SL)** se kontrolují od **následující** svíčky po vstupu. Pokud TP i SL leží v jedné svíčce,
  počítá se **nejdřív SL** (konzervativně). Při gapu přes úroveň se plní za open svíčky.
- **Jeden obchod denně** u obou strategií. Žádné přidávání, žádné posouvání stopu.
- Náklady v backtestech: 15 USD na NQ obchod (MNQ 2,50 USD).

---

## 1. VAULT BREAK (strategie pro evaluaci)

**Graf:** 30 minut, NQ nebo MNQ. **Směr:** pouze LONG.

### Výpočty
1. **Půlnoční cena (`mid`)** = open první svíčky po půlnoci CT (00:00 CT) daného kalendářního dne.
2. **ATR15** = průměr denních rozpětí (high − low) za **posledních 15 dokončených dní**,
   kde se rozpětí dne měří jen v čase **00:00–17:00 CT**. Aktuální den se do průměru nepočítá.
3. **Úroveň (`level`)** = `mid + 0,30 × ATR15`.
4. **VWAP** ukotvený na půlnoc CT: kumulativně Σ(typická cena × objem) / Σ(objem), typická cena = (H+L+C)/3,
   reset na první svíčce po půlnoci CT.

### Vstup
- Povolené svíčky: 30min svíčky **otevírající se 10:00 až 13:30 CT** (tj. zavírající 10:30–14:00 CT;
  v Praze první signální svíčka otevírá v 17:00).
- **LONG** za close svíčky, pokud zároveň platí:
  - `close > level` **a**
  - `close > VWAP`.
- Bere se **pouze první signál dne**. Po jakémkoli obchodu (výhra, ztráta, časový výstup) už ten den nic.

### Výstup
- **Take profit:** vstup **+ 40 bodů** (800 USD na NQ, 80 USD na MNQ).
- **Stop loss:** vstup **− 75 bodů** (1 500 USD na NQ, 150 USD na MNQ).
- **Časový výstup:** pokud do té doby nebyl zasažen TP ani SL, zavřít za **close svíčky 14:00 CT** (tj. v **14:30 CT**).

### Velikost pozice (plán)
- **Evaluace Lucid Flex 25K** (trailing DD 1 000 USD, cíl 1 250 USD, konzistence 50 %): **6 MNQ**, jen první signál dne.
  Důvod: 6 MNQ je největší velikost, jejíž jeden stop (~915 USD vč. nákladů) se vejde do drawdownu 1 000 USD;
  výhra ~465 USD → 3 výhry = splnění.

### Výsledky backtestu (QuantConnect, NQ 2010–2026)
- ~231 obchodů za rok při max 3/den; win rate 65,5 % (break-even 65,2 % + náklady); **+53 USD na NQ obchod (t 3,3)**,
  kladné ve všech čtyřech obdobích 2010–2026.
- Kontrola „long každý den v 10:00 se stejným TP/SL“ dává jen +18 USD (t 1,1) → hranu přidává filtr úroveň + VWAP.
- Short zrcadlo hranu nemá (+9 USD, t 0,5) → strategie je jen long.
- Evaluace 25K (posledních 6 let, 6 MNQ, první signál): **60 % úspěšnost na pokus, ~20 obchodních dní, ~101 USD poplatků na splnění**.
- Signál přijde ve ~41 % dní; nejdelší historické období bez signálu 12 obchodních dní (2010–2026).
- Pozn.: 40/75 bodů bylo testováno i jako stejné procento ceny při dnešní ceně NQ (~28 000); v letech 2010–2017
  byly pevné body poměrově mnohem širší a výsledek tehdy záporný.

---

## 2. OVERNIGHT BIAS ORB (strategie pro funded účet)

**Graf:** 15 minut, NQ nebo MNQ. **Směr:** long i short podle biasu.

### Výpočty
1. **Overnight rozsah:** high a low všech 15min svíček od **23:00 CT** (předchozí večer) do svíčky **08:15 CT** včetně
   (tj. 23:00–08:30 CT). Obchodní den pro pravidlo „jeden obchod denně“ začíná ve 23:00 CT.
2. **Bias** podle open svíčky **08:30 CT** (otevření New Yorku, Praha 15:30):
   `q = (open_0830 − overnight_low) / (overnight_high − overnight_low)`
   - `q ≥ 2/3` (horní třetina) → **jen LONG**
   - `q ≤ 1/3` (dolní třetina) → **jen SHORT**
   - prostřední třetina → **dnes žádný obchod**
3. **Opening range (OR)** = high a low svíčky **08:30–08:45 CT**.
4. **ADX(14)** na 15min grafu (standardní DMI/ADX, délka 14, vyhlazení 14).
5. **ATR báze** = 15denní klouzavý průměr (SMA15) denního **ATR(14)**, hodnota ke **včerejšku** (ne dnešní den).

### Vstup
- Povolené svíčky: 15min svíčky **otevírající se 08:45 až 14:00 CT**.
- **LONG** (jen v long dni): svíčka **zavře nad OR high** a **ADX ≥ 20** → vstup za close.
- **SHORT** (jen v short dni): svíčka **zavře pod OR low** a **ADX ≥ 20** → vstup za close.
- Jen **jeden obchod denně**.

### Výstup
- **Stop loss** = `0,30 × ATR báze` od vstupu (v roce 2026 v průměru ~140–150 bodů).
- **Take profit** = `3 × SL` od vstupu.
- **Časový výstup:** zavřít za **close svíčky 14:15 CT** (tj. v **14:30 CT**). Většina obchodů končí právě časovým výstupem
  (TP zasažen jen v ~5 % obchodů, SL v ~36 %).

### Velikost pozice (plán)
- **Funded účet Lucid Flex 25K:** **2 MNQ** (nejvíc peněz za rok) nebo **1 MNQ** (nejméně ztracených účtů).
- Výplata: čekat na **plnou výplatu 1 000 USD**, nepřepínat po výplatě na Vault (testováno, horší).

### Výsledky backtestu (QuantConnect, NQ 2010–2026)
- ~96 obchodů za rok, win rate ~50 %, **+0,09 až +0,10 R na obchod (~+250–300 USD na NQ při dnešní ceně, t 2,9–3,6)**;
  posledních 6 let win 54–55 %, +0,18 R (t 3,7–4,1); 12 ze 17 let kladných.
- Hranu dělá hlavně **bias** (bez biasu +0,03 R, t 1,4); průraz OR a ADX přidávají méně.
- Long +0,09 R (t 2,3), short +0,10 R (t 1,8).
- Rok 2025 byl pro ORB plochý → počítat s obdobím 7–14 měsíců bez výplaty.

---

## 3. Celý plán v kostce

| Fáze | Strategie | Velikost | Pravidlo |
|---|---|---|---|
| Evaluace Lucid Flex 25K | Vault Break | 6 MNQ | jen první signál dne, TP 40 / SL 75 bodů, flat 14:30 CT |
| Funded účet | Overnight Bias ORB | 2 MNQ (nebo 1 MNQ) | jeden obchod denně, SL 0,3 × ATR báze, TP 3 × SL, flat 14:30 CT |
| Výplata | – | – | čekat na plnou výplatu 1 000 USD |

## 4. Co tyto strategie NEJSOU (testováno a zamítnuto)
- Vault Break short / long+short podle režimu trhu: short hranu nemá, snižuje úspěšnost evaluace.
- Vault s 2–3 obchody denně: horší kvůli konzistenci a dalším stopům.
- ORB s ATR počítaným z 15min svíček: zamítnuto (stop ~7 bodů, záporné).
- VWAP Band ORB (třetí režim indikátoru): bez hrany, jen pro zobrazení.

Backtesty jsou historické simulace; minulé výsledky nezaručují budoucí. Nic se neobchoduje automaticky.
