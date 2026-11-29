# Gate-S snapshot (AP-1 + AP-1a, engine SWE-1.1), 2026-11-29

`gateS_AP1_snapshot_SWE11_2026-11-29.csv` is a byte copy of `results/screen_DISC.csv` as committed before:
- any AP-1c statistic was used;
- the market-neutral leg-size fix (SWE-1.2) was applied.

**Rules for this file**
- It is the permanent record of the original gate-S classifications and is never edited.
- In the live screen file, `pass` is always AP-1 (+AP-1a) and is never altered by AP-1c.
- AP-1c lives only in the separate columns `ap1c` and `pass_ap1c`.
