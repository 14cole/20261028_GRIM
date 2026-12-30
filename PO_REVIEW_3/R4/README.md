# PO SOLVER CROSS REVIEW 3 (Codex) · R4 · Open aircraft

**GRIM PO differed from the open-duct aircraft measurements by more than 3 dB on 1,615 of 2,888 in-band samples (55.9%).** UT Austin’s independent full-wave computation missed 97 on those same samples.

[Closed resin aircraft](IVB.md) · [Open-aircraft levels and signed differences](AA_levels.csv) · [Misses by depth](AA_depth.csv) · [Source inventory](../../PO_REVIEW_2/R5/inventory.csv)

## Measured levels and differences

Each frequency row counts misses out of 361 samples per polarization, at elevation 0°. The primary reference is physical model m1 in band. At the supplemental 10.24 GHz equivalent frequency only, the sole available reference is scaled measurement m3. Differences are the indicated level minus the primary measurement, even for weak levels. Misses use absolute difference strictly greater than 3 dB. Peak depth is determined separately within every frequency and polarization cut.

| GHz and azimuth plots | GRIM PO AA, VV / HH | UT ARCHIE-AIM, VV / HH | Measurement m2, VV / HH |
|---|---:|---:|---:|
| [2.56](AA_2.56.png) | 164 / 216 | 3 / 0 | — |
| [2.58](AA_2.58.png) | 165 / 221 | 12 / 0 | — |
| [5.12](AA_5.12.png) | 201 / 233 | 20 / 20 | 9 / 17 |
| [7](AA_7.png) | 222 / 193 | 19 / 23 | 6 / 13 |
| **In band, per 1,444** | **752 / 863** | **54 / 43** | **15 / 30 per 722** |
| [10.24, supplemental](AA_10.24.png) | 223 / 193 | 12 / 8 | — |

In band, GRIM missed 637 of 1,039 samples less than 10 dB below peak and 305 of 432 samples at least 20 dB down. UT missed none of those 1,039 strong samples. On 996 samples, the two physical models agree within 1 dB. GRIM missed both measurements by more than 3 dB on 508 of those. These examples show strong returns with both physical measurements and the independent calculation close together.

| GHz | Azimuth | Pol. | m1 dBsm | dB below peak | m2 − m1 dB | PO dBsm (Δ dB) | UT dBsm (Δ dB) |
|---:|---:|---|---:|---:|---:|---:|---:|
| 7 | 72.5° | VV | -24.334 | 6.795 | -0.857 | -42.875 (-18.541) | -24.995 (-0.661) |
| 5.12 | 33.5° | HH | -24.803 | 8.822 | +0.802 | -38.965 (-14.161) | -24.172 (+0.632) |

**Measurement uncertainty.** The archive provides no per-angle calibration uncertainty. The comparison between two physical scale models at 5.12 and 7 GHz is an empirical check. They differ by a median 0.736 dB in absolute value and by 2.340 dB at the 95th percentile. Of 1,444 paired samples, 45 exceed 3 dB. The models can share biases and have manufacturing differences. There is no matched second measurement at 2.56, 2.58 or 10.24 GHz.

## Geometry and model support

- **Benchmark.** Austin IVC is the PEC PRIME aircraft with open inlet, curved duct and exhaust, length 9.0116 in (0.22889464 m). The diagram puts its nose toward +x. Every second 0.25° measurement coincides with the 0.5° computation grid from +x at 0° through +y at 90° to −x at 180°. VV is vertical and HH horizontal. No interpolation, angle fitting, renormalization or weak-level cutoff is used.
- **Sources.** Maicke et al. provide the measurements (2022 USNC-URSI, *A benchmark airplane model with ducts*). The UT Austin authors also supply a separate calculation from ARCHIE-AIM, their frequency-domain integral-equation solver. Both are external to GRIM. The ZIP marks measured files `meas` and calculated files `ref`. UT’s specific calculation mesh and numerical error bound are unidentified in those cuts and the problem sheet.
- **Equivalent sizes.** The archive has already subtracted 10 log₁₀(4) dB from m2 (18.0232 in at half frequency), and 10 log₁₀(16) dB from m3 (36.0464 in at quarter frequency). The script uses the equivalent small-model frequency column and leaves levels unchanged. Thus 10.24 GHz represents an actual 2.56 GHz measurement and is excluded from in-band counts.
- **PO mesh.** The authors’ AA INP has 6,118 vertices and 12,236 triangles. Its raw length is 581.39265 in, with the highest tail vertex at 13.883 m of the 14.767 m length. Rotate 180° around +z, center, and scale uniformly to 9.0116 in. Correct the inconsistent winding of 6,118 triangles without moving vertices. The corrected shell is connected and has two opposite traversals per edge, Euler characteristic 0 and positive volume 159.894 cm³. The through passage is retained. GRIM maps the CAD axes +x, +y and +z to solver coordinates +y, +z and +x respectively. Its internally stored 90° axis matches a 0° look at the CAD nose.
- **Run.** GRIM’s PO Solver used bare metal, automatic bounces and the saved VV and HH channels from one five-frequency call on one worker. The saved metadata reports up to 50 bounces. The PO call took 1,112.6 s on a shared Linux host. The observed process high-water mark was 216.5 MiB. A second, five-look call at 0°, 45°, 90°, 135° and 180° reproduced all 50 complex copolar values exactly. Only AA was run, so there is no mesh-convergence claim. The GHOST option correctly rejected this mesh because the fuselage lacks the requisite round body. The independently produced full-wave numbers are UT’s. Codex processed the cuts and ran GRIM.
- **Limits.** The length is 1.95, 1.97, 3.91 and 5.34 wavelengths in band. GRIM warns that this target is electrically small. These results combine modeling, discretization, solver and measurement differences. They do not isolate a code defect, establish high-frequency behavior or measure the effect of adding a duct alone. The [closed PEC model](../../PO_REVIEW_2/R5_aircraft/README.md) has a different nominal length.

## Repeat

From the review branch on GRIM `c7edff98ee165cc1e925faa015015b7656e497e1`, with project dependencies, NumPy, Matplotlib and network access to raw.githubusercontent.com, run

```bash
python -B PO_REVIEW_3/R4/austin.py IVC --mesh AA
```

The script verifies the [UT Austin license](AUSTIN_LICENSE.txt) before copying the [authors’ pinned release](https://github.com/UTAustinCEMGroup/AustinCEMBenchmarks/tree/300010c59ce905326220843cfb39a1326a0dfdd1/Austin-RCS-Benchmarks/Problem%20IV-PRIME%20Aircrafts), checks SHA-256 digests, and regenerates the CSVs and figures. No additional restrictions are imposed.

![Open aircraft, 5.12 GHz](AA_5.12.png)
![Open aircraft, 7 GHz](AA_7.png)
