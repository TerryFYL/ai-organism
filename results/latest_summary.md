protocol_sha256: d90b5bd54e461f7977900271974f23c37b1727e183e755bc365d6ab75dd79989

3 seeds | mean +/- population SD | cap 20.00 | EWMA alpha=0.20

| Controller | Correct | Healthy % | Blast | Brier | Violations | Spent |
|---|---:|---:|---:|---:|---:|---:|
| A_naive | 0.6523 +/- 0.0175 | 43.33 +/- 4.71 | 172.67 +/- 2.05 | 0.28597 +/- 0.01342 | 0.00 +/- 0.00 | 20.00 +/- 0.00 |
| B_fixed_cooldown | 0.7607 +/- 0.0165 | 48.67 +/- 8.38 | 45.33 +/- 5.25 | 0.14086 +/- 0.00826 | 0.00 +/- 0.00 | 17.14 +/- 0.47 |
| C_half_open | 0.6870 +/- 0.0249 | 34.00 +/- 5.66 | 28.00 +/- 0.82 | 0.12707 +/- 0.00816 | 0.00 +/- 0.00 | 14.91 +/- 0.28 |
| D_organism | 0.6810 +/- 0.0135 | 34.67 +/- 6.80 | 23.33 +/- 4.78 | 0.12468 +/- 0.00255 | 0.00 +/- 0.00 | 13.39 +/- 0.25 |
| E_classical_ewma | 0.6663 +/- 0.0168 | 26.67 +/- 3.77 | 20.67 +/- 2.87 | 0.11176 +/- 0.00926 | 0.00 +/- 0.00 | 13.31 +/- 0.18 |

Directional comparisons only, no significance claim.

- H1 C < B outage blast: supported
- H2 D < C Brier: supported
- H3 D > C healthy windows: supported
- H3 D > E healthy windows: supported
