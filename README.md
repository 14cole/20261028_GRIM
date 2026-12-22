# G2D-0056 · Multilayer accuracy and paired sheet memory

**Research evidence on Linux.** Keep the guarded nested fit and the smaller sheet workspace for independent review. Hold automatic selection. The project has one unchanged production solver, no new user options and no change to any numerical gate or RAM forecast.

[Dense audits](results/audit.csv) · [Fixed-seed panel](results/fixed.csv) · [Timing medians](results/medians.csv) · [Every compressed run](results/runs.csv) · [Reproduce](REPRODUCE.md)

The baseline is [main at 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4). The sheet comparison starts from [G2D-0054](https://github.com/14cole/20261028_GRIM/tree/0f802f6c6c865bfead62ea69cb7e576017724836). [Fable's independent review](https://github.com/14cole/20261028_GRIM/tree/45507a6fcb21ba4a4b56528db9d4a6a4759b3b40/audits/claude-2026-12-20/ghost-2d-g2d-0054-review) concerns that earlier version only. All G2D-0056 experiments used separate processes and disposable sources. No other session was needed to run them.

## 1. Nested transmission systems

The first experiment held the mesh, basis, frequency and angles fixed. The 15 cases range from 1,510 to 3,522 unknowns and include concentric, offset, rotated and distorted outlines, polygonal and smooth bodies, two and three interfaces, lossless, lossy and magnetic media, P1 and a P2 control. Each has 361 incident angles including the repeated endpoint, VV and HH. Counts below refer to columns, with overlap possible between metrics.

| Comparison on the fixed panel | Physical above 1e-12 | Equilibrated above 1e-12 | Field above 1e-10 |
|---|---:|---:|---:|
| Baseline | 0 | 4,226 | 1,595 |
| Stronger row fit alone | 0 | 361 | 173 |
| Fit with solve check | 0 | 0 | 0 |

On this panel the final candidate reduced the worst equilibrated error from 6.06e-10 to 5.44e-13 and the worst field error from 7.18e-9 to 7.48e-11. This is 10,830 columns per arm. The seed study below is separate.

Across the fixed cases the median increases were 1.3% for retained operator bytes, 1.6% for coefficient requests and 16% for maximum rank. The largest magnitude and phase differences from dense LU were 2.55e-9 dB and 1.39e-8 degrees respectively, rounded up. The weakest field was only about 34 dB below peak, so this panel supplies no evidence about phase near deep nulls.

The field metric is complex error divided by the maximum reference amplitude in that channel. All-row backward errors use independently assembled matrices. The captures store a digest for every excitation and solution batch. If two runs match in all solution and excitation bytes, mesh, fields and solver statistics, the table carries the same audit across and names the original tag. This avoids counting duplicate references as new evidence.

### What changed

1. [Fit](layers.py) only the nested transmitting layout in the calibration experiment. The layout must have more than one interface, no negative region, and at least one interface between two internal regions. Sample both densities at common sites and keep the existing weighted fit allowances. The extra multiplier derived from near-row peaks is raised to 1.5. The column multiplier keeps its original power. This changes what the low-rank fit preserves. It leaves the actual equations and the final validation in physical coordinates. The original multiplier is capped at eight, so the effective row multiplier can reach 22.63.
2. [Check](scoped.py) the equilibrated residual on the retained operator during direct solves and angular reconstruction. Reuse the existing bounded correction mechanism on failing batches, including the original physical and exact-sample checks. A reconstructed batch failing its checks takes the existing direct retry. All-row checks against the independent dense matrix remain offline.
3. Separate the fit and solve errors. With exact matrix A, stored approximation H and solution x, the residual is b−Ax = (b−Hx) + (H−A)x. A retained-system check can detect the first contribution. It cannot certify the second. The maxima of these terms need not add.

The ablations were consequential. On the 768-side per boundary, relative-permittivity 100 cylinder, sampling paired densities alone still left 361 equilibrated misses. Current weighting also cleared that particular cylinder. On the 400 control, existing weighting left 361 misses. Stronger rows alone still left 361. With the solve check, 43 basis columns were corrected and the final worst equilibrated error was 4.52e-13. Corrected basis columns and returned incidence columns are different counts.

### Large independent check

The [VV](results/full-skew3750-TE.json) and [HH](results/full-skew3750-TM.json) checks use a rotated eccentric 15,000-unknown transmission system at 3 GHz. A separate single-buffer dense LU provided fields for all 722 columns. Every incoming vector was compared with a frozen excitation hash. Reprojecting each compressed solution reproduced its reported fields within 5e-15 of channel peak.

| Measure | Standard | New fit |
|---|---:|---:|
| Equilibrated misses | 722 | 0 |
| Worst equilibrated | 4.58e-12 | 1.81e-14 |
| Worst physical | 3.37e-13 | 9.45e-14 |
| Peak-normalized VV | 7.84e-11 | 2.17e-11 |
| Peak-normalized HH | 6.55e-11 | 1.21e-11 |
| Coefficients requested | 80.84 M | 88.33 M |
| Maximum operator rank | 46 | 92 |
| Retained operators, sum | 843 MiB | 944 MiB |
| Diagnostic peak RSS | 1,556 MiB | 1,661 MiB |

In the first VV batch the retained term was 3.02e-15 while the operator term was 4.58e-12. The new operator reduced that contribution to 1.51e-14. An extra solve alone could not correct this problem. The large captures include residual instrumentation, so their wall times are unsuitable for speed claims.

### Avoiding repeated scaling work

The extra check initially recomputed the same row and column scales for each group of right-hand sides. [Cache the scales](cached.py) on each eligible operator, using the existing reset at every reassembly. At 15,000 unknowns the two polarizations allocated 480,000 bytes of scales in total and reused them 50 times. Time in the angular stage fell from 176.4 to 14.3 s and total solver time from 309.7 to 147.1 s. Peak RSS was essentially unchanged at 1,661 MiB. This single pair measures overhead in the guarded prototype. There is no matched stock speedup claim.

[All seven comparisons](results/cache.csv) include two orders for each smaller case. For contrast 100 the angular stage fell from 3.23–3.50 s to 1.55–1.58 s and for contrast 400 from 2.48–2.64 s to 1.24–1.27 s. On the eccentric shape it was nearly flat. [Full captures](results/runs.json) on the 15 fixed cases and the large control compare all four batches per case against the uncached version. They match in solution and excitation hashes, field hashes, operator statistics and condition estimates. These 16 checks establish equivalence on the same cases. They do not expand geometry coverage. See the [rebuild, failure and independence checks](results/tests-cache.txt) and [cached regression suite](results/tests-cached-suite.txt).

### Limits and cost

**One of nine fit-seed trials failed the field target.** With three fits each for the eccentric, magnetic contrast-100 and concentric contrast-400 cases, all physical and equilibrated checks passed. One alternate seed on the magnetic geometry gave 123 field misses and a peak error of 1.53e-10. Even there the maximum equilibrated error was only 4.21e-13. A diagnostic quarter-size fit tolerance of 2.5e-13 passed all nine samples, worst field 7.11e-11. On the 400 control this increased operator storage from 137.6 to 227.2 MiB at the fixed seed and rank from 62 to 111. Keep this diagnostic out of the default path.

Before adding the scaling cache, we timed each arm three times with the same input and thread count, reversing the order for the middle pair. Seconds measure solver wall time. Extra checking is an accuracy cost.

| Nested case | Stock seconds | Candidate seconds | Peak MiB stock → candidate |
|---|---:|---:|---:|
| Eccentric internal boundary | 5.74 | 5.57 | 221 → 221 |
| Magnetic, contrast 100 | 13.74 | 15.93 | 383 → 391 |
| Concentric, contrast 400 | 12.74 | 13.41 | 360 → 369 |

## 2. Shared impedance-sheet assembly

The earlier experiment evaluated the TE and TM kernels together on compatible P1 sheets and kept the TM matrix during TE factorization and solution. The high-water mark often occurred later, when reconstruction work arrays overlapped that matrix. The new [workspace experiment](memory.py) defers a full independent copy of the TE projection weights until projection, storing only the exceptional endpoint values while solving. The RHS and its pinned zeros remain intact. It also releases obsolete angular arrays, reuses private arithmetic results and calculates the relative residual in 32-column slices. Every angle is still checked. No disk spool, reduced precision, mesh change or looser acceptance is involved.

| Case | Reference | Seconds | Peak RSS MiB |
|---|---|---:|---:|
| Two warped strips, 15,220 | Stock | 118.66 | 920 |
| Same | Earlier shared | 81.12 | 1,096 |
| Same | Smaller workspace | 81.75 | 1,007 |
| Three strips, 29,937 | Earlier shared | 246.14 | 2,363 |
| Same | Smaller workspace | 236.59 | 2,107 |

The 29,937 pair saved 256 MiB (10.8%). The 15,220 case used three rotated triplets. The new workspace recovered 89 MiB, about half the earlier extra RAM. Peak remained 9.4% above separate assembly. Total time was 31.1% below stock. Relative to the earlier shared path, the median time difference was under 1% and individual timings varied. The 29,937 case has one fresh run per arm. The previous [scale control](https://github.com/14cole/20261028_GRIM/blob/0f802f6c6c865bfead62ea69cb7e576017724836/results/scale.csv) used roughly 1,893 MiB with separate assembly. That figure is historical. Maintain conservative admission.

On five smaller sheet cases, including bent, tapered and separated multiple sheets, the smaller workspace kept the shared field, solution, excitation and operator records identical. Worst field against dense was 5.38e-13. The ramp and short strips saved less than 1 MiB each. The other three saved about 7–10 MiB. The changes benefit larger batches more. The 15,220-unknown capture matched the [earlier mesh, all four excitation and solution hashes](https://github.com/14cole/20261028_GRIM/blob/0f802f6c6c865bfead62ea69cb7e576017724836/results/manifest-scale.json) and both reported fields. The 29,937-unknown fields also matched the archived shared result exactly. Neither large sheet size has a fresh independent dense LU reference.

Early release alone, compact sampling and chunked operator products alone did little for overall peak on the 15,220 case. Capping batches at 181 changed field hashes and was excluded. A more aggressive version reached 987 MiB in one diagnostic run, at the cost of extra operator products and a less stable timing comparison. Keep the simpler version as the lead.

## 3. Physical verification and boundaries

- The [independent concentric series](results/series.json) checks both polarizations. Doubling polygon sides from 384 to 768 lowered the worst relative error from 3.36e-4 to 8.45e-5. The dense and candidate errors track one another. The 400 control still differs from the continuous solution by about 0.00058 dB and 0.00468 degrees. Agreement on one mesh does not remove discretization error.
- The bistatic checks covered 24 incident directions by 360 receivers by two channels. On the [lossless shape](results/physics-weak-integrated.json), maximum power imbalance was below 4.4e-7. On the [eccentric shape](results/physics-ecc-integrated.json), peak field error dropped from 1.69e-9 to 3.72e-11. The [three-layer shape](results/physics-stack-integrated.json) and [sheet fan](results/physics-fansmall-integrated.json) were within 9.4e-13 and 8.3e-14 respectively. Lossy cases remained passive. Reciprocity defects tracked dense discretization on the nested examples.
- Twelve controls across PEC, impedance boundaries, individual dielectric and magnetic bodies, coating, separate bodies, sheet bridges and a loose sheet retained stock field hashes. The airfoil was one control.
- The standard control matched all baseline solution batches and fields on the three high-contrast stress cases. Four-worker dense comparisons on two nested and two sheet configurations passed, worst field discrepancy 5.33e-11. The [default](results/tests-default.txt) and [weighted](results/tests-weighted.txt) candidate suites passed 188 tests each. See also the [focused checks](results/tests-focused.txt).
- Experimental shortcuts used to probe scope are retained for diagnosis. The initial forced integration broke the existing standard-mode policy test. A first scope fix passed that test but leaked the correction into the unweighted extreme case. The final overlay binds the selection before constructing the solve wrappers. The legacy experiment is retained for reproduction. Earlier scratch setup errors are listed in the [recipe](REPRODUCE.md).
- Linux only, with a shared four-core quota. No native Windows comparison, general resonance guarantee, independent reference for every geometry, or exhaustive deep-null, cancellation and resource-pressure coverage. No claim of accuracy at every possible angle, material or mesh.

## Next decision

Validate the smaller workspace on native Windows before integrating. Treat the high-contrast result as evidence for targeting the approximation and the solve separately. Audit frequency and basis-order transfer, rank growth, the alternate seed failure and real headroom before choosing an automatic policy. No product change is authorized by this record.

## How to read the files

- [runs.json](results/runs.json) retains compact individual records, per-stage profiles, memory marks, seeds, checks and digests. [runs.csv](results/runs.csv) lists compressed runs. A timing tag beginning with time0 is an exploratory screen. Only the numbered series from 1 through 3, or the one fan pair, enter medians.
- [audit.csv](results/audit.csv) records each dense-reference comparison. Some reruns rechecked earlier arms. For totals use [fixed.csv](results/fixed.csv), which pairs the stock and scoped captures once per geometry.
- The unmodified solver is base. The existing weighted comparison is weighted. Pair changes the density sampling and its associated fit and truncation allowances without extra weighting. Row weights one axis, mild uses square roots of the existing weights, rows raises the test-side multiplier to 1.5. Guard adds retained-system checks and quarter further tightens the fit. Scoped uses the guarded rule only within the existing weighted configuration. Tags g0–g2 and q0–q2 are seed trials. Standard is the final unchanged-policy control. Scopedoff reproduces the earlier leakage. Integrated is the initial forced combined experiment, with no endpoint-kernel substitution.
- Together is the G2D-0054 shared sheet plus endpoint experiment. Light adds the shorter lifetimes, deferred TE cache and bounded relative-error work. Neither changes the stored operator size. No user choice is proposed. The other diagnostic labels are defined in [memory.py](memory.py).
- [Host and commands](REPRODUCE.md) · [Scorecard code](score.py) · [Scope selection](scoped.py) · [Independent large reference](audit.py) · [Offline verification](validate.py)
