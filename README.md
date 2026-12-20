# GHOST 2D · Deep nulls and faster bistatic projection

**Linux research · 20 December 2026 · [main at 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)**

**Advance the coverage-checked bistatic projector to independent testing. Keep production defaults and tolerances unchanged.** The gain applies to dense grids of outgoing directions. It does not reduce the cost of a monostatic sweep. A high-contrast dielectric exposed a separate compression error that the new projector neither caused nor corrected.

[Methods](METHODS.md) · [Replay and tests](REPLAY.md) · [Accuracy](accuracy.csv) · [Cost](timings.csv) · [Mesh checks](mesh.csv) · [Monostatic](monostatic.csv) · [Review notes](REVIEW.md)

## What got faster?

The prototype calls the existing far-field evaluator at 57–79 directions in these runs. It uses angular Fourier coefficients to recover all requested observation angles. The number of directions comes from the electrical size of the geometry. The number of incident solves stays the same.

![Time savings, with four individual pairs and the comparison of medians](timing.png)

| Workload | Incidence × observation | Direct → prototype | Peak MiB | Faster pairs |
|---|---:|---:|---:|---:|
| Magnetic, compressed | 1 × 361 | 5.52 → 5.30 s | 151 → 142 | 3/4 |
| Asymmetric PEC, compressed | 2 × 3,601 | 6.60 → 5.35 s | 162 → 140 | 4/4 |
| P2 dielectric, compressed | 3 × 1,441 | 4.41 → 3.76 s | 178 → 147 | 4/4 |
| Magnetic, dense LU | 40 × 2,161 | 2.67 → 2.15 s | 229 → 195 | 4/4 |
| Asymmetric PEC, four threads | 4 × 3,601 | 5.85 → 4.13 s | 219 → 205 | 4/4 |
| Nested dielectric, weighted | 2 × 2,161 | 14.07 → 13.50 s | 232 → 195 | 4/4 |

Medians from fresh processes on a shared host. The **first** prototype won 23 of 24 pairs. Largest change in complex field relative to its original solver output was 3.51 × 10⁻¹⁵ of peak. All repeated field digests within each arm agreed. Ranks, operator storage and coefficient requests were unchanged. Savings near 4% warrant more repeats. The large gains come when projection consumes a substantial share of the solve.

**A narrow sector needs a guard.** On the magnetic case a ±10⁻⁸ degree view of a null yielded only 1.38 × 10⁻¹⁰ of the full-pattern peak. The unscreened algorithm differed by 4.59 × 10⁻⁶ of that tiny peak. The [coverage check](src/guard.py) selects direct projection for sparse or incomplete coverage. [Eight narrow sectors](sector.csv) then matched direct output bit for bit. All six benchmark grids satisfied the check. In [four additional fresh-process pairs](guarded.csv), the guarded version saved **22.0–22.7%** on four-thread PEC and **17.5–20.8%** on dense magnetic. All four guarded results matched the original accelerated output bit for bit. These four pairs are the timed evidence for the guarded version.

## What happens near a null?

We targeted [15 discrete zeros](zeros.csv) on asymmetric configurations and two analytic cylinder zeros. Each fit was scored on **36,624** bistatic complex amplitudes, including **1,458 below −80 dB**. These deliberately clustered samples are correlated. They cannot establish a failure rate in normal usage.

| Screen | Standard compression | Weighted compression |
|---|---:|---:|
| Worst full-row physical backward error | 1.86 × 10⁻¹³ | 1.86 × 10⁻¹³ |
| Worst full-row equilibrated error | 6.09 × 10⁻¹¹ | 5.09 × 10⁻¹³ |
| Worst field difference / same-cut peak | 3.14 × 10⁻⁹ | 4.11 × 10⁻¹¹ |
| Above −80 dB, worst magnitude difference | 4.01 × 10⁻⁵ dB | 2.55 × 10⁻⁶ dB |
| Above −80 dB, worst phase difference | 4.30 × 10⁻⁴° | 1.72 × 10⁻⁶° |
| Below −80 dB, worst absolute difference / peak | 2.14 × 10⁻⁹ | 2.96 × 10⁻¹¹ |
| Below −80 dB, proposed limit missed | 172 / 1,458 | 85 / 1,458 |

The existing 10⁻¹⁰ field comparison alone cannot ensure the proposed 10⁻⁵° phase requirement at −80 dB. The sufficient absolute error there is 1.74533 × 10⁻¹¹ of peak. Below −80 dB we assessed this absolute complex error without imposing phase at zero. Weighted fitting cleared both backward errors and the existing field comparison on the ten primary cases. All its deep-null misses occurred on the high-contrast core. Applying a single peak across all incident angles also failed on this case. The standard fit additionally missed the full-row equilibrated comparison on the lower-contrast shell and PEC coating. The product's own checks reported success.

![Standard and weighted compression errors compared with changing only the projection on one cut](null.png)

The projection-only change on the primary meshes never exceeded 3.44 × 10⁻¹⁵ of the corresponding direct channel peak. This isolates the operator and solve errors from outgoing field evaluation.

## Why simply tightening compression is expensive

Three meshes of the high-contrast core used their own independently located nulls. All had estimated condition below 500,000. [Twelve fits](fits.csv) tested the current weighted allowance and three tighter allowances with all release checks intact.

| Panels per loop | Weighted below-floor misses | Half allowance | Cost in extra coefficient requests |
|---:|---:|---:|---:|
| 688 | 86 | 86 | +23.6% |
| 736 | 85 | 0 | +16.0% |
| 800 | 86 | 0 | +21.8% |

At 688 panels the retained solve error stayed around 3.61 × 10⁻¹² even at one tenth of the allowance. The existing research [correction overlay](correction/fits.csv) reduced that term to 2.72 × 10⁻¹⁵ or less. With the original allowance the corrected solve still missed 85 deep samples due to operator error. With half the allowance it cleared the screens, including an absolute null error of 1.11 × 10⁻¹¹. Each corrected fit used the same near and far block storage and coefficient count as its uncorrected counterpart, plus two real scaling vectors per operator.

Against the original weighted run the combined fix increased retained operator memory from 124 to 158 MiB and [fresh-process peak](cost/) from 225 to 257 MiB. Wall times were 14.40 and 13.28 s versus 13.46 and 13.84 s. One win each. There is no general case for enabling this extra work across all geometries.

## Physical cross-checks

- **Monostatic** — independent frequency/angle searches found HH and VV minima on asymmetric PEC and magnetic shapes. On the finest meshes, 106 samples below −80 dB across the two sweeps passed each tested configuration. Both sweeps contained 426 angles, two polarizations and two RHS batches. No projection prototype was involved. The controls include standard fitting with direct and automatic RHS and weighted fitting with automatic RHS.
- **Cylinder series** — at an analytical zero the 768-sided dense polygons still returned about 2.83 × 10⁻⁵ and 7.74 × 10⁻⁶ of peak. Full-pattern differences from the series fell by about 16× between 192 and 768 panels. At fixed discrete null directions, mesh changes can dwarf compression errors.
- **Reciprocity and energy** — reciprocity defects decreased with both mesh refinements on all eight asymmetric configurations. The finest PEC dense cuts gave integrated scattering to extinction ratios within 2.3 × 10⁻⁷ of unity. Passive material controls stayed below unity. See [physical checks](mesh.csv).
- These tests compare same-mesh algebraic accuracy and selected physical observables. Deep zeros of a polygon at fitted angles are not a prediction of the physical null depth of an uncertain real object.

**Boundaries.** No solver branch, production flag, numerical limit, PR, Windows job or independent review input changed. All code here is an isolated research harness. The study does not request work from reviewers currently engaged on G2D-0015 or G2D-0016.
