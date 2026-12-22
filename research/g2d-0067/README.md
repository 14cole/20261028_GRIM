# GHOST 2D · Keeping both polarizations without storing the same data twice

**G2D-0067 · Cloud experiment · 22 December 2026**

**Keep shared assembly. Advance lossless packing of the waiting polarization to independent validation.** In a 12-case Linux panel, the median change in peak process memory was **−8.8%** across all cases and **−10.3%** across the eight cases that actually used packing. Every matched comparison kept the same field bits, matrix ranks and geometry evaluation counts. This is a memory optimization. The timing tests showed a small average cost with substantial variation.

[Reproduction](REPRODUCE.md) · [Accuracy](results/accuracy.csv) · [Memory and timing](results/medians.csv) · [Serial tests](results/single.csv) · [Large comparisons](results/cross.csv) · [Tight budgets](results/pressure.csv) · [Faults](results/faults.csv)

This branch contains isolated research drivers and aggregate evidence. The comparison is against [G2D-0063](https://github.com/14cole/20261028_GRIM/tree/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063) on top of [G2D-0061](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061). Stock [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) supplies the same-mesh dense references. These changes are outside the production solver.

## Why this saves memory

The [previous study](https://github.com/14cole/20261028_GRIM/tree/fe7c3c51bd556c1bc8766d3ed4825325c207b967/research/g2d-0066) measured 15.1% lower median peak RSS but 32.1% longer elapsed time and 99.4% more geometry requests when the polarizations were assembled separately. The two operators can use the same kernel evaluations. The memory cost comes from keeping the second operator around while the first solve is running.

A [12-case survey](results/survey.csv) found 380,585,776 bytes of waiting numeric payload. Only 662,112 bytes came from fully identical arrays, whereas 161,600,912 bytes came from identical complex entries with at least one nonzero bit within arrays. Another 61,883,520 bytes of the waiting payload were positive zero, including zeros that could differ in the other operator. The quantities overlap and should not be added to estimate savings. Dense near blocks held 87.2% of surveyed bytes. A diagnostic byte-compression estimate is included in the survey. No general-purpose compression library runs in the solver path.

1. Build and validate the ordinary pair. Keep the original checksums. Examine eligible, non-aliased C-order near blocks between 128 KiB and 16 MiB. The first array must own its storage.
2. Compare the two 64-bit words of each complex128 entry. When the bit mask plus changed values occupy at most 80% of the second array, keep the original source, the mask and only the differing values. Preserve signed zeros and the exact bits of the differing coefficients.
3. During the first solve the waiting partner is smaller. On loading the second, expand one block at a time, verify the original worker checksum and check the whole operator before use. A rebuild of the first operator forces restoration of its partner first. Unused references can be released as restoration proceeds.

The original logical byte charge remains in force throughout. The prototype asks for scratch headroom before packing and before restoring each block. Allocation failure during packing keeps the original data. A refused restore, cancellation or an integrity mismatch interrupts the affected path. The cap bounds each processed block. It does not cap the entire resident operator, allocator overhead or aggregate transient storage.

## What changed across shapes

Each row uses the median of three fresh one-thread processes per arm. RSS is measured process peak, including the rest of the solve. Storage counters charge full expanded arrays in both arms. A saving in encoded bytes need not translate one-for-one into peak RSS.

| Geometry | Baseline MiB | Packed MiB | Change |
|---|---:|---:|---:|
| Three nested regions | 284.5 | 245.0 | −13.9% |
| Magnetic corner | 236.0 | 209.3 | −11.3% |
| Narrow gap between different bodies | 254.8 | 226.7 | −11.0% |
| Extreme contrast | 377.7 | 337.6 | −10.6% |
| Nested triangular insert | 244.2 | 219.8 | −10.0% |
| Dielectric prism | 233.0 | 211.5 | −9.2% |
| Offset interface, P2 | 249.4 | 228.7 | −8.3% |
| Backed coating | 200.8 | 195.0 | −2.9% |
| PEC notch, P3 fin, impedance shield, sheet bridge | individual controls | no packing | −0.05% to +0.36% |

The [broad runs](results/timing.csv) used three concurrent lanes on a shared machine. Median per-case CPU cost changed by +0.43% overall and +0.10% among active cases. Median solver elapsed time changed by +1.45% overall. The inactive impedance shield alone moved +86% in elapsed time. Competing jobs make that panel unsuitable for a wall-time claim.

## Is the memory saving costing time?

A [sequential crossover](results/single.csv) ran four active cases in both orders with no other benchmark running. The 16 processes covered the prism, insert, narrow gap and magnetic corner. Across the eight solves per arm, elapsed time including process startup moved from **49.31 to 49.46 seconds (+0.31%)**, solver time from 42.62 to 42.98 seconds (+0.84%) and CPU time from 48.88 to 49.02 seconds (+0.29%). The case means showed 6.4–11.2% lower peak RAM.

The [large paired trials](results/cross.csv) used two simultaneous processes, one per implementation, then swapped physical cores. Entries are means of both trials. The solver retained the same ranks and issued 18,445,976 and 10,727,098 geometry requests respectively on both implementations.

| Geometry | End-to-end seconds | Mean change | Peak MiB | Mean change |
|---|---:|---:|---:|---:|
| Nested insert, 12,654 unknowns | 52.33 → 53.24 | +1.75% | 1,411 → 1,278 | −9.43% |
| Asymmetric dielectric, 13,120 unknowns | 41.32 → 41.71 | +0.95% | 1,105 → 1,016 | −8.04% |

Packing and restoring together occupied 0.43 and 0.25 seconds per solve on average. The packed implementation finished second on both first trials and first on both repeats. RAM improved on all four paired comparisons. Two repeats cannot establish a precise runtime penalty. Budget some time for copying and checks, and do not count on a speedup.

## Architecture comparisons at scale

[First observations](results/scale.csv) used Automatic with the same 5 GiB allowance. Each row below is one observation per arm. These jobs overlapped with different validation loads. They motivated the separate core-swapped comparison.

| Geometry | Unknowns | Baseline | Early regional | Late regional | Extended late |
|---|---:|---:|---:|---:|---:|
| Magnetic body with nested insert | 12,654 | 1,412 MiB | 1,242 MiB | 1,306 MiB | 1,286 MiB |
| Asymmetric single interface | 13,120 | 1,104 MiB | 1,104 MiB | 1,105 MiB | 1,021 MiB |

- **Early** packs regional blocks as they arrive. It achieved the largest observed gain on the nested case. It can require repeated temporary expansion during validation. Early eligibility excludes the single-interface operator.
- **Late** waits until validation finishes. The extended version called **shared** also handles the paired native dielectric path, including magnetic materials, and asks the allocator to release free pages after at least 8 MiB of savings. The extension and the allocator change are evaluated together. Their individual effects are unresolved.
- Shared saved 170.0 and 91.4 MiB of inactive numeric payload respectively. The nested result differed from the previously computed same-mesh dense reference by at most 1.025e−11 of channel peak. The single-interface case has a parent-field comparison only.

## Accuracy and physical checks

- **34 cases × 722 fields** for the extended variant, covering 361 monostatic azimuths and both polarizations, PEC, impedance, tapered sheets, dielectric and magnetic bodies, lossy coatings, multiple bodies, close gaps, nested high contrast, mixed sheets and P1–P3. Packing engaged in 22 cases. The other 12 are useful controls. They include shapes without a compatible pair and blocks too small for this implementation.
- Two earlier designs each ran against the same 28 baseline cases. Four more paired cases changed both random streams and used three threads. Across the 132 compressed audits, **95,304 columns** include repeated baselines and variant comparisons. Every matched field digest and every captured solution and RHS batch matched. The work check compares rank, queried coefficients, logical storage, dense far-list counts and pairing. All quality gates passed.
- The identical-mesh dense checks used every row. Worst physical and equilibrated backward errors were **6.89e−14** and **6.61e−13** rounded upward. Maximum complex-field discrepancy was **7.08e−11** of the corresponding channel peak. There were no violations of 1e−12, 1e−12 or 1e−10. Maximum magnitude and phase differences above the −80 dB floor were below 2.61e−9 dB and 1.80e−8 degrees.
- [Bistatic tests](results/physics.csv) on eight cases included reciprocity and scattering to extinction ratios. The worst differences in these diagnostics relative to dense were 1.18e−13 and 9.65e−14. Absolute reciprocity defects reached 6.80e−5. Physical discretization error remains. Scattering below extinction is expected on passive lossy bodies.
- [Deep nulls](results/nulls.csv) on four bistatic fixtures included 603 complex values below −80 dB. Worst complex discrepancy there was 6.43e−14 of peak. Above the floor, magnitude and phase stayed below 4.80e−9 dB and 2.96e−8 degrees. Phase at a zero has no defined value. The 0.00001 dB and 0.00001 degree investigation remains supplemental.
- [Two-interface cylinder](results/series.csv) with core relative permittivity 100 used a separate cylindrical series. At 192, 384 and 768 sides the shared VV error decreased from 1.19e−3 through 2.97e−4 to 7.42e−5. HH decreased from 1.33e−3 through 3.36e−4 to 8.45e−5. This second-order trend is shared with dense LU. Solver agreement alone cannot certify a physical mesh.

## Resource pressure and failures

At four existing admission boundaries, the 256-column request switched to separate assembly. Asking for 128 columns permitted sharing at the same limit. For the insert, prism, three-layer and extreme cases the smaller batch used about half as many geometry queries. CPU use fell by roughly 23–25% in these specific comparisons. The difference includes the change in pairing. At 410 MiB on the insert both widths already paired, so shrinking the batch bought no kernel savings. These are single observations, with no change to the planner. Total RSS may move in either direction. All ten successful field hashes matched the corresponding effective [0066 width and pairing](https://github.com/14cole/20261028_GRIM/blob/fe7c3c51bd556c1bc8766d3ed4825325c207b967/research/g2d-0066/results/accuracy.csv). The pressure runs used field checks and built-in quality checks only. Both 25 MiB trials stopped with MemoryError before solving.

The full [188-test suite](results/suite.txt) passed. [Nine live probes](results/faults.csv) covered changed values, source and mask corruption, cancellation, refused restore, the pre-rebuild hook, packing refusal, allocation failure and the clean path. All returned the expected outcome and released the watched objects. [Synthetic tests](results/synthetic.json) include 96 layout and sparsity examples, signed zeros, unsupported layouts, integrity and retry behavior. [Boundary probes](results/boundaries.json) include sizes immediately around both bounds, arbitrary floating-point bit patterns, ten interrupted restorations and eight damaged partially restored states. The source and all three variants rebuilt identically in a second isolated directory.

## Scope and decision

Use this only as a research candidate. Preserve the current admission model. Peak RSS depends on the allocator and the overlap with the inverse and angular solve. Do not equate saved array bytes with additional available RAM for another frequency. A full source array can stay alive through its partner. The size bounds, 80% cut and release threshold are engineering choices for this study. Further controls would be needed before tuning them.

Linux x86-64, four CPU equivalents, one BLAS thread except the three-thread repeat, Python 3.13, NumPy 2.4.6 and SciPy 1.17.1. The persistent filesystem lacked room for a disk-backed experiment. All solver tests here used memory. The scratch space used for research files was RAM-backed. No disk spill, Windows commit or native Windows working set was validated. The first survey invocation and a synthetic weak-reference test needed harness fixes before producing valid measurements. All completed numerical cases and deliberate refusals are included.

The [independent audit of the parent](REVIEW-0064.md) identified outstanding errors with a nearby conductor, an enabled projection check and tiled fallback. Packing preserves the original answer, including any existing error. The next validation should pair unchanged and packed implementations on native Windows after ongoing work finishes, include these independent counterexamples, time the entire cold and warm paths, and measure the peak during the transition between polarizations. Keep packing internal, retain full precision and make no automatic-selection change on this evidence.
