# G2D-0077 · P1 hierarchical assembly

**Research revision.** [Candidate 79a20e3c](https://github.com/14cole/20261028_GRIM/commit/79a20e3cfe59d23d53ec8cabf4fad66f2d7fe26d) builds on [G2D-0074](https://github.com/14cole/20261028_GRIM/commit/474bf99d6d0fefec72d5488ce3093065fc3bed34). [RC1](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) is the earlier control. The separate reviews of G2D-0074 remain pinned to their original inputs. This candidate needs its own native desktop measurement and independent review.

## Result

With one thread per solve, smaller P1 problems took **4.9% less end-to-end time than G2D-0074** and **6.7% less than RC1** on this Linux host. All 16 case medians improved. The gain covered eight geometry and material families. With four threads per solve, a separate four-case comparison took 1.5% longer than G2D-0074. It varied with mesh and CPU. Peak memory was essentially unchanged.

| Sum of case medians, seconds | RC1 | G2D-0074 | G2D-0077 |
|---|---:|---:|---:|
| Full child process | 116.94 | 114.70 | 109.13 |
| Solver call | 100.16 | 98.06 | 92.32 |
| H-matrix assembly | 56.75 | 54.32 | 48.46 |
| Factorization | 8.21 | 8.38 | 8.14 |

For matched repetitions, the candidate won 44 of 48 wall-time comparisons with G2D-0074 and 31 of 32 with RC1. It won 46 of 48 and 32 of 32 assembly comparisons. The main measurement used 1,331–2,127 unknowns at fixed scene frequencies, 361 azimuths and both polarizations. See [case medians](q/results/time_rc1_medians.csv), [every process](q/results/time.csv) and [paired differences](q/results/time_matched_delta_pct.csv).

## Larger P1 controls

| Geometry | Unknowns | Pairs | Assembly change | Wall change |
|---|---:|---:|---:|---:|
| Notched PEC | 5,322 | 4 | −7.15% | −5.58% |
| Nested lossy dielectric | 5,564 | 2 | −13.55% | −9.31% |
| Magnetic dielectric | 5,426 | 2 | −1.29% | −0.18% |
| Floating sheet and dielectric | 6,302 | 4 | −5.23% | −3.25% |

These comparisons use G2D-0074 as baseline. The sum of wall medians was 89.25 → 84.82 s. The largest median peak RSS was 540.0 → 540.3 MiB. The magnetic case is effectively flat. Nine of twelve wall pairs improved. Extra pairs were added for the first two scale lanes to finish after a noisy PEC result. All runs are retained. See [scale medians](q/results/time_stock_medians.csv).

## Implementation

The cost targeted here is evaluation and accumulation of the actual panel interactions requested during hierarchical construction. The kernel is shared by multiple assembly paths. The cluster tree, rank decisions, kernel tables, factorization, precision, quadrature orders, mesh settings and acceptance thresholds stay fixed.

1. [Seven-point quadrature](https://github.com/14cole/20261028_GRIM/blob/79a20e3cfe59d23d53ec8cabf4fad66f2d7fe26d/tools/GHOST/ghost_backend/twod/assembly/native/far.c) assigns one observation node per AVX-512 lane. A masked load fills the unused eighth lane with a duplicate of a valid node. The fast path verifies all distances are in the same half-open interval before writing a contribution. It then reuses the same coefficients while preserving the order of Horner evaluation, projection and both quadrature sums. An interval crossing returns the pair to the original kernel. Missing instruction support, other orders, single-layer-only and direct-flux evaluations retain their existing quadrature. A five-point prototype was discarded after timing regressions in exploratory tile replays.
2. Weighted P1 scatter compacts valid column destinations once per local basis index. It retains the order of repeated contributions and existing fused versus ordinary complex arithmetic. Two arrays of 512 64-bit indices bound the stack scratch at 8 KiB per active call. Strided and out-of-range shapes use the previous route.
3. [Weak derivative contraction](https://github.com/14cole/20261028_GRIM/blob/79a20e3cfe59d23d53ec8cabf4fad66f2d7fe26d/tools/GHOST/ghost_backend/twod/operators.py) uses the constant P1 endpoint derivatives. If T is the ordered sum of the four single-layer planes, their derivative contribution has planes T, −T, −T, T. The remaining normal term is subtracted in the original arithmetic order. Higher polynomial orders retain the general contraction.

## Accuracy and physics

The [full-row audit](q/results/audit.csv) uses the prior revision's same-mesh dense LU as the reference. Both the original and optimized compressed runs solve the same excitation columns. Every all-row check uses the dense matrix product and the dense factor's physical and equilibrated scaling. The field check divides the complex difference by the reference peak separately in VV and HH. All existing limits are preserved.

Across **55 paired configurations**, all 39,710 columns on each arm passed. All solution-block and complex field hashes agreed exactly between the two compressed revisions. These include repeated configurations under different settings.

| Worst over all audits | Measured | Limit |
|---|---:|---:|
| Physical backward error | 6.8531e-13 | 1e-12 |
| Equilibrated backward error | 3.4931e-13 | 1e-12 |
| Complex field vs dense LU | 1.407e-11 | 1e-10 |

Worst above-floor magnitude and phase discrepancies were 1.56e-9 dB and 1.57e-8 degrees. The error floor for this diagnostic is −80 dB of each channel peak.

* The main panel spans imperfect and perfect conductors, linear impedance tapers, disjoint cards, magnetic and lossy dielectrics, coated and nested bodies, multiple bodies, gaps, attached cards and floating sheets. The extended set includes a skewed high-contrast core, near contact, three layers, nonsymmetric lobes, and eight P2/P3 controls. Additional checks exercise projection, forced tiled solves, four solver threads, and mesh refinement. Cases repeat across groups. Counts include both 0 and 360 degrees.
* [Bistatic](q/results/bistatic.csv) tests use 24 incidence angles by 360 observation angles in each polarization on eight geometries. Maximum complex discrepancy was 5.63e-13 of channel peak. The largest change in scattering-to-extinction ratio extrema was 8.89e-14. The PEC ratio was unity to displayed precision. Lossy cases dissipated energy. Some discrete reciprocity errors are on the order of 3e-5 on both paths. Agreement with a dense solve alone cannot establish physical convergence.
* [Two-interface cylindrical series](q/results/cylinders.csv) uses radii 100 and 45 mm, relative permittivities 3.4−0.08i and 100 at 1 GHz, and both polarizations. Truncations at harmonics 24 and 32 agree within 1e-13. The maximum relative discrepancy at 192, 384 and 768 sides decreased from 1.33e-3 to 3.36e-4 and 8.45e-5. This second-order trend is the same for dense and compressed solves. The geometry and basis still set a much larger error than the assembly optimization.
* [Deep-null probes](q/results/null.csv) cover a PEC, a pair, a magnetic body and a coating. Of 15,176 samples, 603 were below −80 dB. Their largest absolute error relative to the appropriate channel peak was 6.44e-14. The weakest signal was about 3.7e-16 of peak. Phase comparisons apply only at or above −80 dB. The largest such phase difference on these probes was 2.96e-8 degrees. The proposed 1e-5 dB and 1e-5 degree validation targets are diagnostics only.

## Safety and reproduction

* [Solver tests](q/results/suite.txt) passed 194 tests. [Native checks](q/results/diff.txt) compared 1,024 varying far-block calls and 512 weighted scatter calls per build against the prior library. The current build, a build disabling the new vector path and a build without AVX strips agreed byte for byte. The last still allows guarded FMA where supported. [AddressSanitizer and UBSan](q/results/safety.txt) also passed in both builds. The random cases include panel masks, boundary crossings, normal orientations, repeated and omitted destinations, and varying tensor strides in the separate unit tests.
* [Compatibility](q/results/compatibility.csv) on a PEC and a nested dielectric includes simulated missing far and scatter paths, AVX strips disabled and projection plus direct-flux options requested. The Python and no-AVX paths matched the reference compressed fields exactly. The combined diagnostic options produced up to 7.02e-13 of peak difference against dense LU. This last comparison changes algorithm options too.
* [Resource probes](q/results/resources.txt) preserved an upfront refusal for a 0.01 GiB limit. Injected retained-storage exhaustion triggered the established tiled fallback with 1.21e-13 peak field error over four incidence directions. A cancellation checkpoint propagated KeyboardInterrupt. No real out-of-memory event was induced.
* [Native manifests](q/results/manifests.json) matched all eight binary and source pairs and 64 declared exports. The changed Linux library and cross-built Windows DLL were each rebuilt byte for byte. Linux tests ran on an AVX-512 capable Xeon Platinum 8573C in a four-CPU cloud allocation. Windows was cross-compiled only. No macOS or physical older-CPU test was performed.

[Reproduce](REPRODUCE.md) · [Offline verifier](verify.py) · [Integrity inventory](SHA256SUMS) · [Delivered test cases](https://github.com/14cole/20261028_GRIM/blob/79a20e3cfe59d23d53ec8cabf4fad66f2d7fe26d/tools/GHOST/tests/test_twod_p1_construction.py)

## Processor dependence

On a separate [eight-case rerun](q/results/variants_stock_medians.csv), the three builds used the same inputs in reversed process order. The control compiled out only the new AVX-512 branch. It retained ordered scatter and the P1 weak contraction.

| Implementation | Wall sum (s) | Assembly sum (s) |
|---|---:|---:|
| G2D-0074 | 60.04 | 28.65 |
| New scatter and contraction, previous vector path | 59.14 | 27.76 |
| Full candidate | 56.25 | 25.65 |

Most of the measured improvement came from the seven-point vector path. The 1.5% wall advantage without it is within the noise of these tests. An AVX-only processor was not directly tested. Seven of eight wall medians improved for the full candidate. The small airfoil was 4.0% slower here despite a modest win in the main panel. This spread is one reason to evaluate multiple families and to avoid promising a gain on a particular request.

## Four threads per solve

Four fresh pairs on each of four P1 geometries ran one process at a time with assembly and BLAS set to four threads. The first two pairs gave a +1.77% aggregate wall change, so the study was extended by two more reversed pairs on every case. All original runs are included. On the full [four-thread panel](q/results/multi_stock_medians.csv), the sum of wall medians changed from 22.05 to 22.38 s (+1.50%) and assembly changed from 9.25 to 9.40 s (+1.58%). 2 of the four wall medians improved.

| Case | Wall change vs 0074 | Assembly change |
|---|---:|---:|
| fin | -0.20% | -0.69% |
| prism | -0.56% | +2.17% |
| insert | +1.12% | +2.29% |
| loose | +4.95% | +2.14% |

The one-thread result does not establish a four-thread speedup. This study does not identify the cause of the difference. A desktop follow-up should separate the time spent inside the seven-point kernel and scatter from thread scheduling, other quadrature orders and factorization. Preserve the worker count, BLAS settings and the active CPU feature set in each pair.

All 232 timing runs across the main, scale, processor comparison and four-thread cohorts reproduced their respective G2D-0074 reference fields byte for byte. The matched numerical ranks, coefficient counts, sum of retained operator bytes and number of solved right-hand sides were unchanged. See [four-thread pairs](q/results/multi_matched_delta_pct.csv) and [kernel comparison pairs](q/results/variants_matched_delta_pct.csv).

## Interpretation and next step

One-thread experiments used four concurrent lanes pinned to separate logical CPUs, each processing fresh jobs sequentially with both orders represented. Lane occupancy decreases as queues finish. Comparisons are sums of case medians in each cohort. They do not predict the elapsed time for a broadband sweep. Runtime variation includes system load, imports, clock changes and memory allocation. Two or three repetitions in most cases support a directional estimate. They cannot reliably settle a small change on a single geometry.

Retain G2D-0077 as a research candidate. Prioritize a separate matched Windows trial with a direct check of the CPU feature query and active kernel usage. Test larger mixed-material scenes and long sweeps before an integration decision. If the vector path is unavailable, validate the portable remainder independently. There is no additional user option. Return to the complete G2D-0074 checkout, including its native binaries and manifests, to roll back.
