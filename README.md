# GHOST 2D · Reducing far integration work

**G2D-0044 · Linux CPU experiment · 21 December 2026**
[Assignment](https://github.com/14cole/20261028_GRIM/blob/7d27d89f497668007a9513abaaad9aaff39474e6/orchestration/assignments/G2D-0044-v001.json) · [Methods and source pins](REPRODUCE.md) · [Main timing table](timing.csv) · [Accuracy study G2D-0045](ACCURACY.md) · [Microbenchmarks](micro.csv)

**A modest P1 speedup worth independent review.** On this Linux host median solver time fell 4.0% across eight smaller families and 5.8% across two larger cases. All 33 primary pairs matched the shipped solver bit for bit on returned complex fields. Peak RSS was effectively flat. The tapered sheet did not use the new path. Neither the existing numerical exceptions nor the program's 20–30% time objective is resolved.

The control is [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). This study reuses [0041 fixtures and baseline records](https://github.com/14cole/20261028_GRIM/blob/bce895a53b194a1de9f9cabfd733fa3157fd2eb2/README.md). It excludes the 0041 near-panel patch under independent review. Do not add the percentages across studies. No product changes, GPU, driver, new backend, user control, reduced precision or relaxed gate.

## Complete solves

Each row has three adjacent, alternating-order pairs. All runs use fresh Linux processes with one CPU, one assembly and BLAS thread, Automatic solver selection, global mesh, 361 monostatic angles and both polarizations. Four lanes shared the host. The eight smaller P1 cases use 0.65–0.66 GiB allowances. They and both large cases ran hierarchical compression. The last row is a dense P2 control. No airfoil cases. See [inputs](https://github.com/14cole/20261028_GRIM/blob/bce895a53b194a1de9f9cabfd733fa3157fd2eb2/cases.py).

Arm seconds are medians separately. Percentage changes are the median of the three paired ratios minus one, so they may differ from dividing the displayed seconds. Negative time means faster. Cold includes launch and serialization. Assembly is hierarchical assembly or the dense operators stage. Wins use solver time.

| Case | Unknowns | Main s | Trial s | Solver | Cold | Assembly | RSS | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Notched PEC | 3,501 | 12.01 | 11.37 | −5.32% | −5.74% | −8.11% | −0.16% | 3 |
| Impedance lip | 3,574 | 13.08 | 12.42 | −5.05% | −4.84% | −6.52% | −0.04% | 3 |
| Tapered sheet | 3,574 | 11.17 | 16.73 | +2.12% | +1.68% | −0.04% | 0.00% | 1 |
| Dielectric prism | 3,532 | 11.02 | 10.36 | −7.52% | −7.26% | −11.55% | +0.21% | 3 |
| Backed coating | 3,468 | 24.10 | 23.59 | −2.99% | −2.97% | −5.06% | −0.34% | 3 |
| Nested insert | 3,502 | 23.15 | 23.49 | −0.10% | +0.06% | +1.53% | +0.02% | 2 |
| Three islands | 3,530 | 13.01 | 12.72 | −1.35% | −0.60% | −1.54% | +0.18% | 2 |
| Loose card and body | 3,529 | 17.05 | 15.70 | −7.94% | −7.25% | −9.67% | −0.03% | 3 |
| Large notched PEC | 10,268 | 70.71 | 64.32 | −9.04% | −8.75% | −11.63% | +0.04% | 3 |
| Warped magnetic dielectric | 10,250 | 47.06 | 45.52 | −2.59% | −2.43% | −5.70% | −0.01% | 3 |
| P2 fin | 1,926 | 6.59 | 6.56 | +0.45% | +1.73% | −1.76% | −0.64% | 1 |

Across the smaller cases, 20/24 solver pairs and 19/24 cold pairs improved. Family median cold time fell 3.91%, assembly 5.79%. Factorization moved +0.55% and RSS −0.02%. Omitting any one family gave solver medians from −5.05% to −2.99%. The second members alone (lip, backed, insert, islands, loose) gave −2.99%. Summing actual solver seconds over all smaller comparisons gives 380.35 → 371.32 s, a 2.38% reduction. Across the two large cases, 6/6 solver and cold wins, 353.72 → 329.73 s summed, median cold −5.59%, assembly −8.66%, factorization −1.67%, RSS +0.014%. Sums measure work across separate runs, not concurrent elapsed time.

## Mechanism and transfer

[Builder](build.py) · [Vector lanes](wide.inc) · [Reduction](fold.inc) · [Work filter](guard.inc)

The candidate handles P1 joint single-layer and double-layer work with optional transpose, degree-12 tables and five or seven quadrature nodes. It puts independent observer nodes in AVX-512 lanes, evaluates distances and polynomial chains in parallel, then transposes partial results for the ordered sum. Source and observation accumulation order is retained. FP contraction stays off. The whole block must have short quadrature spans on both sides (maximum endpoint separation times |k| ≤ 0.15). A pair also needs a common interpolation interval for all distances. Mixed intervals fall back before updating the hint or destination. This is an execution choice, with no approximation of distance or change to quadrature.

The original route handles unsupported orders and requests, including direct flux. This prototype is compiled for Linux with an AVX-512F and DQ runtime test. It is excluded on Windows. The research build is neither packaged nor performance-tested on Windows, non-AVX hardware, AMD processors or other compilers.

Nine separate single-thread replays compared every output array or fallback from 11,270 native calls against main, totaling 16.10 GB of output. All matched. The instrumented version took 84.45–92.41% of quadrature point pairs in seven active cases, including 88.47% on insert. Insert still showed negligible benefit in the primary series. The tapered sheet and P2 fin recorded zero accelerated interactions. [Trace implementation](trace.py) and probe JSON files are independent of timing.

In 132 × 139 masked blocks with short spans, time fell 17–24% at order five and 33–40% at order seven. Long-span controls ranged from −2.17% to +1.61%. These are six-sample block medians with the Python wrapper, not full-run estimates. The first version spent extra work attempting mixed intervals. The block length filter avoids that work. The intermediate scalar reduction, vector reduction and unrolling experiments remain in micro1–3. Micro4 is the corrected candidate.

## Numerical checks and rejected draft

The initial guard build failed the partial-table regression. A modified table with a raised first bound could still pass an interval-local check. The corrected build requires the first bound to cover the distance floor before trying the fast path. All three timing lanes of the failed draft are retained separately in timing0–2.gz and [rejected.csv](rejected.csv). None contributes to the primary score. Corrected measurements are fixed0–3.gz. Linux main library SHA-256 begins 10f6f02dee62, rejected e9734c97170c, corrected ecba72d0f090. Exact hashes in [results.py](results.py).

- Corrected build passed 188/188 Linux unit tests. Independent 48-point quadrature checks passed on 1,920 cases. Largest scaled errors for S, K, D and W were approximately 8.18e−13, 1.71e−13, 1.68e−13 and 2.14e−14 respectively. See the main quadrature script for metric definitions.
- [Native checks](native_check.py) matched the shipped library on 2,016 block comparisons per build, including 504 direct-flux calls, 588 prefilled accumulator and boundary checks, and eight forced lower-bound refusals. Checked the corrected, counter-instrumented and AVX-disabled builds.
- [Cylinder results](safe-series.json) match the earlier main file byte for byte. At 1.7 GHz, 192 through 1,536 sides, PEC and lossy magnetic cylinders showed convergence orders 1.999–2.008. Finest relative peak errors were approximately 8.35e−6 and 4.74e−5 against their series. This includes discretization error.
- Timing verification matches all 722 complex results per solve plus mesh, backend, seeds, condition, factors, angle work, retries, warnings and quality metadata to the earlier main digests. Prior [same-mesh dense audits](https://github.com/14cole/20261028_GRIM/blob/bce895a53b194a1de9f9cabfd733fa3157fd2eb2/audits.csv) remain relevant. Those audits recorded 53 VV field misses on backed and 361 equilibrated misses on insert. Equal fields alone cannot certify internal densities. See the [separate fresh all-row study](ACCURACY.md) on main.

This is partial scaling evidence under the [breadth standard](https://github.com/14cole/20261028_GRIM/blob/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/validation/BREADTH.md). It lacks unseen shapes, a second member of every family, 15k–30k cases, application-level frequency sweeps, adaptive meshes, a separate Windows build and independent verification. No new passivity or reciprocity claim.

## Timing variability

The primary tapered sheet had a +49.7% outlier. Main changed from 17.63 s to 11.17 s between the first two pairs, with no change to inputs or numerical work. The corresponding second trial was 16.73 s. The sheet never reached the experimental routine in the trace. Host variation is plausible, but the cause is unresolved. The main score retains every pair.

A separate follow-up on different CPUs added four alternating pairs each on the two inactive paths and two small primary effects. All 16 matched the prior numerical digests. Median solver changes were +0.55% on the sheet, −2.31% on P2, −3.32% on islands and −3.14% on insert. P2 included a −34.2% outlier despite zero activation. The inactive controls illustrate why a few percent on one shape is weak evidence. Keep this follow-up separate from the main comparison. See [repeat.py](repeat.py) and repeat*.gz.

**Next test.** Challenge the kernel on unseen meshes, long or mixed spans, refused tables and older CPUs. Only then test the two native changes together against the same baseline on an isolated host. Preserve the independent near-panel review. Do not start a Windows deployment from this kit.
