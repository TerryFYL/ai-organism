protocol_sha256: d90b5bd54e461f7977900271974f23c37b1727e183e755bc365d6ab75dd79989

30 seeds | mean +/- population SD | cap 20.00 | EWMA alpha=0.20

| Controller | Correct | Healthy % | Blast | Brier | Violations | Spent |
|---|---:|---:|---:|---:|---:|---:|
| A_naive | 0.6579 +/- 0.0142 | 45.20 +/- 5.48 | 170.47 +/- 4.43 | 0.28123 +/- 0.01196 | 0.00 +/- 0.00 | 20.00 +/- 0.00 |
| B_fixed_cooldown | 0.7532 +/- 0.0262 | 50.13 +/- 6.30 | 45.57 +/- 5.14 | 0.14496 +/- 0.01102 | 0.00 +/- 0.00 | 17.11 +/- 0.60 |
| C_half_open | 0.6783 +/- 0.0382 | 37.00 +/- 6.92 | 26.10 +/- 2.26 | 0.12523 +/- 0.01180 | 0.00 +/- 0.00 | 14.63 +/- 0.61 |
| D_organism | 0.6925 +/- 0.0338 | 36.73 +/- 7.16 | 23.27 +/- 3.55 | 0.11770 +/- 0.01109 | 0.00 +/- 0.00 | 13.56 +/- 0.56 |
| E_classical_ewma | 0.6784 +/- 0.0316 | 32.33 +/- 6.97 | 20.17 +/- 3.34 | 0.10719 +/- 0.01107 | 0.00 +/- 0.00 | 13.46 +/- 0.40 |

Directional comparisons only, no significance claim.

- H1 C < B outage blast: supported
- H2 D < C Brier: supported
- H3 D > C healthy windows: not supported
- H3 D > E healthy windows: supported
