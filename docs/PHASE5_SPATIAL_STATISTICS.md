# Phase 5 — Spatial Autocorrelation and Hotspot Analysis

Implemented in [weights.py](../src/bengaluru_gis/spatial_statistics/weights.py) and [hotspots.py](../src/bengaluru_gis/spatial_statistics/hotspots.py).

## Observed Results (`spatial_stats_b5a7cb1f64f35002`, n = 1,929 eligible cells, 9,999 permutations, seed 2703)

### Global Moran's I (`p = 0.0001` across all variables)

| Variable | Queen Moran's I (3 islands) | Rook Moran's I (6 islands) |
|---|---:|---:|
| `ae_built_delta` | `0.4062` | `0.4482` |
| `s2_built_delta` | `0.4492` | `0.4954` |
| `mean_embedding_angle` | `0.5481` | `0.5898` |
| `anomaly_diff_c` | `0.5625` | `0.6261` |

### Local Getis-Ord Gi* (Binary Queen + Focal Cell, BY FDR `q = 0.05`)

- `mean_embedding_angle`: **27 hotspots**, **11 coldspots** surviving BY FDR (`m = 1,929`).
- `ae_built_delta`, `s2_built_delta`, `anomaly_diff_c`: **0** cells surviving strict BY FDR `q = 0.05` (minimum permutation `p = 0.0001` with 9,999 permutations).
