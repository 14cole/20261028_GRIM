# GHOST 2D · Does the native P1 gain survive at scale?

**G2D-0041 · Linux research · 21 December 2026 UTC**
[Assignment](https://github.com/14cole/20261028_GRIM/blob/295c3ece484aa0219e456916b9df996a0b844730/orchestration/assignments/G2D-0041-v001.json) · [Reproduce](REPRODUCE.md) · [Case results](cases.csv) · [Dense checks](audits.csv) · [Profiles](profiles.csv) · [Scores](scores.json)

**Advance the isolated native assembly candidate to independent review.** Its benefit survived the transition to hierarchical compression. Median solver time fell 7.0% on the three larger compressed cases and 7.2% on the eight memory-limited cases. All 45 timed comparisons delivered identical complex fields. Two geometries still missed independent numerical targets on both builds. There is no demonstrated RAM saving or general 20–30% end-to-end gain.

This is a partial Level B scaling study. It extends [the 16-member small dense panel](https://github.com/14cole/20261028_GRIM/blob/60e7d7f4c367bcf67355b1f89a28b2b7e5d5f167/README.md) and [independent dense review](https://github.com/14cole/20261028_GRIM/blob/64d49118bd80a86ab7a5985b1db0a7621f248367/orchestration/evidence/records/claude/G2D-0039-v001-review.md). New measurements use one scaled member per family plus transition and control cases. No new timing case is an airfoil. These are single-frequency, monostatic, global-mesh Linux results. No desktop execution or product changes.

## Measured effect

[Main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) versus the same files plus only [native-p1.patch](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/native-p1.patch). The candidate moves fixed and touching first-order panel work into the native library. No extra scheduling, fitting, symmetry, mesh, tolerance or resource changes. Each timed run requested one assembly thread and one BLAS thread. Four independent lanes shared a four-CPU Linux quota and 16 GiB. All three pairs per case used fresh processes with alternating order, one CPU per lane and matched validation draws. See [the recipe](REPRODUCE.md) for build hashes, affinity, budgets, source pins and omissions.

Changes below are medians of the three **paired percentages**. Negative is better. The two time columns are separate arm medians in seconds, so dividing them can give a different number. Cold includes process startup, input handling and result serialization. Assembly is the hierarchical assembly stage or the dense operators stage. Wins compare solver seconds. No stages are added together.

| Case | Unknowns | Main s | Trial s | Solver | Cold | Assembly | Peak RSS | Wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Warped impedance shield | 15,263 | 70.84 | 66.60 | −6.98% | −6.91% | −9.34% | +0.03% | 3/3 |
| Warped magnetic dielectric | 10,250 | 73.89 | 70.05 | −5.10% | −5.10% | −6.79% | +0.02% | 3/3 |
| Notched PEC | 10,268 | 70.77 | 65.62 | −7.28% | −7.00% | −10.24% | +0.40% | 3/3 |
| Warped PEC fin, dense | 8,624 | 98.70 | 94.39 | −2.31% | −2.22% | −6.25% | −0.01% | 2/3 |
| Notched PEC, dense | 3,501 | 14.78 | 13.95 | −5.34% | −4.98% | −12.86% | −0.08% | 3/3 |

The three largest cases used hierarchical assembly. All nine paired solver times and all nine cold comparisons improved. Median cold improvement was 6.91%. Total solver seconds across those nine observations fell from 645.51 to 607.10. These sums represent work across the runs, not concurrent elapsed time. Factorization changed by +1.17% and process peak by +0.025% at the median. Assembly took 61–66% of baseline solver time. The fin used 29% for dense assembly and 40% for factorization. Its smallest effect was a 0.08% slowdown.

The timed budgets for the three largest requests exclude dense LU. In two extra controls the 10,250 and 10,268 cases were given 6 GiB each against dense forecasts near 3.9 GiB. Both still used hierarchical compression and returned the same field digests. A matched 3,501-unknown mesh took the dense route with 3 GiB and hierarchical with 0.66 GiB. These different resource settings demonstrate routing. No backend choice was forced during timing.

### Eight smaller hierarchical cases

Automatic under a 0.65–0.66 GiB solver allowance. One case per family. The starred cases are the second members of the [original panel](https://github.com/14cole/20261028_GRIM/blob/c0cee53da8b379a958a57bd0451ef3f9142f2ddd/orchestration/tools/portfolio/shapes.py). The second-member subset is a sensitivity check. The original inputs were already known.

| Family and member | Unknowns | Solver | Cold | Assembly | Peak RSS | Wins | Numerical check |
|---|---:|---:|---:|---:|---:|---:|---|
| PEC · notch | 3,501 | −8.00% | −8.21% | −12.54% | +0.11% | 3/3 | Pass |
| Impedance · lip ★ | 3,574 | −5.82% | −5.20% | −12.37% | −0.11% | 2/3 | Pass |
| Tapered sheet · ramp | 3,574 | −9.70% | −9.32% | −13.32% | −0.07% | 3/3 | Pass |
| Dielectric · prism | 3,532 | −8.60% | −8.31% | −13.21% | +0.11% | 3/3 | Pass |
| IBC-backed coating · backed ★ | 3,468 | −6.43% | −6.08% | −9.05% | +0.10% | 3/3 | Field misses |
| Nested · insert ★ | 3,502 | −5.01% | −4.70% | −8.13% | −0.05% | 2/3 | Residual misses |
| Disconnected bodies · islands ★ | 3,530 | −6.13% | −5.52% | −10.52% | +0.31% | 3/3 | Pass |
| Sheet and dielectric · loose ★ | 3,529 | −10.31% | −9.74% | −11.70% | −0.52% | 3/3 | Pass |

The family medians improved by 7.22% solver, 7.15% cold and 12.03% assembly. Solver and cold each won 22 of 24 pairs. Solver work across those pairs fell from 409.73 to 382.56 seconds. Omitting one family at a time gave 6.43–8.00% solver improvement. The five starred members gave 6.13%. The other three gave 8.60%. The worst individual pair was 3.99% slower on insert. All cases, including the two numerical exceptions, stay in this timing description. They cannot qualify a clean overall score.

Across all 13 accelerated workload configurations the trial won 36 of 39 solver pairs and 37 of 39 cold comparisons. These counts include repeated shapes at different sizes and budgets. No averaging across unlike size regimes is used to predict an application speedup.

**Negative controls.** The P2 fin and older-library fallback made zero successful calls to the new functions. P2 solver time changed by −0.11% and peak by +0.52%. The older-library control ran 1.71% slower at the median, 2.71 to 2.76 seconds, losing all three comparisons. Treat the fallback as a potential small cost that needs replication. Both retained identical fields.

## Accuracy and physical controls

All 90 timed processes passed the built-in quality checks. No timed retry, angular fallback, precision change, backend change within a pair, rank change, coefficient-count change or field-digest difference occurred. All six field digests per case matched even across the three validation draws. The counts and memory fields in [cases.csv](cases.csv) come from reported retained operators and the final inverse of each factor. Their sums are not simultaneous process peaks. The compressed operator ranks reached 51 and the inverse ranks reached 88. No rank reduction explains this acceleration.

The independent direct-RHS reference used unmodified main, the identical mesh and both channels at 361 angles including 360°. We compared every row of all 10,830 candidate columns. We also captured main densities on 11 of the cases. In those cases both RHS and solution hashes matched between builds. For the four largest cases, timed fields and work records matched and the additional full-row audit captured the candidate only. Equal far fields alone do not establish identical densities. The largest dense reference was admitted at 12.8 GiB, used four threads and peaked at 11,482 MiB with audit instrumentation. The forecast in the CSV is the timed case's solver estimate in GiB, not a prediction of the instrumented reference. The other direct references used one thread.

| Independent audit | Maximum | Columns over target |
|---|---:|---:|
| Physical backward error, limit 1e−12 | 5.33e−13 | 0 / 10,830 |
| Equilibrated backward error, limit 1e−12 | 1.384e−12 | 361 / 10,830 |
| Complex field relative to channel peak, limit 1e−10 | 2.142e−10 | 53 / 10,830 |

The three large compressed cases all passed. Their largest peak-normalized error was 2.14e−11 on the magnetic dielectric. The 15,263-unknown impedance shield gave 1.27e−12 VV and 1.98e−13 HH. Across all 15 comparisons the largest condition estimate was 1.74e5, below 1e6. The supplemental magnitude and phase differences peaked at 1.16e−8 dB and 4.99e−8 degrees. No sample fell below −60 dB relative to the channel peak. Nothing here qualifies a deep-null policy.

### Two inherited failures

Both were present in the original timing comparison on main and reproduced separately using [diagnose.py](diagnose.py) on main. A strict built-in pass alone would miss them. Neither is evidence for changing the acceptance thresholds.

- **IBC-backed coating, 3.2 GHz.** 53 VV fields missed the comparison target. Largest VV and HH differences were 2.142e−10 and 4.69e−11. Disabling angular compression left the same 53 VV angles over target. Dense automatic versus dense direct RHS gave 1.12e−14 or less. The compressed solve's retained-system equilibrated residual peaked at 6.40e−17. The matrix approximation contribution reached 6.23e−13. A small residual coexists with a larger field discrepancy here. See [diagnosis](diag-backed.gz).
- **Nested magnetic shell, 1.9 GHz.** Both VV batches missed the equilibrated target in every column, 256 and 105 respectively. Both HH batches passed. The peak remained 1.384e−12 with direct RHS. The retained-system term peaked at 6.68e−17 and the operator term at 1.384e−12. All fields passed, worst 5.13e−11. See [diagnosis](diag-insert.gz).

Here H is the hierarchical matrix, A the dense matrix, x the actual hierarchical solution. The terms are b−Hx and (H−A)x with identical dense scaling for each column. Their maxima do not generally occur on the same entry. The measurements point to operator approximation as the principal residual source and rule out angular reconstruction as the main cause in these two tests. No fit, formulation or tolerance was changed.

### Physical refinement

[Independent cylinder expansion](physical.py) at 1.7 GHz, radius 82.5 mm, outgoing Hankel functions of the second kind, both polarizations. PEC and lossy magnetic dielectric were refined over 192, 384, 768 and 1,536 sides. The two modal truncations agreed. Measured order across both families and all refinements ranged from 1.999 to 2.008. The finest worst relative field errors were 8.35e−6 for PEC and 4.74e−5 for the magnetic cylinder. [Main](base-series.json) and [trial](trial-series.json) have identical recorded results, including every field digest. The finest magnetic control ran with hierarchical compression. This checks smooth-body refinement separately from algebraic agreement. Mesh convergence on the two asymmetric outliers remains unproven.

Two warning-bearing controls, ramp and loose, were separately replayed on both builds. Each reported the two dangling endpoint nodes expected for its open sheet. The text and field digests matched. All other timed cases reported zero warnings.

## Where time goes next

Four untimed candidate profiles and separate instrumented replays reproduced their original fields and recorded work. The first three columns below are shares of profiled solver time. The native routine integrates interactions between separated panels during assembly, distinct from projecting the eventual angular fields. It sits inside the far tile routine. Do not add those shares or treat them as paired timing results.

| Profile | Far tile | Native far integration | Near pairs | Whole-tile repeats by work | Ordered pair repeats by work |
|---|---:|---:|---:|---:|---:|
| notch10 | 25.7% | 19.6% | 5.9% | 0% | 7.2% |
| magnet10 | 24.9% | 19.9% | 5.5% | 0% | 12.7% |
| prism | 20.4% | 16.5% | 8.8% | 0% | 11.9% |
| loose | 28.0% | 22.0% | 9.7% | 13.7% | 39.0% |

[Work counts](profiles.csv) weight evaluated panel pairs by the square of their quadrature order. Out of 2,695, 3,404 and 506 calls on the first three cases, zero complete inputs repeated. On loose, 110 of 1,712 repeated. The individual pair figures include the whole tiles. They assume unlimited retention and free lookups. They measure work opportunity only. Numerical equivalence under cache reuse has not been established.

**Recommendation.** Skip a general whole-tile cache. Prioritize isolating native kernel table evaluation, weighted basis accumulation and scatter costs, then benchmark a reduction in work per interaction without changing quadrature, masks, summation order, direct-flux eligibility or storage limits. Include mixed sheet systems without letting that special case drive the design. Even halving the time in the native far routine alone would imply only about 8–11% less total time under these profiles with no other changes. This is an arithmetic scenario, not a forecast. Investigate the two recurring numerical misses separately with the original geometry, fitting and direct-RHS decomposition.

## Prior sweep and boundaries

The [previous airfoil data](https://github.com/14cole/20261028_GRIM/blob/75cf508037fb066acd70e484462b5127968b49d8/tables/sweeps.csv) are reused once. [Per-frequency extract](historical_air.csv) covers 1–10 GHz in 1 GHz steps, up to 28,466 unknowns. The main and native records took 583.89 and 563.68 s with peaks of 7,014 and 8,368 MiB. Active worker counts were four and three, and the retry pattern and routing differed. Eight frequencies were bit-identical. The other two, 2 and 3 GHz, differed by at most 2.73e−12 of channel peak. One pair with different execution paths cannot establish a speed or memory benefit. It is excluded from every fresh result.

**Scope and uncertainty.** Cloud session measurements ran on 21 December 2026 UTC from approximately 06:25 through 06:57. NumPy reports OpenBLAS 0.3.31.188.0. The three repetitions give direction and a range on a shared host. They cannot exclude regressions under different hardware or contention. Cold timing ends with the child process. GUI, export, worker pool startup, full application throughput, power, bandwidth, CPU time, commit and scratch peaks were not measured. Solver peaks are process RSS. No new 22k–30k pairs, warm trials, multi-thread timings, Windows, macOS, adaptive meshes, P3, near-rank-limit failures, independent null, resonance, bistatic conservation, cancellation or recovery campaigns. Retain the established protections. The prior native review's argument validation and library manifest requirements remain open. No binary, product settings or production proposal here.

[Independent review queue](https://github.com/14cole/20261028_GRIM/blob/ghost-2d/orchestration/orchestration/CYCLE.md) · [Windows queue and dependencies](https://github.com/14cole/20261028_GRIM/blob/295c3ece484aa0219e456916b9df996a0b844730/orchestration/assignments/G2D-0042-v001.json)
