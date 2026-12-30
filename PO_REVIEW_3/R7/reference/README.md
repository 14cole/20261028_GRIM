# R7 · Does the more accurate outline improve the field?

**The outline filter improved geometry and repeatability but did not demonstrate a gain in full-wave accuracy. It brought three samples within 3 dB and lost five on the 62 that passed the numerical screen.**

Use the [original R7 trial](../README.md) without changing its settings. At the original search angle, compare bare GRIM PO, PO with the stock GHOST option and PO with only the outline filter in that option. Each uses the same original closed conductor, 1 GHz, azimuth 0° through 348° by 12°, elevations 0° and 15°, VV and HH. The narrow strip trial is off. Codex built the external full-wave reference on the complete conductor, with no outline extraction. There are no physical measurements of these meshes.

## Evidence and uncertainty

[The solver](solve.py) uses R1's [fourfold electric and combined field equations](../../R1/large/VALIDATION.md). It bisects edges over the chosen maximum repeatedly and checks area, volume, connectivity, orientation and quarter-turn symmetry. Each case has two grids. The comparator is fine EFIE. Keep samples only if both equations on both grids span at most 0.5 dB. That filters out 298/360 samples. The remaining agreement cannot exclude shared error. The finer grids have maximum edges of 0.160, 0.165 and 0.123 wavelengths in table order. Depth uses the fine EFIE peak at fixed case, elevation and polarization. Plots show all returns and signed differences. Dots identify the screened subset.

| Case | Input faces | Reference faces | Eligible | Plain PO misses | Stock GHOST | Filtered GHOST | Gains / losses |
|---|---:|---:|---:|---:|---:|---:|---:|
| [52](comparison_52.png) | 768 | 4,080 → 7,872 | 22/120 | 9 | 5 | 8 | 1 / 4 |
| [372](comparison_372.png) | 768 | 3,320 → 6,320 | 14/120 | 8 | 3 | 3 | 1 / 1 |
| [1012, held out](comparison_1012.png) | 592 | 2,912 → 4,560 | 26/120 | 13 | 14 | 13 | 1 / 0 |
| Total | | | 62/360 | 30 | 22 | 24 | 3 / 5 |

Misses are strictly over 3 dB. VV went from 3/27 to 5/27 and HH stayed at 19/35. Absolute error increased on 35 of the 62. Requiring the classification of *both* predictions to hold for all four reference values leaves two clear gains and two clear losses. Case 1012 was selected because it was the first held-out radius failure. Its single gain is too little evidence to establish transfer. These bodies all have two sets of panels and ogive noses, with different dimensions and mesh counts.

| Depth | Screened | Plain PO misses | Stock misses | Filtered misses |
|---|---:|---:|---:|---:|
| 0 to <10 dB | 42 | 20 | 13 | 15 |
| 10 to <20 | 17 | 7 | 6 | 6 |
| 20 to <30 | 3 | 3 | 3 | 3 |
| ≥30 | 0 | — | — | — |

Outside the screen the disagreements are 200/298, 182/298 and 205/298 respectively. These include all nine samples more than 30 dB below peak. [By depth and polarization](depth.csv) · [All 360 levels and signed errors](levels.csv) · [Gains and losses](summary.csv)

- At 192°/15° HH on 52, fine EFIE gave −7.596 dBsm, 9.452 dB down, with a range of 0.431 dB. Stock GHOST gave −7.113 (+0.483), the trial −12.377 (−4.782) and plain PO −12.716 (−5.121). Recovering the correct radius lost this sample.
- At 300°/15° HH on 372, fine EFIE gave −15.054 dBsm, 17.274 dB down, range 0.406 dB. Stock GHOST gave −11.102 (+3.952), the trial −17.076 (−2.022) and plain PO −21.604 (−6.550). The trial gained this sample.

## Cost and repeat

[Full-wave costs](cost.csv) on one worker ranged from 8.8 to 125.4 s for matrix assembly, loads, factorization and projection. Maximum process RSS was 623.4 MiB. The three plain PO calls took 24.8 s total, peak 131.7 MiB. The three original-angle stock and trial calls took 75.4 and 33.2 s respectively, [peak across the GHOST study](../cost.csv) 319.5 MiB. These are observations on a shared machine. They do not establish a speed advantage.

Run `bash PO_REVIEW_3/R7/reference/run.sh` from the review root with the R1 dependencies. It reuses the original R7 GHOST fields. To rebuild those first run `bash PO_REVIEW_3/R7/run.sh`. To analyze only, run `python -B PO_REVIEW_3/R7/reference/score.py`.
