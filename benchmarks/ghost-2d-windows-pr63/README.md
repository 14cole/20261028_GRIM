# GHOST 2D · Windows evidence for PR #63

**Decision · Continue independent review for an assembly speedup. Keep the current RAM budget.** Both Windows pairs completed the full airfoil sweep sooner with [PR #63](https://github.com/14cole/20261028_GRIM/pull/63). Mean wall time fell **12.77 s (3.08%)**. Peak working set increased **2.24 MiB (0.08%)** on average and changed sign between pairs. Every exported VV and HH value matched bit for bit. The magnitude of the time saving is uncertain.

[Reproduce on Windows](REPRODUCE.md) · [Check the published tables](scripts/review.py) · [Windows data](results/) · [Earlier Linux experiments and regressions](prior-linux/README.md)

## Question and revisions

Does reusing immutable assembly geometry, compacting the node incidence lookup and avoiding an ordered input copy for eligible forward products shorten the complete 1–10 GHz exploratory sweep? Does either peak RAM or numerical behavior change?

| Role | Pinned commit | Status at measurement |
|---|---|---|
| A · baseline | [`1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5`](https://github.com/14cole/20261028_GRIM/commit/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5) | Main and sole parent of B |
| B · candidate | [`cbc136f06309194a1c2d9ae699460232b82f7b63`](https://github.com/14cole/20261028_GRIM/commit/cbc136f06309194a1c2d9ae699460232b82f7b63) | Unmerged draft PR #63 |

The evidence branch starts at A. [The candidate diff](https://github.com/14cole/20261028_GRIM/compare/1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5...cbc136f06309194a1c2d9ae699460232b82f7b63) is a separate input. Neither PR #61 nor #62, the 512 cutoff trial or the slim workspace prototype entered these Windows runs. The report follows [PR #64’s result template](https://github.com/14cole/20261028_GRIM/blob/e6f7486ea1655ed8e5a18b2d578985e2df2d19ea/docs/ghost-2d/AGENTS.md#result-template). Main and PR #63 still resolved to A and B when checked after the investigation.

## Complete sweep measurements

Four fresh processes ran serially on 2026-12-15 UTC in **A1 → B1 → B2 → A2** order. Each used a clean detached checkout, a new export directory and no checkpoint input. Full elapsed time includes process startup, native checks, imports, meshing, both channels, output and shutdown.

| Run | Wall s | Driver s | Assembly s | Factorization s | Peak MiB | CPU s | Other CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| A1 | 416.47 | 415.23 | 286.07 | 39.51 | 2,880.01 | 706.91 | 3.54% |
| B1 | 396.12 | 395.01 | 267.58 | 39.27 | 2,885.02 | 680.48 | 3.19% |
| B2 | 407.95 | 406.84 | 279.43 | 39.27 | 2,883.27 | 685.17 | 3.27% |
| A2 | 413.13 | 412.00 | 284.96 | 39.18 | 2,883.79 | 702.86 | 3.25% |
| **Mean A** | **414.80** | 413.62 | 285.51 | 39.34 | **2,881.90** | 704.88 | |
| **Mean B** | **402.03** | 400.93 | 273.51 | 39.27 | **2,884.14** | 682.83 | |

| B minus A | Wall time | Assembly | Factorization | Peak RAM |
|---|---:|---:|---:|---:|
| Pair 1 · A then B | −20.35 s (−4.89%) | −18.48 s | −0.23 s | +5.01 MiB (+0.17%) |
| Pair 2 · B then A | −5.19 s (−1.26%) | −5.53 s | +0.09 s | −0.52 MiB (−0.02%) |
| Mean | −12.77 s (−3.08%) | −12.01 s (−4.21%) | −0.07 s (−0.18%) | +2.24 MiB (+0.08%) |

Percentages divide by the corresponding A value. The combined percentage uses the two unrounded revision means. The driver timer brackets the stock `main()`. Assembly is `compressed_assembly`. The nested `hmatrix_assembly` timer alone fell from 282.12 to 270.06 s. Stage timers can overlap, including work on different threads. Adding them would double-count time. The change in assembly represents **94%** of the change in wall time. The factorization differences changed sign between pairs. Mean process CPU time fell 3.13%.

[Run records](results/runs.csv) · [Paired changes and spreads](results/paired.csv) · [Inclusive stages by run](results/stages.csv)

### Repeat variation and the 8 GHz regression

A repeats differed by 3.34 s (0.80% of their mean), B repeats by 11.82 s (2.94%). The mean gain only narrowly exceeds the B repeat gap. Both B runs beat both A runs, but the second paired gain is smaller than B’s variation. Two pairs cannot establish the expected gain on an arbitrary run or machine.

**8 GHz was the only frequency with a slower candidate mean.** Pair 1 improved by 3.77%, while pair 2 regressed by 14.74%. B2 took 70.08 s versus B1’s 58.99 s. Of the 11.09 s gap, 10.92 s occurred in assembly. Starting 30.34 s into B2’s 8 GHz interval, the solver accumulated no measurable CPU time for 9.85 s across 92 consecutive samples. The monitor continued sampling, with a maximum gap of 0.112 s in that interval. Sampled solver CPU time for the frequency was 103.16 s in B2 and 103.19 s in B1. Work counts, ranks and retries matched.

The cause is unknown. The full pause remains in all reported results. Other CPU is an estimate of host busy time outside the solver, divided by elapsed time and the 16 logical CPUs. No machine-wide power, priority or affinity changes were made. Background activity and scheduling were not controlled completely.

### Full-azimuth results by frequency

Entries separated by a slash are **A / B** means over the two sweeps. Each interval starts before mesh selection and ends after export. The per-frequency timers omit process overhead. Unknowns are per polarization. Sampled MiB is the mean of each run’s largest observed working set during that frequency.

| GHz | Panels | Unknowns | Wall s | Change | Assembly s | Factorization s | Sampled MiB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,926 | 2,940 | 5.23 / 4.77 | −8.91% | 3.58 / 3.17 | 0.42 / 0.41 | 294 / 284 |
| 2 | 3,766 | 5,730 | 9.60 / 9.09 | −5.26% | 6.67 / 6.26 | 1.08 / 1.06 | 548 / 537 |
| 3 | 5,666 | 8,608 | 15.96 / 15.44 | −3.24% | 11.25 / 10.84 | 1.87 / 1.84 | 811 / 799 |
| 4 | 7,502 | 11,392 | 21.76 / 21.41 | −1.63% | 15.26 / 14.88 | 2.47 / 2.50 | 1,144 / 1,103 |
| 5 | 9,408 | 14,282 | 32.47 / 31.20 | −3.94% | 23.66 / 22.43 | 3.37 / 3.38 | 1,360 / 1,338 |
| 6 | 11,242 | 17,060 | 42.26 / 40.78 | −3.50% | 31.37 / 29.88 | 4.19 / 4.21 | 1,600 / 1,552 |
| 7 | 13,146 | 19,946 | 49.08 / 47.21 | −3.82% | 35.75 / 33.85 | 5.01 / 5.01 | 1,955 / 1,896 |
| 8 | 14,982 | 22,730 | 61.19 / 64.54 | +5.47% | 39.33 / 42.84 | 5.67 / 5.63 | 2,249 / 2,189 |
| 9 | 16,884 | 25,612 | 82.89 / 78.35 | −5.48% | 56.01 / 51.63 | 7.28 / 7.28 | 2,578 / 2,478 |
| 10 | 18,724 | 28,402 | 92.89 / 87.88 | −5.40% | 62.62 / 57.72 | 7.96 / 7.94 | 2,712 / 2,685 |

[All 40 frequency records](results/timings.csv) · [CPU intervals and peak counters](results/telemetry.csv)

### Why the sampled memory savings do not establish a lower peak

The Windows venv launcher and the solver had different PIDs. The observer retained a handle to the **solver** and read Windows `PeakWorkingSetSize` after exit, checking it against the solver’s own shutdown counter. The unit is 1,048,576 bytes. This measures resident working set for the process and excludes the external monitor. It is distinct from private commit, system RAM and a sum over descendants.

The external observer sampled current working set about every 100 ms. GHOST also sampled at 50 ms during each solve. The sampled means favored B at every frequency, yet both samplers can miss short spikes and retained pages can carry over from earlier solves. The cumulative OS peak rose at every frequency and reached its maximum at 10 GHz on all four runs. A’s peak repeat gap was 3.78 MiB and B’s was 1.75 MiB. **Do not reduce capacity forecasts.**

At 10 GHz all four runs reported the same retained operator bytes, 716,650,288 for VV and 704,480,480 for HH (1,355.30 MiB combined). The last inverse payloads were 381,003,424 and 341,984,072 bytes respectively. These payloads have different lifetimes. A full 28,402 × 256 complex128 ordered input occupies 110.95 MiB when applicable. Eliminating that particular allocation did not translate to a measured process peak reduction. Whole-run scratch high-water bytes were not instrumented. [Per-channel work and validation draws](results/work.csv) include retained, inverse and sample-row storage. Shared geometry queries are counted by both channel reports.

## Numerical evidence

### Like-for-like compressed sweeps

The comparison read each native GRIM v2 raw complex128 amplitude B before any power, phase or decibel conversion. The stored convention is `A_physical_asymptotic = +j * B_stored` with two-dimensional scattering width `sigma_2d`. The checker verified the GHz axis, all azimuths in degrees including both endpoints, zero elevation, monostatic incidence and scatter angles, VV/TE then HH/TM order, units, finiteness and channel mapping. Each sweep contained **10 × 361 × 2 = 7,220** values.

| Channel | Values per sweep | Maximum absolute difference | Maximum difference / reference peak | Largest sampled backward error |
|---|---:|---:|---:|---:|
| VV | 3,610 | 0 | 0 | 5.839e−14 |
| HH | 3,610 | 0 | 0 | 2.492e−13 |

All six comparisons, including A1/A2 and B1/B2, passed exact and byte-level equality. The [120 frequency/channel groups](results/field_checks.csv) use `max_angle(abs(other − reference)) / max_angle(abs(reference))` independently. No absent, nonfinite or zero-reference groups occurred. The smallest reference peak was 10.92883. The common SHA-256 of the ordered raw field bytes was `002938056f96baa3d82c7572aeedfc28e4f341dbab34b347002fbaf6ced0cb6d`.

The validation rows were independently drawn by the stock solver. Seeds varied between runs and were recorded as integers for each operator. The maximum sampled row error was 1.691e−12 against 1e−11. The largest accepted backward error was 6.750e−13. All 40 frequency exports passed both discrete quality gates. The maximum reported residual was 1.289e−11 against 1e−6. **This establishes agreement on the selected meshes. It does not certify mesh convergence or bound full-system error at 10 GHz.**

### Warnings and rejected reconstructions

Every frequency warned of the same four geometry nodes with more than two connected primitives. At 8, 9 and 10 GHz the first HH batch failed the 1e−12 reconstructed-column check on every run. The solver discarded the reconstructed solution, solved the original 256 columns with the compressed factor, then suspended angle compression for the remaining 105 columns. The retained operator remained hierarchical. No VV reconstruction failed, and there was no sweep backend fallback or angle-batch reduction.

| GHz | Rejected HH maximum | Accepted sampled maximum, A1 |
|---:|---:|---:|
| 8 | 1.192e−12 | 1.291e−14 |
| 9 | 1.873e−12 | 1.127e−14 |
| 10 | 1.913e−12 | 3.082e−14 |

The rejected values repeated on all four runs. Accepted sampled maxima depend on each validation draw. See [all 12 retries](results/retries.csv). A follow-up should measure the cost of these rejected batches while retaining the same acceptance tests.

### Separate same-mesh dense LU audits

The [Windows workflow](../../.github/workflows/ghost-2d-windows.yml) dependencies and DLL checks were used locally. A passed 142/142 tests and B passed 146/146 **in each projection mode**. All 576 executions passed. The four new tests exercise stored endpoints, connectivity, input ownership, differing layouts and wide products. The two initial 1 GHz smoke runs matched [all 722 fields](results/smoke_checks.csv). Smoke timings were excluded.

Each case ran on A and B with projection both off and on, using one thread, 48-angle batches and 72 incidence angles per channel (0–355° by 5°). The audit captures compressed solutions, independently assembles the same-mesh dense system and checks every row against the original right-hand sides. It also solves by dense LU. The four JSON reports **for each case** were byte-identical. All 12 audits passed. These are separate accuracy experiments, excluded from wall and memory comparisons.

| Case | GHz | Unknowns | Physical | Equilibrated | VV / peak | HH / peak | Relative solution L2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| foil2 P1 | 1.35 | 4,162 | 1.307e−14 | 1.502e−13 | 8.612e−13 | 5.534e−13 | 5.701e−11 |
| bridge60 P1 | 1 | 4,473 | 1.945e−13 | 2.959e−14 | 5.095e−11 | 2.039e−11 | 5.142e−9 |
| sheet40 P3 | 1 | 4,711 | 3.858e−13 | 2.849e−14 | 5.276e−11 | 1.395e−13 | 8.517e−9 |
| Limit | | | 1e−12 | 1e−12 | 1e−10 | 1e−10 | diagnostic |

The table reports maxima. Only sheet40 P3 rejected the TM hierarchical fit because the dimensionless sampled operator error exceeded the release limit. TE stayed hierarchical and TM used checked tiled compression, as allowed by the [audit script](../../tools/GHOST/scripts/benchmark_twod_asymmetric.py). Both passed the dense checks. [Case records](results/audit.csv) · [All 48 batch checks](results/all_rows.csv)

## Machine and protocol

| Item | Recorded setting |
|---|---|
| Host | Windows 11 Home 26H2 build 26300.10251, Balanced power plan, default effective overlay |
| Processor | AMD Ryzen 7 9800X3D, 8 physical cores, 16 logical processors, no affinity pinning |
| Memory | 32 GiB installed, at least 15,173 MiB available at the sampled low point |
| Runtime | Native x64 CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2 |
| BLAS | NumPy OpenBLAS 0.3.31.188.0 and SciPy OpenBLAS 0.3.30, pthreads, reported kernel SkylakeX |
| Threads | Sweep assembly and BLAS caps 4, OpenBLAS/MKL/OMP environment 4, solver-managed single-thread inner products retained. Tests and dense audits 1 |
| Geometry | [Stock airfoil](../../tools/GHOST/ghost_backend/airfoil.geo) in inches. Material 1 has εᵣ = 101.19 − 11.88j, μᵣ = 3.45 − 3.47j. Material 2 has εᵣ = 7.41 − 0.40j, μᵣ = 2.02 − 0.62j |
| Excitation | Monostatic 1–10 GHz by 1 GHz, azimuth 0–360° by 1°, 361 angles per channel in batches of 256 and 105 |
| Mesh | One global P1 mesh per frequency, 20 panels per controlling material wavelength, no mesh grading, 100,000-panel cap |
| Actual backend | Requested compressed CPU, observed `cpu_hmatrix`, double precision, distinct VV and HH operators and solves sharing the stock geometry traversal |
| Controls | Standard experiment, separate sheet pairing, polynomial pairing off, mirror LU off, projection off for timing, `EXTENDED_CLUSTER_LIMIT=1024`, automatic RHS compression and storage sizing |
| Validation | Unchanged 1e−12 compression tolerance, original block, layout and far-factor integrity checks, sampled rows enabled. Exploratory mode skips strict rejection, density-floor enforcement, condition estimation and automatic mesh refinement |

Each child verified its worktree’s loaded DLL by Windows module path, SHA-256 and required exports. [Machine-readable settings, hashes, test counts and smoke results](results/summary.json) · [Geometry hashes, material definitions, commands and data guide](REPRODUCE.md)

## Decision and next discriminating tests

1. **Recheck the size of the time saving.** Run further balanced blocks on a quiet host. Capture scheduler and thread-wait traces around 8 GHz in separate diagnostic runs. Extend to asymmetric dielectric, coating and sheet cases at matched accuracy before claiming general gains.
2. **Measure the cause of the short-lived peak.** Compare allocation lifetimes through inverse construction, angle compression and the 256-column retry. Preserve the original direct retry and backward-error limits. Investigate whether work on a failing basis can be avoided without changing accepted fields.
3. **Keep experimental variants separate.** The [Linux controls and counterexamples](prior-linux/README.md) support retaining 1,024. A separate slim-workspace study would need reversed-order 5 and 10 GHz pairs plus asymmetric material controls. The historical coated and stacked-slab discrepancies require explicit dense checks.

This investigation changes no solver code, defaults or tolerances. No merge decision follows from this single-host comparison.
