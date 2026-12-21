# G2D-0054 · Sharing work between polarizations

**Research disposition · Keep the sheet prototype for a memory study. Drop the two sampling changes from the integration queue.** At 15,220 unknowns sharing the assembly work and using the earlier endpoint kernel saved 26.7% of total time on two impedance strips. Peak RAM rose 18.6%. Across eight families the broader sampling changes saved just 0.7% and 2.4% in the median. Neither is a convincing general improvement. This evidence changes no production code, options, forecasts or acceptance tests.

[Reproduce](REPRODUCE.md) · [Experiment code](candidates.py) · [Raw timing rows](results/timings.csv) · [Paired scores](results/paired.csv) · [Dense audits](results/audits.csv) · [Larger comparisons](results/scale.csv) · [Verifier](verify.py)

## Scope and source revisions

Cloud Linux experiments on 21 December 2026 UTC. The study starts from [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). The radial kernel and original panel are frozen at [70192d4c196c2fefe194e7c378101eab000f526c](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/README.md). Larger inputs and archived reference hashes are pinned at [9ba067122cd18a3858227f4a546b7530c8423b4a](https://github.com/14cole/20261028_GRIM/blob/9ba067122cd18a3858227f4a546b7530c8423b4a/README.md). The two existing review requests concern those two earlier studies. The new experiments have no independent or desktop sign-off.

One Linux x86-64 Xeon Platinum 8573C host, 16 GiB memory cap and four cores of CPU quota. [Tool versions and native hashes](results/host.json). Three paired fresh-process comparisons per timed case, one thread and fixed affinity per timing lane. Other lanes ran concurrently. Primary comparisons use 361 azimuths and both polarizations on identical meshes. Only the 210 dedicated timed processes contribute to the paired scores. Captures, dense references, scale probes and stress tests are separate. Repeats matched each arm's own field digest. Platform and shared-host drift limit time resolution. The scope is solver workloads, with no inference about full desktop sweep latency.

## 1 · Compute the shared sheet kernels once

For a pure P1 impedance sheet, the two polarizations use different combinations of the same free-space interactions. Request the pair in an admitted hierarchical plan. Produce the single layer and the weak hypersingular operator together for compatible queries. Keep the impedance laws, endpoint handling, coefficient error propagation and verification in the original solver. The research implementation uses a short-lived query cache, restricts the traversal to compatible orders, polarizations, meshes and wave numbers, and falls back for incompatible or large requests. Sharing changes the fit and can change the last digits. The earlier radial integration is an independent change for eligible touching panels.

The cache by itself was inactive because stock did not request this pair. The original inactive probes remain in the dense table as fuse and combo. Joint requests without the shared traversal are marked joint. Dual means the paired request and shared traversal. Together adds the radial kernel. Other material formulations use different assembly paths, some already paired. The sheet result does not transfer to them by assumption.

| Workload | Unknowns | Stock → together, wall seconds | Radial only | Dual only | Together | Peak RSS change |
|---|---:|---:|---:|---:|---:|---:|
| Bent linear taper | 1,422 | 8.09 → 6.03 | −10.7% | −24.2% | −26.2% | +5.3% |
| Two separated strips | 1,331 | 8.28 → 6.55 | −8.2% | −20.5% | −22.9% | +6.9% |
| Warped strips, 3.5 GHz | 2,092 | 13.84 → 8.94 | −7.7% | −27.6% | −34.0% | +5.9% |
| Warped strips, 3.8 GHz | 1,589 | 9.94 → 6.93 | −8.2% | −23.2% | −28.4% | +6.0% |
| Warped strips, 16 GHz | 15,220 | 72.24 → 53.11 | separate study | unmeasured | −26.7% | +18.6% |

Wall columns are separate medians. Changes use the median of the adjacent pair ratios. Related strip controls reuse outlines. These are five workloads and **15 of 15** faster paired trials, with fewer independent geometric families than trials. At 16 GHz the median assembly time fell from 51.67 to 32.27 seconds. Geometry requests fell from 45.97 to 25.07 million. Peak RSS rose from 920 to 1,091 MiB. Summed operator storage barely moved from 399.66 to 399.96 MiB. Simultaneous construction is a plausible source of the extra peak, which needs allocation profiling.

Five smaller controls including a new three-sheet taper have dense references. Across joint, dual and together, the largest field difference was 5.39e-13 of channel peak. Maximum physical and equilibrated backward errors were below 3.45e-13 and 3.11e-14. The [transfer checks](results/stress.csv) cover additional fit seeds and one versus two threads on three sheets. The fixed-seed field hashes match across thread counts. The P2 control bypassed pairing and matched the stock results exactly.

**Scale limits.** At 15,220 unknowns the maximum field difference from the stock compressed solution was 6.03e-12. Every column passed an independent full-matrix residual calculation, detailed below. On a different 29,937-unknown three-sheet problem at 12 GHz, one Automatic capture per arm gave 296.16 → 268.24 solver seconds and 1,893 → 2,364 MiB peak. Geometry requests fell from 154.79 to 78.48 million, and the maximum field change was 6.18e-12. The timing includes vector recording. On an asymmetric IBC-backed coating at 6.4 GHz, 15,684 unknowns, the radial kernel alone yielded 159.41 → 158.96 seconds, 1,362 → 1,361 MiB, field change 2.40e-12. These last two pairs are exploratory. [Fan](results/rows-fan.json) and [shell](results/rows-shell.json) checks used 320 fresh stratified stock rows per channel against every RHS. The maximum physical estimates were 5.06e-13 and 1.83e-13. This leaves the other rows, equilibrated errors and independent dense fields unverified for these two cases.

## 2 · Fewer or adjacent initial samples

Lean reduces the initial cross-approximation row budget. Adj keeps that budget but samples neighboring positions within evenly spaced strata in spatial order. Both retain the original stopping criteria and probes. They affect the initial proposal only when the caller has not supplied rows. The working hypothesis was that smaller batches or better local coverage could avoid redundant far queries. Subsequent sampling often recovered the nominal saving.

| Family · two cases each | Lean wall | Adj wall |
|---|---:|---:|
| PEC | −0.46% | −3.69% |
| Impedance boundary | −1.64% | +0.63% |
| Impedance sheets | +0.62% | +0.61% |
| Dielectric and magnetic | +0.63% | −4.29% |
| Coatings | −2.46% | −1.29% |
| Nested interfaces | −4.20% | −7.35% |
| Multiple bodies | +3.98% | +1.73% |
| Mixed sheet and body | −0.95% | −3.57% |
| **Median of families** | **−0.70%** | **−2.43%** |
| Excluding the airfoil | −0.64% | −2.10% |
| Second member only | +0.11% | −2.44% |

[Aggregates](results/families.json) use the median by case, then family, then across families. Lean won 27/48 timed pairs and Adj 31/48. The worst case medians were +5.11% for Lean on islands and +2.69% for Adj on the impedance lip. Coefficient requests changed by −0.22% and −0.71% across families. Peak memory changed by less than 0.15% on this measure. The overlapping runtime variation and mixed signs do not warrant another setting.

The 16 cases span 1,331–2,127 unknowns and one airfoil. All **34,656** dense comparisons across three arms, 16 cases and 722 columns passed. Worst physical backward error 6.15e-13, equilibrated 9.34e-13 and complex field discrepancy 2.42e-11 relative to each channel peak. Maximum magnitude and phase differences above −80 dB were 6.30e-9 dB and 3.12e-8 degrees. There were no samples below −80 dB here. Retain the existing 1e-12 residual and 1e-10 field comparisons. No new engineering threshold is adopted.

## 3 · Full-row checks reveal a large inherited failure

[Full audit code](full.py) rebuilt the uncompressed stock matrix one polarization at a time, checked the mesh, excitation and coefficient hashes against G2D-0052, and evaluated every row of every returned solution. This is a full matrix-vector residual check without a new dense factorization at 15k. All four reduced controls reproduced the earlier dense residual checks within 3e-15 absolute with identical counts. The first two development checks were repeated using the native table context before recording the final results.

| Larger case | Unknowns | Maximum physical | Stock equilibrated | Radial equilibrated | Columns over 1e-12 per arm |
|---|---:|---:|---:|---:|---:|
| Closed impedance | 15,263 | 3.75e-13 | 7.87e-14 | 7.87e-14 | 0/722 |
| Lossy magnetic | 15,486 | 6.10e-16 | 1.11e-13 | 1.11e-13 | 0/722 |
| Two sheets | 15,220 | 5.54e-13 | 6.18e-14 | 6.18e-14 | 0/722 |
| Offset dielectric | 15,000 | 3.37e-13 | 4.58e-12 | 4.58e-12 | **722/722** |

The combined sheet experiment also passed all columns at 15,220 with physical 5.31e-13 and equilibrated 5.26e-14 or better. See [TE](results/full-cards-TE.json) and [TM](results/full-cards-TM.json). For the offset case, both [TE](results/full-skew3750-TE.json) and [TM](results/full-skew3750-TM.json) exceed the equilibrated limit in both batches. Stock and radial agree closely with each other even when the full-row check fails. This finding limits the earlier sampled evidence. It does not establish the cause or the physical field error.

Three new timed magnetic pairs gave 79.44 → 74.55 seconds median, −6.22% by paired ratio, with effectively flat peak RAM. On the offset problem the paired median was −5.17%, but the first pair slowed by 36.52% and total time across three pairs increased. Preserve that result. No speed recommendation for this case.

## 4 · Physics, stress and tests

The [two-interface cylinder series](https://github.com/14cole/20261028_GRIM/blob/70192d4c196c2fefe194e7c378101eab000f526c/circle.py) uses a 45 mm core with relative permittivity 100, outer radius 100 mm and shell permittivity 3.4−0.08i at 1 GHz. Raising the modal limit from 22 to 27 changed the reference by less than 1e-15. Across dense, stock, Lean and Adj the two channels converged by about 4× from 384 to 768 sides per interface. The larger channel error against the continuous solution fell from 3.36e-4 to 8.46e-5. This is evidence for second-order convergence on this circle only.

On 384 sides, 174 stock columns exceeded the equilibrated target and both proposals cleared them. At **768 sides all three compressed arms failed 722/722 equilibrated checks**, at up to 9.61e-11. The stock field comparison exceeded 1e-10 in 26 columns, Lean in 40 and Adj in zero. Adj's change in the output metric does not resolve the underlying residual problem. Keep both geometry sizes as stress cases.

[Physics driver](physical.py) also compared four bistatic geometries at 24 incidences × 360 observations × two polarizations, with a fresh dense reference and three compressed arms per case. All 207,360 complex comparisons were within 1.78e-12 of channel peak. Maximum normalized reciprocity defects were about 2.80e-6 on the lossy magnet, 9.92e-8 on PEC and below 4e-13 on both sheet cases. PEC integrated power differed from unity by at most 3.84e-7, with the lossy and resistive controls below unity. Extrema of power ratios and reciprocity defects agreed with dense to within 1e-10. These checks address the tested excitations, discretizations and materials.

[Tests](results/tests.json) passed 188/188 separately on stock, Lean, Adj and together, plus three targeted tests for sampling budgets, fallback eligibility and cleanup on error or interruption. No skips. This remains a process-local prototype. Shared-host cold runs, the partial P2 control and isolated P1 workloads do not cover production adaptive sizing, memory refusal under real pressure, arbitrary junctions, interrupted paired builds, independent Windows benchmarking or broad production sweeps.

## Decision

1. Keep the stock production method. Archive both far-sampling proposals. Resume broad work only with a mechanism that reduces measured common cost across different operators.
2. Profile and cap the lifetime of the second polarization's retained blocks before considering a sheet optimization. Require new unseen shapes, admission and cancellation tests, and native Windows measurements before any adoption.
3. Separate the retained-system residual and operator approximation on the 15k skew case and the 768-side control. Keep the physical and equilibrated checks distinct. Do not infer accuracy from two compressed answers agreeing.
