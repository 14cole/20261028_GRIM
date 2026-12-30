# PO SOLVER CROSS REVIEW 2 (Codex): R5

**On the measured 9.1875 in closed PRIME model, GRIM PO missed 1,194 of 2,166 VV/HH samples by more than 3 dB at 2.58, 5.12 and 7 GHz.**

## Measured comparison

The reference is the smaller physical model, `meas.m1`. The signed difference is calculated minus measured. Each row below counts absolute differences over 3 dB among 361 samples per polarization, including all weak levels. The 10.25 GHz check is outside the requested band and is excluded from the headline.

| GHz | PO AA VV / HH | PO AB VV / HH | UT ARCHIE-AIM VV / HH | Measured m2 VV / HH |
|---|---|---|---|---|
| [2.58](azimuth_2.58.png) | 175 / 217 | 161 / 213 | 5 / 0 | — |
| [5.12](azimuth_5.12.png) | 190 / 248 | 202 / 238 | 12 / 12 | 29 / 35 |
| [7](azimuth_7.png) | 198 / 182 | 191 / 189 | 29 / 27 | 37 / 57 |
| [10.25](azimuth_10.25.png) | 190 / 198 | 199 / 207 | 25 / 41 | 46 / 56 |

[Levels and signed differences by look](levels.csv) · [Counts by depth](depth.csv) · [Source inventory](../R5/inventory.csv)

Of the in-band samples, the finer AB mesh brought 111 within 3 dB and pushed 95 outside. Its net improvement was 16 samples. The two meshes differ by over 3 dB on 143 samples. UT's full-wave computation missed 85 out of 2,166 against the smaller target. The two physical measurements differed by over 3 dB on 158 of the 1,444 comparisons available at 5.12 and 7 GHz, with a median absolute difference of 0.932 dB.

| GHz | Azimuth | Pol. | m1 dBsm | dB down | m2 − m1 dB | PO AB dBsm (Δ dB) | UT dBsm (Δ dB) | AA–AB absolute dB |
|---|---|---|---|---|---|---|---|---|
| 7 | 112.5° | VV | −22.611 | 5.847 | −0.029 | −32.027 (−9.415) | −22.599 (+0.012) | 0.247 |
| 5.12 | 43° | HH | −23.717 | 9.173 | −0.314 | −39.905 (−16.187) | −24.258 (−0.541) | 0.038 |

**Reference uncertainty.** UT supplies no uncertainty column. A second physical target twice as large was measured at half frequency. UT already shifted the target's levels down by 10 log₁₀(4) dB and recorded the equivalent small-model frequency. The per-look differences `diff_m2` provide an empirical check including manufacturing effects, with no guarantee against shared biases. The larger model has no paired measurement for 2.58 GHz. No same-sample power normalization or angle fitting was used.

## Reproduction and scope

Run `python PO_REVIEW_2/R5_aircraft/plane.py` on the review branch from revision `c7edff98ee165cc1e925faa015015b7656e497e1`, with project dependencies and network access to raw.githubusercontent.com. The program checks the source license and digests and reads zipped numeric files without extracting third-party programs.

- The data are from the [UT Austin authors' release, set IVA](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20IV-PRIME%20Aircrafts), under [these terms](AUSTIN_LICENSE.txt). No additional restrictions are imposed. The [benchmark paper](https://doi.org/10.47037/2020.ACES.J.351173) calls the model EXPEDITE-RCS. The repository calls it PRIME. IVA is the closed, conductively coated target modeled as a perfect conductor. IVB is resin and IVC has open ducts, so neither is pooled here.
- The AA and AB INP meshes have 10,404 and 20,360 faces. They point toward −x, with the highest tail vertex at 13.881 m along the 15.056 m model. Rotate about +z by 180° to match the IVA problem diagram, center and scale the total length to 0.2333625 m. The raw meshes have opposite winding on their two halves. Reversing vertex order on the positive-y half before rotation restores outward orientation, verified by matching each edge twice in opposite directions, Euler characteristic 2 and positive signed volume. The corrected volumes are 180.989 and 181.397 cm³. The triangle vertices remain on the original shapes.
- At elevation 0°, angles run from +x at the nose to +y at 90° and −x at the tail. The test reads every second 0.25° measurement sample, matching the prescribed 0.5° grid exactly. V is perpendicular to the waterline, H is horizontal.
- PO uses GRIM's saved radar response with one four-frequency call per mesh, automatic bounces, one worker and bare metal. This includes any effects of the shared sweep. The GHOST option correctly rejected both meshes because they lack a round body. The plots use AB. Per-angle AA results and absolute AA–AB movement are in the table. Depth is relative to each frequency and polarization's sampled m1 peak.
- ARCHIE-AIM is an independent full-wave calculation by UT Austin outside GRIM. It is scored against m1. Codex's separate EFIE test is on the [almond](../R5/README.md) only. This experiment measures the combined error of mesh, solver and physical model assumptions at small electrical lengths. It cannot isolate a specific code defect.

## Azimuth cuts

![2.58 GHz](azimuth_2.58.png)
![5.12 GHz](azimuth_5.12.png)
![7 GHz](azimuth_7.png)
![10.25 GHz](azimuth_10.25.png)
