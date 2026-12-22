# G2D-0068 · Consolidated 2D solver against main

**Linux research comparison · 22 December 2026**

[Run summary](results/sweeps.csv) · [Families](results/families.csv) · [Per case](results/cases.csv) · [All-row tests](results/audits.csv) · [10 GHz controls](results/endpoints.csv) · [Reproduce](REPRODUCE.md)

**Advance the assembly improvements to independent integration testing. Hold the combined solver for general deployment.** The frozen combination cut successful process time by 11.1% across three 1–10 GHz sequences and was faster at 28 of 30 frequency points. The ordinary all-row panel improved substantially. A nearby conductor, optional projection verification, and forced tile fallback still exposed inaccurate results. Peak memory did not fall consistently. No production changes were made.

## End-to-end comparisons

### Whole solves across materials

The primary panel contains two geometries in each family. Each case ran in fresh processes in three alternating pairs with all 361 angles and both polarizations. Percentages below are reductions in end-to-end wall time. Each case contributes its median paired change, then the two cases receive equal weight in each family. The final row takes the median across families. A repeated run contributes timing evidence, not a new independent physical problem.

| Family | Automatic | Forced compressed |
|---|---:|---:|
| Perfect conductors | 14.5% | 23.6% |
| Impedance boundary | 7.2% | 16.1% |
| Sheets | 12.6% | 23.5% |
| Dielectric and magnetic | 18.6% | 17.6% |
| Coated bodies | 16.1% | 17.9% |
| Nested regions | 12.6% | 16.6% |
| Multiple scatterers | 17.7% | 11.4% |
| Sheet and solid | 16.8% | 29.3% |
| **Median across families** | **15.3%** | **17.8%** |

All 48 pairs in each mode were faster for the candidate. The Automatic runs selected dense LU on this panel. The largest Automatic candidate discrepancy against same-mesh direct dense LU was 2.46e−13. The measured assembly time fell 33.9% on Automatic and 35.2% on compressed. Factorization changed by −0.3% and +3.1%, respectively. The breadth of the time gain supports the assembly work. It does not justify switching a dense solve to compression.

- [Sensitivity](results/sensitivity.csv). Excluding the example foil gives 15.7% and 17.9%. Dropping one complete family at a time gives 14.5–16.1% and 17.6–17.9%. Four extra compressed stress cases all improved by case median. The smallest gain was 3.0% on the high-order transfer case. Individual pairs can be slower.
- [Resource costs](results/clocks.csv). Median peak RSS changed by −0.35% on Automatic and −4.62% on compressed. The compressed candidate requested 29.4% fewer geometry coefficients but retained 8.2% more operator data. Working memory, retained data and the peak of the whole process measure different costs.
- [Two threads](results/scaling.csv). On the second case from each family, the compressed candidate was faster in 23 of 24 paired runs and all eight case medians. Median time fell 13.4% and median peak RSS rose 2.76%. The largest candidate field error against dense LU was 4.76e−13. Nine of 24 field arrays were bit-identical to the one-thread run. This is a tolerance check across thread counts.
- [Direct multifrequency call](results/requests.csv). One 1, 2 and 3 GHz request per arm, all 361 angles and both polarizations, gave 18.12 → 14.76 seconds for the unequal pair and 18.14 → 15.12 seconds for the impedance-backed body. These are solver times. The single requests are cross-checks and carry less timing weight than the paired panel.

### Broadband tests

Same frequency-specific meshes within each pair, 1 through 10 GHz in 1 GHz increments, 361 azimuths and both polarizations. Each sweep covers 7,220 complex fields. These are sums of ten successful fresh process times, including import and exit. This measures serial solve cost, with a single observation per arm and frequency. Desktop frequency scheduling, file output and overnight throughput were outside the comparison.

| Geometry | Unknowns | Main | Combined | Time saved | Peak RSS MiB, main → combined |
|---|---:|---:|---:|---:|---:|
| Example airfoil | 2,996–28,466 | 1,295.2 s | 1,137.6 s | 12.2% | 3,726 → 3,724 |
| Unequal, rotated lossy and magnetic bodies | 960–9,016 | 288.4 s | 253.4 s | 12.1% | 2,377 → 2,226 |
| Asymmetric magnetic coating with offset impedance core | 898–8,372 | 541.9 s | 498.6 s | 8.0% | 2,303 → 2,288 |
| **Total successful wall time** | | **2,125.6 s** | **1,889.6 s** | **11.1%** | |

The two new [material fixtures](specimens.py) together saved 9.4% in 20 pairs, all faster. The airfoil was slower at 3 GHz (+1.3%) and 6 GHz (+2.5%). Both arms used dense LU through 3 GHz on the airfoil, through 9 GHz on the unequal pair and throughout the impedance-backed sweep. The remaining points used hierarchical compression. The airfoil peak was at 3 GHz. At 10 GHz, 229.5 → 205.1 seconds came with **2,745 → 3,030 MiB**. Use [per-frequency results](results/pairs.csv) when estimating memory.

Across the three sweeps, assembly fell from 1,060.6 to 742.1 seconds, while factorization rose from 425.7 to 430.4 seconds and condition estimation rose from 142.2 to 193.7 seconds. The airfoil accounts for nearly all of the estimator increase. Improving this stage without dropping stability checks is a better next profiling target than further trimming shared buffers.

**Admission matters.** There were [nine live memory refusals](results/admission.csv), all in the airfoil runs with concurrent workloads. Five main attempts cost an additional 683.2 process seconds and four candidate attempts cost 703.1. Counting refused attempts as well gives 2,808.8 versus 2,592.7 process seconds for this test campaign. The overlap makes that an accounting total only. Dispatch waiting is excluded. Reruns retained all guards and budgets. Main needed retries at 6–10 GHz, the candidate at 8 and 10 GHz. The 6–10 GHz timing comparison therefore has uneven background load. Airfoil 1–5 GHz alone took 406.7 → 351.8 seconds with no refusals. Both asymmetric sequences completed on first attempt.

**Which answer is closer?** At 10 GHz on the unequal pair, main and candidate differed by as much as 4.09e−10 of peak. [All-row replay](results/endpoints.csv) showed that main exceeded the field target at 70 of 722 angles and polarizations, with worst error 4.06e−10 against dense LU. The candidate passed all 722, worst 6.92e−11. Both passed the physical and equilibrated backward-error tests. On the impedance-backed body at 10 GHz, both arms passed all 722 columns. Worst field differences were 6.83e−12 for main and 9.08e−12 for the candidate. Automatic had reduced the width to 13 columns under the 3 GiB budget. The audit reproduced both timed fields bit for bit and checked all 56 batches per arm.

The forced-compression controls on the new material geometries at 1–3 GHz passed all 4,332 columns on the candidate. Main missed the field target in 60 columns on the coating at 3 GHz. Dense controls for the timed Automatic arm cover **11 of 30 frequency points** (1–3 GHz on all three, plus 10 GHz on the new pair and coating). [Remaining points](results/clocks.csv) use production checks and comparisons to main. At 4–10 GHz on the airfoil there is no dense reference in this study. Its largest difference from main across all frequencies was 6.15e−12.

## What the candidate contains

The pinned baseline is [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). All comparisons start from the same physical input. One frozen combination was selected before measuring the new sweeps.

1. [G2D-0061](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061) combines native near-panel integration and nested bases for well-separated interactions. The latter can reduce repeated kernel evaluations. Only the candidate activates the two extra native routines.
2. [G2D-0063](https://github.com/14cole/20261028_GRIM/tree/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063) gives weak transmission rows more weight during eligible fits, checks the retained system, allows one correction and releases unneeded temporary storage. The candidate retains the default production numerical tolerances.
3. [G2D-0067](https://github.com/14cole/20261028_GRIM/tree/3d2914998a166c7199076f8060cea9c63c0a8587/research/g2d-0067) keeps paired assembly, losslessly packs eligible near blocks while the other polarization is being processed, and restores them for use. This measures the combined effect against main. For the incremental memory and time cost of packing use the separate G2D-0067 experiment.

The [source inventory](results/engines.json) records the seven backend file differences, native wrappers and library hashes. The research copy reuses the production solver, meshes, linear algebra and field evaluation. No new worker policy, alternate accuracy setting, symmetry shortcut or high-frequency reference mesh is involved. Opus and Windows candidates are outside this comparison.

## Numerical audit

The 34-case panel combines 16 primary geometries, 12 transfer or stress cases and six additional material controls. It covers PEC, impedance, free and attached sheets, magnetic and lossy dielectrics, high contrast, nested interfaces, coated conductors, nearby objects, corners and higher basis orders. It includes previously studied inputs. The two new asymmetrical sweeps and the independent review counterexamples are scored separately.

For each arm, 34 cases × 361 angles × two polarizations = 24,548 solution columns. Every compressed column was checked against every row of the original matrix using main's identical-mesh dense reference. Count each criterion independently. A miss can appear in more than one column of this table.

| Arm | Physical > 1e−12 | Equilibrated > 1e−12 | Complex field > 1e−10 | Peak field discrepancy |
|---|---:|---:|---:|---:|
| Main | 0 | 4,490 | 1,391 | 4.25e−9 |
| Combined | 0 | 0 | 0 | 7.07e−11 |

The worst candidate physical and equilibrated errors were 6.88e−14 and 6.60e−13. The largest field discrepancy was on the eccentric target. Peak magnitude and phase differences were 2.61e−9 dB and 1.80e−8 degrees above the −80 dB floor. These checks measure numerical agreement on a fixed discretization. The series and convergence checks below address a different question.

### Where the improvement stops

I reconstructed the skewed high-contrast tests from the [independent G2D-0064 audit](https://github.com/14cole/20261028_GRIM/tree/44b884d95dd1e291a9e6d0037e916fb2912417be/audits/claude-2026-12-20/ghost-2d-g2d-0064-review). Each row represents a further 722 columns per arm at 0.9 GHz. All physical checks passed. The compressed solver returned these results with its normal quality check passing. The dense replay detected the exceptions.

| Stress condition | Equilibrated misses, main → combined | Field misses, main → combined | Combined worst field |
|---|---:|---:|---:|
| Skewed core, relative permittivity 400 | 722 → 0 | 361 → 0 | 5.45e−13 |
| Same core plus nearby PEC | 722 → 361 | 361 → 184 | 2.43e−10 |
| Same core with projection checking | 722 → 722 | 361 → 361 | 4.33e−9 |
| Same core, forced tiled route | 361 → 361 | 225 → 226 | 3.20e−10 |

The extra fit protection in `compressed/hmatrix.py` requires a nested plan and multiple interfaces with two transmitting sides each. A conductor disqualifies that system. Requesting the optional projection check explicitly bypasses the nested plan. The tiled route has a different fit. The worst equilibrated error among these candidate runs was 2.46e−10. One additional field miss on the tiled path warrants reporting even though the difference in peak errors is small. Keep the integrity controls enabled when requested. A small residual on an approximate matrix cannot detect every defect in its coefficients.

### Physical checks

- [Analytical cylinder](results/series.csv). Doubling both interfaces from 192 to 384 and then 768 panels cut errors by approximately four at each refinement. At 768 panels, the candidate differed from the independent series by 7.42e−5 VV and 8.45e−5 HH. Both dense and compressed solutions show essentially the same finite-mesh trend. The material and geometry model still limit physical accuracy.
- [Bistatic scattering](results/bistatic.csv). Across eight families, 24 incidences, 360 observation angles and both polarizations, the largest relative complex field difference from dense LU was 5.58e−13. The candidate changed the normalized reciprocity defect by at most 1.18e−13. The largest defect itself was 6.79e−5. Scattering-to-extinction extrema differed by less than 1e−13. The lossless notched PEC ratio reached 1.00000038 on both arms. The other seven passive targets stayed below one.
- [Deep nulls](results/nulls.csv). In four targeted scans, 603 of 15,176 values fell below −80 dB relative to their incidence and channel peak. The smallest amplitude ratio was 4.69e−16. The worst candidate absolute error below the floor was 6.43e−14 of peak. Above the floor the largest errors were 4.80e−9 dB and 2.96e−8 degrees. At nulls use absolute complex error because phase is poorly defined. Neither the exploratory 1e−5 dB and 1e−5 degree test nor the 1.75e−11 dark-region threshold replaces a production requirement.
- [Regression suite](results/suite.csv). 188 tests passed on main and 188 on the consolidated copy with both native routines installed. The comparison uses frequency-dependent discretization and unchanged acceptance limits.

## Measurement limits and next decision

This experiment used one Intel Xeon Platinum 8573C Linux host with four CPU equivalents, a 16 GiB cgroup, existing memory-resident files, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1 and gcc 14.2.0. Timings are indicative. Independent comparison lanes shared memory bandwidth. The 10 GHz coating solve times alone changed from 165.7 and 155.7 seconds in the original lane to 110.5 and 96.2 seconds during the instrumented replay with less contention and wider CPU affinity. These supplemental timings include capture work and are excluded from the sweep totals. The size of the variation warrants repeated isolated timings on the target machine. One thread per solve was used for timing except for the labeled two-thread panel. Fixed validation streams improve repeatability and leave sensitivity to other streams open. These are polygonal 2D examples and finite contrasts. No claim extends to all geometries, hardware, dispersive tables or arbitrarily large systems.

1. Seek independent native Windows replication of the whole candidate and a comparison with only the native assembly enabled. Do not attribute the complete gain to one component. Keep the existing resource forecasts.
2. Before integrating the broader compression change, extend the row-accuracy safeguards to mixed conductor systems, projection-compatible construction and fallback. Recheck all original equations and delivered fields under the unchanged limits. Include the 10 GHz unequal pair and the adverse cases in repeat testing.
3. Confirm the benefit on a quiet machine with repeated, alternating full sweeps. Profile the increased cost of condition estimation and high-frequency process peaks.

The parallel [Opus report](https://github.com/14cole/20261028_GRIM/blob/7720979d58ab02877e3f4588b9b04aeb45edafff/research/g2d-0060/REPORT.md) concerns a different far construction. The [Windows study](https://github.com/14cole/20261028_GRIM/blob/03ec972fed449ca8a085fff9fa2e827bd38574b3/README.md) concerns G2D-0063. Both arrived after this combination was frozen. Neither is a performance measurement of this build.
