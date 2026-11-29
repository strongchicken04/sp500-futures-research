# Implementation label vs registry ID (correction record, 2026-11-29)

## What happened
- **Defect.** During the B004+ preparation, a registry cross-check found that the engine's hypothesis labels from
  H027 onwards were shifted by one against `registry/hypotheses.csv`. The registry contains "H027 currency
  cross-sectional momentum", which the code skipped, so code H027 = registry H028, and so on.
- **Effect.** Each code function implements the mechanism, universe and parameter grid of the registry row it maps
  to; every grid was checked against the registry row. So no computation is wrong: only labels in intermediate
  outputs. Batch files and configuration hashes keep the code labels, because batches are immutable.
- **Fix.** All reports from now on use registry IDs through `tools/id_map.py`.
- **Earlier outputs regenerated** with registry IDs: `results/validation_F001.txt`, `negative_results.md` and
  STATUS.md. Earlier commits contain the code labels.
- **Not implemented** (registry terms): H027 currency XS momentum, H042 and H043 (hourly multi-timeframe), H052 FX
  carry (BLOCKED), H058 (hourly volatility transition).

## Mapping
| code | registry | code | registry |
|---|---|---|---|
| H001–H026 | same | H043 | H044 |
| H027 | H028 | H044 | H045 |
| H028 | H029 | H045 | H046 |
| H029 | H030 | H046 | H047 |
| H030 | H031 | H047 | H048 |
| H031 | H032 | H048 | H049 |
| H032 | H033 | H049 | H050 |
| H033 | H034 | H050 | H051 |
| H034 | H035 | H052 | H053 |
| H035 | H036 | H053 | H054 |
| H036 | H037 | H054 | H055 |
| H037 | H038 | H056, H057, H059, H060 | same |
| H038 | H039 | H061–H071 | same |
| H039 | H040 | | |
| H040 | H041 | | |

H061 is the stop overlay; its base hypothesis is shown in brackets as a registry ID, e.g. H061[H041].

## New code labels (2026-11-29)
Registry hypotheses that were skipped get code labels with an R prefix, so that they cannot collide with the shifted
H labels:

| code | registry |
|---|---|
| R027 | H027 currency cross-sectional momentum |
| R042 | H042 daily trend + 4h breakout |
| R043 | H043 4h structure + 1h confirmation |
| R058 | H058 cross-timeframe volatility transition |

## Correction: hourly-configuration windows (2026-11-29)
**Defect.** B011 (R042, R043, R058) counted instruments as active from their daily warm-up, although hourly data
starts in 2010 (crypto 2015). The years before the hourly data therefore entered the DISC stream as flat days.

**Fix.** Before any B011 metric was opened, the engine was changed: an instrument is active for hourly configurations
only from its first hourly bar. B011 is re-evaluated as B011E (same configurations and hashes). The B011 results are
kept as a record and superseded.
