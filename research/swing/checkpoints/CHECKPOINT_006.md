# CHECKPOINT 006 (2026-11-29)

## Counts (registry-backed; `tools/counters.py`)
| Item | Value |
|---|---|
| Configurations (all COMPLETED in QC) | 13,317 |
| Registered hypotheses | H001–H090 (H052 and H088 blocked) |
| Mechanisms | 32, plus constructions C01 and X01 |
| Frozen candidates validated on VAL | 110 |
| Passed gate V | **0** |

## Since CHECKPOINT 005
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

## Next
- Hedged short-side constructions; further intraday mechanisms.
- H088, once the FOMC calendar source is allowed.
- Prospective tracking once QC data extend materially beyond 2026-09.
