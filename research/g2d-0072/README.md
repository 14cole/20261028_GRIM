# G2D-0072 · Selective compression and native matrix assembly

**Decision — advance both native routines for independent testing. Retain the G2D-0071 accuracy correction.** The narrower correction saved memory on the non-nested route, but increased its total runtime and gave less residual margin on the projection stress tests. The new native code has a small general benefit and a larger effect on some separated panels. This study makes no change to the product, user options, automatic selection, resource limits or accuracy gates.

[Reproduction](REPRODUCE.md) · [Offline verification](verify.py) · [Pair medians](results/pairs.csv) · [All timing records](results/timings.csv) · [All-row audits](results/audits.csv) · [Pinned parent](https://github.com/14cole/20261028_GRIM/blob/343cca17877da8d333f1c599ef6a04941b8dbd8b/research/g2d-0071/README.md)

## What improved

The timing baseline is the **refined research solver from G2D-0071**. Main at 9031e3af supplied the independent, identical-mesh dense references. Each row below sums per-geometry medians of three fresh, interleaved one-thread process pairs. These totals describe the benchmark mix. They are not a continuous frequency sweep or a desktop runtime prediction. Negative changes indicate less elapsed time.

| Test | Before | After | Wall change | Assembly change | Median per-case RSS change |
|---|---:|---:|---:|---:|---:|
| 16 cases, compressed | 119.36 s | 113.13 s | −5.22% | −9.31% | −0.17% |
| Same 16, Automatic selecting dense | 89.26 s | 87.76 s | −1.68% | −5.47% | +0.09% |
| Six compressed cases, interval kernel alone | 42.84 s | 41.64 s | −2.82% | −8.26% | −0.09% |
| Four projection cases, narrower fit alone | 73.33 s | 76.87 s | +4.82% | +18.42% | −15.45% |
| Three larger transfers, native only on refined | 56.47 s | 54.24 s | −3.95% | −3.54% | +0.28% |

On the 16-case panel the combined changes reduced assembly time on 15 compressed and 14 Automatic cases. Total time fell on 12 and 9 respectively. The compressed total remains 3.47% lower with the strongest case removed. Gap improved 24.3% in this series. The recessed impedance case lip took 2.3% longer compressed and 6.6% longer in Automatic. The Automatic difference is small relative to host variation. Small end-to-end changes are inconclusive. No broad RAM saving appeared on this panel. The 16 cases cover asymmetric PEC, impedance, sheets, dielectric and magnetic bodies, coatings, nested bodies, multiple objects and sheet-to-body junctions. The airfoil is one member.

With the refined correction unchanged, the two kernels cut median elapsed time by 5.32% on sails (sheet and dielectric), 4.37% on talon (irregular conductor) and 0.86% on pebbles (two penetrable bodies). The final talon pair sped up on both arms as neighboring work ended.

We repeated the strongest improvement and the variable conductor with the other study lanes idle and the **refined** correction retained. Two more matched pairs per case put gap at 9.93 → 6.59 s (−33.6%, assembly −47.3%). Both pairs improved. Talon measured 12.70 → 11.66 s but its second pair was effectively tied (11.63 vs 11.64 s). Treat that effect size as uncertain. These selected repeats are separate from the headline totals. There are 278 timed processes in all, with all 722 outputs per process compared against the corresponding dense solution.

### Native changes

- [Adaptive interval integration](interval.c) and [wrapper](interval.py) evaluate single- and double-layer terms for two independent P1 subintervals. The weights remain in the original panel coordinates. The solver still selects subdivisions, quadrature rules, the derivative frame and singular corrections. We reuse the small-argument Hankel series with terms through order 12 in the squared argument. Both the distance and |kr| must exceed 1e−12, with |kr| at most 2 and passive k. A bounding check or failed native call falls back to the original vectorized integral. Memory and interruption exceptions propagate.
- [Far assembly](farbuild.py) specializes the AVX single-layer accumulator for linear bases using five through eight quadrature points. This preserves the interpolated table, strip selection, masks and order of each sum. It omits the derivative contraction when only S is needed. A rejected strip commits no partial sum before returning to the original logic. The independent global inlining variant gave inconsistent returns and is excluded.
- [Microbenchmarks](results/farbench.csv) time identical 144 by 144 blocks. The single-layer path saved about 16–21% against the shipped library over four workloads. Unchanged source rebuilt locally is also tabulated, as compiler effects matter. The kernel figure cannot be extrapolated to total solve time.
- [Kernel checks](results/checks.json) compare 768 interval trials including five ordinary fallbacks, 60 smooth independent 64-point checks and 630 separated blocks including masks, P1–P3 and direct flux. Threaded repeats agree. Maximum interval discrepancies were 2.34e−15 against the existing implementation and 3.66e−15 against the independent integral. Far outputs were bit-identical. [Additional checks](results/partial.json) compare dispatch and scalar builds on 216 inputs each, including upper rollback and lower refusal. Scalar compilation checks a code path on an AVX host.

## Where accuracy must be protected

The G2D-0071 weak-row policy is unchanged. [The experiment](limits.py) only varies fractions of the existing scaled tolerance when the nested representation is unavailable and every target has protected transmission rows. Requesting projection stresses this branch. The first fraction controls the cross approximation and the second controls the absolute recompression tail relative to the original budget.

| Research arm | Cross | Tail | Dense comparison |
|---|---:|---:|---|
| refined, G2D-0071 | 0.05 | 0.005 | 0 misses in 12,996 columns |
| onlycross | 0.05 | 0.05 | 0 misses in the same 12,996 |
| onlytail | 0.5 | 0.005 | 137 field misses in 2,888, up to 1.88e−10 |
| middle | 0.2 | 0.0125 | 71 field misses in 2,888, up to 1.18e−10 |

The first two arms cover four stresses at three construction and validation seeds plus six transfer cases. Initial screens keep all failures. Both failed alternatives passed physical and equilibrated residual tests. A tighter SVD alone cannot recover a direction missed during sampling.

| Projection case | Maximum operator rank | Median peak MiB | Time change |
|---|---:|---:|---:|
| extreme | 114 → 48 | 442 → 335 | +2.8% |
| xfer_p2 | 115 → 54 | 415 → 331 | +8.7% |
| pecnear | 145 → 52 | 309 → 276 | +7.4% |
| skew400 | 56 → 48 | 265 → 259 | −1.2% |

Despite fewer coefficients on xfer_p2 (9.09 M → 7.48 M) the narrower arm assembled 21.9% more slowly. Dense lists dropped from 20 to zero. Sampling, decomposition and small scattered fetches can cost more than direct contiguous fills. This is an association, not an isolated timing attribution. Only consider the narrower correction when a measured memory limit would otherwise force a costly fallback. No such selector is implemented.

## Numerical checks and limits

The combined arm couples the two kernels to onlycross. The tuned arm couples them to the retained refined policy. The timed broad panel uses combined, and the large transfer set uses tuned. [Full dense audits](results/audits.csv) compare each returned solution against the uncompressed operator and the exact RHS for that batch. Each case has 361 incident angles in VV and HH. The research checks require physical and equilibrated backward errors ≤1e−12 and complex field error ≤1e−10 of each channel peak. Magnitude and phase diagnostics use −80 dB as a reporting floor. No threshold was changed.

- Combined cleared all 24,548 columns in 34 geometries and discretizations, 768–4,172 unknowns. Maxima were 6.89e−14 physical, 5.42e−13 equilibrated and 7.08e−11 field. The eccentric case has the smallest field margin. [Previous study comparison](results/baseline.csv) matches all mesh, scene and dense reference hashes. Nineteen returned field digests differ, consistent with floating-point changes to integration. The earlier audit comparator is repair except where a refined comparison was available. The largest residual in the full panel was on ecc.
- Combined additionally cleared seven projection cases, six forced tiled cases, two mixed-material cases and a further forced tiled PEC test. Tuned cleared four projection cases, six ordinary cases and the forced tiled PEC test. These repetitions overlap the 34-case panel. The PEC stress has peak field error 1.24e−11 normally, 1.39e−11 with projection and 3.65e−12 on tiles for combined. These are Linux checks. The separate Windows study reported failures with G2D-0068, an earlier implementation. Exact cross-platform input identity and native Windows performance are outstanding.
- [Concentric series](results/convergence.csv) gives near second-order convergence. HH relative field discrepancy decreased from 1.33e−3 at 192 sides to 8.45e−5 at 768 sides, matching dense convergence. Physical discretization dominates algebraic differences here.
- [Eight bistatic comparisons](results/physics.csv) changed reciprocity defects by at most 1.18e−13 and scattering-to-extinction ratios by at most 9.65e−14 relative to dense results on the same meshes. Agreement with the reference does not bound absolute discretization error for other geometries.
- [Deep nulls](results/nulls.csv) include 603 points below −80 dB among 15,176 samples. The largest peak-normalized complex error below that floor was 6.45e−14. Above it the largest magnitude and phase differences were 4.80e−9 dB and 2.94e−8 degrees. Phase is undefined at an exact null.
- [188 tests](results/suite.csv) passed. [Resource probes](results/resources.csv) exercised a planning refusal, forced hierarchical storage refusal followed by a tiled result within 1.01e−13 of dense, and a propagated cancellation.

## Evidence boundary

Linux x86-64 Xeon Platinum 8573C, four CPU equivalents, GCC 14.2.0, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Other benchmark lanes ran on the host, with jobs pinned to separate logical CPUs. Wall measurements include startup and shutdown. Reported assembly is the hierarchical assembly stage if present and the operators stage otherwise. Memory is per-process high-water RSS. The timing harness records dense field agreement for all outputs. It performs all-row residual checks in separate audit processes to avoid perturbing timings.

These results support a wider platform test of the native changes. They do not establish all-geometry guarantees, a speedup for every scene or a production-ready Windows build. No Windows or macOS run, peak-memory admission redesign, condition estimator modification or full 1–10 GHz sweep was performed in this study. The earlier compiler exploration included a target-attribute mismatch on an attempted inline shortcut and an existing possible-uninitialized warning under extra warning-as-error flags. The measured far libraries use the same release compiler flags across variants. No failed compile is included as a timed result.
