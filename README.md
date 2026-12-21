# G2D-0049 · Where compression lost accuracy

**Decision · retain current settings.** Two existing failures have different numerical explanations. A more accurate fit helped one nested dielectric at modest extra cost. A change in how columns are sampled fixed one airfoil block but introduced other misses. Neither result justifies automatic selection. No product patch, new flag, PR change or Windows run.

[Reproduce](REPRODUCE.md) · [Dense checks](tables/solution.csv) · [Physical convergence](tables/boundary.csv) · [Times](tables/single.csv) · [Operator rows](tables/wing.csv) · [Counterexamples](tables/sensitivity.csv)

Linux x86-64, Xeon Platinum 8573C, four-core quota, 16 GiB cgroup. CPython 3.13.5, NumPy 2.4.6, SciPy 1.17.1. [Main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4) with isolated observers. This extends [0045](https://github.com/14cole/20261028_GRIM/blob/4e0e0c1878f882a2e7ac09852234d6d060f51e10/ACCURACY.md) to challenges from [0041](https://github.com/14cole/20261028_GRIM/tree/625b1717bbd5f95090be384520ae0b97627af19c/audits/claude-2026-12-20/ghost-2d-g2d-0041-review) and [0019](https://github.com/14cole/20261028_GRIM/blob/407122cb76ac36fd2a78b082d4a61e456f3e3c4f/orchestration/evidence/records/claude/G2D-0019-v001-review.md). All changes to the numerical method were in memory for one process. No integrity check, production gate, admission rule or quality threshold was loosened.

## Nested asymmetric dielectric · 3 GHz

Two eccentric rippled boundaries, shell εᵣ = 3.07 − 0.063i, core 9 − 0.2i. P1, 12,000 unknowns, 361 monostatic headings including both endpoints, VV and HH, batches 256 and 105. All 14 compressed requests returned and passed the stock quality check. Condition estimate about 321,406. Two independent assemblies and direct dense solves gave identical mesh, right-hand side, solution and field fingerprints. Reference and standard seed-zero field hashes matched the previous independent control.

Compare each delivered solution x to the dense system A using the same dense scaling throughout. H denotes the retained compressed operator. The residual splits as **b − Ax = (b − Hx) + (H − A)x**. Evaluate the vectors separately before taking norms. Maxima need not coincide or add. The largest equilibrated retained residual over 10,108 columns was 2.97 × 10⁻¹⁶ or less, including reconstruction. The dominant error was in the operator. Disabling angular compression increased direct right-hand sides from 140 to 722 and left all 722 residual misses on seed zero.

| Fit | Columns | Physical misses | Equilibrated misses | Worst equilibrated | Field misses | Worst field |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 2,166 | 0 | 2,166 | 3.28e-12 | 0 | 9.02e-11 |
| Standard, direct RHS | 722 | 0 | 722 | 3.28e-12 | 0 | 9.02e-11 |
| Smaller SVD allowance | 2,166 | 0 | 0 | 7.80e-13 | 16 | 1.31e-10 |
| Smaller allowance and fit scales | 2,166 | 0 | 0 | 1.30e-13 | 61 | 2.51e-10 |
| Paired sampling and tighter fit, no extra scaling | 722 | 0 | 0 | 3.66e-13 | 0 | 1.59e-11 |
| Full weighted | 2,166 | 0 | 0 | 4.25e-14 | 0 | 3.90e-11 |

Residual limits are 1e-12 on all rows. Field differences use 1e-10 of each dense channel peak. The two 722-column controls cover only the original seed. Other arms cover the same three draws, not three independent geometries. The strongest scaling-only counterexample was VV at 2°. Both cheap variants show why a passing residual cannot stand in for a field comparison. The paired-only result bundles two changes and needs more seeds.

### Physics check

A separate line-source solver enforces transmission on the **smooth** interfaces. Both source grids use the same analytic curves and field convention as the earlier independent method, with different displacements and shifted points. The two fields differ by at most 7.22e-15 of peak. On the denser grid the largest held-out boundary mismatch was below 8.56e-14. These are consistency checks, not a rigorous bound on physical error.

| Dense P1 unknowns | Peak-relative VV vs smooth | HH |
|---|---:|---:|
| 3,000 | 1.735e-4 | 2.528e-4 |
| 6,000 | 4.384e-5 | 6.481e-5 |
| 12,000 | 1.102e-5 | 1.640e-5 |

Refinement reduces the difference by about fourfold each time. The fine dense result differs from the smooth reference by up to 0.00071 dB and 0.00292°. Compression vs same-mesh dense across all arms stayed below 8.92e-9 dB and 5.14e-8°. No sample reached −80 dB. The engineering null criterion remains untested here. The field counts in boundary.csv describe distances from a smooth reference and are excluded from same-mesh acceptance.

### Cost

Four fresh, one-at-a-time solves on the same logical CPU, standard / weighted / weighted / standard, fixed original seed, no matrix observers. The session interrupted the first weighted invocation before producing metrics. A fresh process supplied that slot. All four completed runs matched their audited field hashes, ranks and storage exactly.

| Mean per request | Standard | Weighted |
|---|---:|---:|
| Solver wall | 64.89 s | 66.99 s |
| Wall including imports and setup | 65.85 s | 67.85 s |
| H-matrix assembly | 42.04 s | 43.42 s |
| Factorization | 5.71 s | 5.78 s |
| Peak RSS | 1,187 MiB | 1,238 MiB |
| Retained operators | 605.2 MiB | 654.8 MiB |
| Shared geometry queries | 29.70 M | 31.47 M |
| Maximum list rank | 47 | 68 |

Wall cost +3.2%, RSS +4.3%, operator storage +8.2% on this small timing sample. Under concurrent load [three additional pairs](tables/timing.csv) varied from −4.8% to +38.4% solver time. Median paired storage grew 8.9%, coefficient requests 7.0% and RSS 4.6%. The extra arithmetic and storage are credible. An exact runtime penalty cannot be generalized.

## Airfoil · 8 GHz

**Operator-only study.** P1, 22,794 unknowns, inches, original validation seed 1108550776434041670. Stop at validation before factorization or fallback. No claim of field accuracy or end-to-end gain. A separate audit recomputed 356 target rows across every column in both polarizations, including tail bounds. This is 712 row checks, not an all-matrix certificate.

The standard sampled check passed TE/VV and rejected TM/HH at 1.759e-11. Among targeted rows, 26 TE and 48 TM exceeded 1e-11 after scaling. The physical counts were 18 and 29. The largest scaled row errors were 2.468e-11 and 4.098e-11. Outside the single 356 × 1,069 interaction list, the remaining row contributions were below 6.23e-13.

| Error within list 140, scaled | TE / VV | TM / HH |
|---|---:|---:|
| Interpolation before final SVD | 2.408e-11 | 4.055e-11 |
| Change due to SVD and storage | 6.54e-15 | 2.45e-14 |
| Rows still above target keeping all 19 terms | 25 | 47 |

[The instrumented repeat](tables/wing-observe.json) reproduced the stock decomposition. The initial rank guess was 70. Of 103 evenly spread sample positions, none hit one contiguous run of 59 unknowns belonging to the minus density of interface 2. They occur at zero-based positions 180, 183, …, 354 after interleaving. They account for 99.905% and 99.951% of the **squared scaled interpolation error in this list**. That is a post-hoc localization. It does not prove the columns were never queried in later fitting.

| Full rebuild | Scaled row misses / 712 | Worst scaled row | Retained MiB | Peak MiB |
|---|---:|---:|---:|---:|
| Stock | 74 | 4.10e-11 | 1,030 | 1,590 |
| SVD fraction 0.005 | 0 | 4.17e-13 | 1,154 | 1,856 |
| Stratify within source partners | 0 | 7.12e-13 | 1,065 | 1,629 |

The 0.05 control is already active for this layout. Tightening to 0.005 changes subsequent rank choices and the fitted basis on a fresh build. Applying the same tighter cut to the frozen original interpolation did not fix it. Tightening the entire fit to 1e-13 separately was stopped at 400 s before validation and has no score. Peak observations include capture instrumentation, before extra row checks. Concurrent processes and single observations preclude a speed claim.

Stratification preserves the count per partner for a given initial guess, orders indices stably by density within each partner, then restores spatial order. It sampled six of the 59. The fit changed across the tree. [Local probes](tables/sensitivity.csv) used the two captured coefficient arrays with rank guesses 8 through 104 and three seeds. A failure means at least one list contribution above 1e-11 for either polarization. The sweep is a sensitivity test on a single list, not a failure rate across real geometries.

| Initial policy | Failures / 291 |
|---|---:|
| Ordinary spread | 7 |
| Stratify every mixed partner | 5 |
| Stratify only for a detected gap | 8 |
| One random pick per equal bin | 5 |

All five stratified failures occurred where ordinary spread succeeded. For instance, seed 20261017 with guess 14 failed after stratification. A fixed substitution moves the failure. Keep the current guard. A useful next experiment is a bounded, independent check of the unsampled regions followed by local refitting, tested on unseen shapes and materials and charged for all additional queries. Preserve tests where the residual passes but the field moves. No claim of broad improvement or recommendation to promote a new setting.
