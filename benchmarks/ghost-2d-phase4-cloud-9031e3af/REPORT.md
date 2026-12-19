# GHOST 2D · Phase 4 cloud investigation

**Recommendation** — Advance the rank-estimation patch for independent memory review. Test balanced weighting on coated geometries in isolation. Keep the current production behavior and thresholds. Give users one solver. Neither study supports a new accuracy setting.

Everything here was run privately on Linux using the reviewed QR, correction and recovery candidate on 9031e3af. No branches, PRs, production defaults or other sessions were changed. The Windows Phase 4 evidence at 8124e8c9 used the earlier support-only patch. The figures below are new Linux comparisons, with the same QR and recovery code in both arms.

## 1. Coating errors came from different parts of the operator

The earlier Windows data contained 154 matched requests. Even picking the better of two complete runs per request left 4,279 failed columns. Seventeen of the 18 affected requests belonged to one P3 high-permittivity coating family. I tested all 13 distinct meshes of that family at 1 GHz with 361 azimuths in VV and HH. Four mesh sizes were held out from the initial weight study. They are refinements of one geometry.

The existing experimental weighted fit (W) favors small row and column directions during matrix approximation. I applied additional powers to its multipliers, leaving the physical units and verification untouched. D squares the row multiplier and raises the column multiplier to 1.25. B uses 2 and 1.5 respectively.

| P3 coating, 9,386 columns per fit | W | D | B |
|---|---:|---:|---:|
| Meshes passing all numerical checks | 1/13 | 13/13 | 13/13 |
| Columns missing a residual limit | 3,025 | 0 | 0 |
| Columns missing the field target | 1,353 | 0 | 0 |
| Columns missing either | 3,654 | 0 | 0 |
| Worst equilibrated error | 2.19e−12 | 3.77e−13 | 3.32e−13 |
| Worst complex field error | 3.70e−10 | 9.39e−11 | 8.12e−11 |
| Median coefficient requests vs W | baseline | +5.4% | +11.1% |
| Median retained operator bytes vs W | baseline | +1.5% | +1.8% |

D is the less expensive candidate in this family. Its worst field error is within 6.1% of the target. B has more margin on this set. All three arms also met the proposed magnitude and phase thresholds on these meshes. The difference between them concerns numerical agreement with a discrete reference. These samples do not establish performance at deep nulls.

### Why more row weighting alone can hurt

On the 4,536-unknown coating, equating the smallest residual with the best field gave the wrong answer. Squaring only the row multiplier (R) cut the worst equilibrated residual from 2.02e−12 to 3.21e−13, but field misses rose from 80 to 162. Reducing the final SVD tail allowance from 0.5 to 0.125 as well (V) cut that residual to 9.21e−14 while increasing field misses to 449. The 4,392-unknown input showed the same direction. Uniform tightening is a poor selection rule.

I split the dense residual as b − Ax = (b − Hx) + (H − A)x. A is the original matrix and H is the retained approximation. For 15 selected directions I solved each contribution with the same dense LU and projected it to the complex field. The projection used the solver's far-field map. In W, unexcited rows contributed 92.7% of the row-scaled HH operator residual at the worst direction. In VV, the second block of equations on the exterior interface dominated field sensitivity.

| VV peak-normalized contribution | W | R | D | B |
|---|---:|---:|---:|---:|
| Retained solve | 2.91e−14 | 2.64e−14 | 2.35e−14 | 2.16e−14 |
| Exterior trace equations | 1.59e−10 | 2.36e−10 | 4.68e−11 | 2.12e−11 |
| Actual VV field discrepancy | 1.52e−10 | 2.36e−10 | 5.39e−11 | 2.23e−11 |

The maximum unexplained VV contribution was about 1.1e−12. The decomposition explains this case. The terms are complex, and their maxima can occur at different angles.

### Controls on other geometries

Ten additional configurations included a tilted bevelled dielectric pair, a skewed high-contrast nested dielectric, magnetic and skewed coatings, a PEC cylinder with a lossy coating and concentric dielectric cylinders. W passed seven configurations. D and B each passed nine. All fit variants met the engineering thresholds in these ten controls. The 3,656 columns per arm include shorter diagnostic angle grids.

On the skewed nested dielectric at 1.27 GHz, the field target was missed on 23 of 144 columns with W, 38 with D and 50 with B. Peak errors were 1.68e−10, 3.00e−10 and 1.59e−10 respectively. All three passed both residual tests. Even the lower worst error with B hid a larger number of misses. Neither D nor B is a suitable blanket change.

## 2. Mesh error and solver error

I computed independent cylindrical-wave solutions, cross-checking the analytic elimination against explicit interface matching and increasing the series cutoff from 24 to 36. Maximum relative errors of dense LU against the smooth-interface solution were as follows.

| Geometry | Coarser mesh | Finer mesh | Improvement |
|---|---:|---:|---:|
| PEC core, lossy coating, P3 | 6.76e−4 at 128 sides | 1.70e−4 at 256 | 3.98× |
| Dielectric core of relative permittivity 400, P1 | 3.32e−4 at 384 sides | 8.29e−5 at 768 | 4.01× |

The compressed fields followed the dense result to within 4.6e−11 of channel peak for W, D and B on these four meshes. Agreement with a fixed mesh and convergence toward the physical solution are separate tests. The two smooth references cannot certify an arbitrary nonsymmetric scatterer.

## 3. Why the weighted solver used more memory

A growth estimate of rank 119 made every calibration list at one level look too expensive to sample. The solver fetched them in full. Some were too large for the direct SVD shortcut. The remaining lists inherited the same high estimate without a measured cross rank. The result was a sudden increase in dense storage.

The alternative P uses ranks from successful direct SVDs to guide remaining lists. It reduced the total retained operators from 1,020.5 to 801.2 MiB on the weighted 6 GHz airfoil, leaving five dense far lists per polarization. The preferred research patch X changes only the initial guess for affected pilots. When every pilot would use a full query, it considers the previous measured rank with the usual margin. A pilot larger than the direct SVD limit can then use adaptive cross approximation. Here rank 74 gave a trial estimate of 89. Measured ranks control the rest. No tolerance, admission limit or rank cap changed.

### Airfoil at 6 GHz, P1, 17,060 unknowns, 361 angles, both polarizations

| Measurement | Weighted W | Weighted with X | Change |
|---|---:|---:|---:|
| Dense far lists per polarization | 32 | 0 | −32 |
| Retained operators | 1,020.5 MiB | 751.5 MiB | −26.4% |
| Shared coefficient requests | 59.66 million | 49.70 million | −16.7% |
| Peak RSS, median | 2,089 MiB | 1,719 MiB | -17.7% |
| Solver time, median | 84.12 s | 86.40 s | +2.7% |
| Assembly time, median | 58.12 s | 61.58 s | +6.0% |
| Maximum physical error | 1.26e-14 | 3.69e-14 | |
| Maximum equilibrated error | 1.83e-14 | 2.09e-14 | |
| Peak field error vs dense | 1.50e-12 | 1.57e-12 | |

The unweighted standard fit retained 718.4 MiB in a separate two-thread observation. X recovered about 89% of the added operator storage relative to that comparator. Peak process RAM includes additional allocations and has a different percentage saving. The four-thread timing pairs ran X/W then W/X. W took 83.85, 84.39 seconds and X took 86.18, 86.63 seconds. Both repeats matched their own audited fields bit for bit. The time penalty appeared in both pairs, mainly during assembly. Two pairs are insufficient to predict its size across hosts.

### Isolated cost controls

Each entry is the median of two fresh one-thread solves. The P3 input has 2,184 unknowns. The dielectric cylinder has 3,072 unknowns. Detailed timings and digests are in timing.csv.

| Case and fit | Solver seconds | Peak MiB |
|---|---:|---:|
| P3 W | 6.29 | 252.9 |
| P3 D | 6.40 | 254.2 |
| P3 B | 7.06 | 254.2 |
| P3 tight | 6.97 | 253.4 |
| Cylinder B | 12.11 | 405.5 |
| Cylinder B with X | 12.24 | 333.3 |


The moderate fit D took 1.6% longer than W on the timed P3 input. The stronger fit B took about 12% longer. W and tight both missed the field target on that mesh. D and B passed. On the nested cylinder X cut median process peak by 17.8% at fixed B, with a 1.1% increase in median time. Treat these short timings as indicative.

### Results beyond the airfoil

- On the 768-panel nested cylinder, D retained 218.7 MiB before X and 144.7 MiB with X. B went from 223.3 to 153.1 MiB. All four cases passed. The existing weighted fit alone retained 136.7 MiB but missed 72 equilibrated checks. X yields a saving at fixed fit. A comparison to the cheaper W configuration gives a different answer.
- On the skewed nested control B went from 206.6 to 171.0 MiB. The number of field misses fell from 50 to 48. D did not change. The reduction in memory does not resolve that accuracy problem.
- At matched standard and weighted fits on the bevelled body pair, high-contrast cylinder and small P3 coating, all six before/after field arrays were bit-identical. This includes existing failures. No new column crossed a numerical limit in the matched rank comparisons. The direction-by-direction comparisons of W to D and B show 18 and 27 newly failing control columns respectively, all in the skewed nested case.

There is a cost risk. In 35 synthetic tests on a 266 × 1,332 interaction list, true rank 74 required 38% of a direct query. Ranks 225 and 266 required 1.97 and 2.08 times the direct work because the solver fetched the exact list again when the factors could not save space. The retained product was exact for those high ranks. Test this risk on additional electrically large bodies, with limited RAM, before considering adoption.

## 4. Disposition and evidence

The rank patch passed 207 tests with default settings and the same 207 with projection checks and direct flux enabled. Three focused tests cover skipping pilots, preservation of existing estimates and forward, transpose and adjoint products. Patch application in clean scratch copies reproduced the tested files exactly.

Across 126 compressed-to-dense comparisons, the harness checked 68,264 returned columns, including intentional repeats and diagnostic subsets. Published limits were retained. Physical and equilibrated backward error must each be at most 1e−12. Complex error is normalized by the corresponding dense channel peak with a target of 1e−10. Magnitude and wrapped phase errors are reported separately against 1e−5 dB and 1e−5° down to −80 dB. All 126 monostatic comparisons passed these latter engineering checks, with peak magnitude and phase differences of 2.30e−8 dB and 1.24e−7°. The weakest monostatic field was about −64 dB. The separate bistatic test is described below. Numerical tests have value for detecting weak rows and regression even when the outputs meet engineering limits.

### Deep-null check

A separate 768-sided dielectric cylinder, P1 at 1.39414577 GHz, was illuminated from one direction. I sampled 498 bistatic observation angles per polarization, including points concentrated around a zero of the analytic smooth-cylinder VV field. These are observations from two right-hand sides per fit. They are excluded from the 68,264 monostatic columns.

The dense mesh reached −90.99 dB relative to its channel peak. For each of W, D and B, 114 of the 996 observations fell below −80 dB. In that range I used an absolute complex limit of 1.745e−11 of peak, since phase at an exact zero has no physical meaning. Worst observed error was 8.68e−14. At and above −80 dB, the worst discrepancies were 6.13e−9 dB and 2.84e−8 degrees. All three passed. The dense mesh differed from the smooth analytical field by up to 7.17e−5 of peak. The case exercises the threshold rule without establishing a general guarantee for physical nulls.

**Next steps**

1. Review 02 independently at fixed fit. Measure the peak on a second large, asymmetric input and the work on poorly compressible lists. Preserve the present memory protections. Evaluate a cost guard before making the pilot automatic.
2. Have native Windows repeat the 13 coating refinements, the separate 17,496-unknown coatLarge P3 case and the skewed nested counterexample with fixed QR and recovery. Keep D and B confined to the test harness. Test more validation seeds, loss and angle distributions.
3. Investigate sensitivity in the nested dielectric and at nulls on asymmetric shapes. Use the full dense regression alongside physical references. No selection rule based on condition number or a few sampled rows is supported here.

The offline explorer displays matched comparisons. See REPRODUCE.md for commands and metric definitions, anomalies.md for measurement limits, and REVIEW-HANDOFF.md for a scoped independent validation task.
