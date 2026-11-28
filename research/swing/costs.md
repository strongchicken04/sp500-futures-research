# Cost model C1 (pre-registered 2026-11-28, before any strategy result)

Implemented in `qc/sw_run.py::cost_of`. Costs are a fraction of traded notional per side, plus a holding cost per
day on held notional. The multipliers **0.5× (optimistic) / 1× (base) / 1.5× / 2× (conservative) / 3× (severe)** scale
the whole cost stream. Zero-cost and mid-price fills are never used: base costs are always charged.

| Class | Per side (base) | Holding cost | Basis (labelled estimates) |
|---|---|---|---|
| Index futures ES NQ YM | 1.0 bp | rolls 4/yr × round trip | About 1 tick of spread and slippage (ES 0.25 pt ≈ 0.5 bp at 5,000) plus commission and exchange fees (≈ $2.5/side on > $200k notional). |
| RTY | 1.5 bp | 4 rolls/yr | Wider spread |
| ZN ZB 6E 6J | 1.0 bp | 4 rolls/yr | 1 tick ≈ 0.5–1 bp |
| GC SI HG CL | 2.0 bp | GC 6, SI 5, HG 5, CL 12 rolls/yr | |
| NG | 4.0 bp | 12 rolls/yr | Thin back months, gappy |
| ZC ZS ZW | 3.0 bp | 5–6 rolls/yr | |
| ETFs: SPY QQQ IWM DIA | 1.5 bp | shorts: borrow 0.5 %/yr | Spread ≈ 0.3 bp plus slippage and market impact for retail size |
| Other ETFs (sectors, bonds, GLD, SLV, EEM, EFA, HYG, LQD, SHY) | 3.0 bp | shorts: borrow 0.5 %/yr | |
| USO UNG FXI | 5.0 bp | shorts: borrow 0.5 %/yr | |
| Spot FX majors | 1.0 bp | financing / swap 0.5 %/yr either side | Swap rates are not in the data (assumption) |
| EURJPY, EURGBP | 1.5 bp | 0.5 %/yr | |
| USDCZK | 5.0 bp | 0.5 %/yr | Not in the U-FX screen universe |
| Crypto spot (Coinbase) | 15 bp | none (long only) | Taker fees 5–60 bp depending on tier, plus spread |
| Crypto perpetuals | 5 bp | funding from QC MarginInterestRate data | Engine version 2 (deferred) |

**Notes.**
- **Futures rolls.** The back-adjusted continuous series removes roll gaps from returns. The cost of rolling a held
  position is charged as (rolls per year × 2 × per-side cost / 252) per day held.
- **Assumptions with no data.** The equity borrow and FX financing figures are assumptions, not data. Results for
  short ETFs and for FX are reported with the 2× and 3× scenarios, and a hypothesis whose edge exists only at base cost
  is not accepted (gate S requires net Sharpe > 0 at 2×).
- **Market impact.** It is not modelled beyond the per-side figures. Capacity is assessed separately in Phase 7.
