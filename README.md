# GHOST 2D on Windows · G2D-0070

**Advance the two native P1 assembly routines to a separate integration review. Hold the combined solver for general use.** The native routines made all 48 matched family comparisons faster and introduced no new failed column in the direct audits. They leave existing accuracy failures in place. The combined implementation cleared the 34 ordinary compressed cases but still delivered inaccurate results in three adverse configurations. It also raised peak commitment on every matched continuous airfoil request.

[Timing and accuracy tables](TABLES.md) · [Failure index](audit/failure_index.csv) · [Review handoff](HANDOFF.md) · [Reproduction](REPRODUCE.md) · [Data guide](DATA.md) · [Lab log](LOG.md) · [Plan](scope.md) · [SHA-256](SHA256SUMS)

Independent native Windows measurements, 22–23 December 2026 UTC. [Assignment v1](https://github.com/14cole/20261028_GRIM/blob/1b2cd3482e080ddd4c097d620fed30c94ff084e7/orchestration/assignments/G2D-0070-v001.json). The only experimental changes were in disposable research copies. No production change, forecast discount, change in acceptance, or recommendation to alter defaults.

## How long did the airfoil take?

The first uninterrupted main measurement of the historical 1–10 GHz request took **441.99 s**. The present standard desktop request took **128.48 s** on its first run and **144.03 and 144.53 s** when paired. It chose a different mesh, polynomial degree and scheduler. For a graded global P1 desktop request, the corresponding times were **422.39, 437.88 and 432.94 s**. The Linux figure of 1,295.23 s was a sum of ten fresh one-thread processes. The same type of sum took **666.82 and 666.26 s** here.

Every row below covers 1 to 10 GHz by 1 GHz, 0° through 360° inclusive, VV and HH, 7,220 complex amplitudes. The desktop driver was headless with real preflight, scheduling, solver, output and recovery. It excludes UI painting. The historical driver follows the [archived exploratory profile](https://github.com/14cole/20261028_GRIM/tree/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63), including its four threads, omitted condition estimate and survey checks. The [original main checkpoint](https://github.com/14cole/20261028_GRIM/blob/f8852ebf953c3d7e2001d10c114326deecb1bd50/orchestration/evidence/records/windows/G2D-0070-v001-baseline.md) preceded the experimental comparisons.

| Profile | 10 GHz unknowns | CPU backend by GHz | Frequency workers, planned / active | Main pilot driver, s | Pilot job CPU, s | Pilot peak commit / sampled WS, MiB |
|---|---:|---|---:|---:|---:|---:|
| Historical, 20 ppw, global P1, grading off | 28,402 | Hierarchical 1–10 | 1 / 1 | 441.99 | 790.97 | 3,297 / 2,826 |
| Startup, standard adaptive, P2 checked against P3, P3 returned | 11,434 | Dense 1–8, hierarchical 9–10 | 6 / 4 | 128.48 | 397.31 | 6,522 / 5,355 |
| Specified global P1, grading on, Automatic | 28,466 | Dense 1–3, hierarchical 4–10 | 5 / 3 | 422.39 | 891.11 | 5,855 / 4,720 |

A uses [main 9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST). B adds only the [0061 radial and panel routines](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061/native). C is the complete [0068 combination 9ea0919b046b35ccc027d9802ffd481b1a54e44c](https://github.com/14cole/20261028_GRIM/tree/9ea0919b046b35ccc027d9802ffd481b1a54e44c/research/g2d-0068) with those same two native adapters. B isolates assembly. C versus B measures the remaining changes jointly. No later release candidate was tested.

### Matched continuous requests

Each cell shows round one / round two. Orders were ABC then CBA. Driver time is elapsed seconds. Peak is the Windows Job private commitment in MiB across the whole tree. Positive percentage savings mean less elapsed time. The six clean comparisons per profile exclude pilots, a recovered main request and three starts with unverified worker activation.

| Profile | A driver | B driver | C driver | B saving vs A | C saving vs A | A peak | B peak | C peak |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical | 450.70 / 427.60 | 414.78 / 409.87 | 326.28 / 326.39 | 7.97 / 4.15% | 27.61 / 23.67% | 3,295 / 3,294 | 3,291 / 3,294 | 3,463 / 3,462 |
| Startup | 144.03 / 144.53 | 144.37 / 145.12 | 136.12 / 135.37 | −0.24 / −0.41% | 5.49 / 6.34% | 6,604 / 6,520 | 6,613 / 6,525 | 7,277 / 7,278 |
| Specified | 437.88 / 432.94 | 409.72 / 407.46 | 376.54 / 390.42 | 6.43 / 5.88% | 14.01 / 9.82% | 5,287 / 5,292 | 5,797 / 5,615 | 5,688 / 6,490 |

- The six verified startup runs exercised **zero eligible native P1 work**. All B amplitudes equal A. The small B slowdown sets a useful scale for jitter. C changed only the two hierarchical frequencies. Its peak commitment rose 10.2–11.6% and sampled simultaneous working set rose about 16%. The unpaired A pilot beat both paired C results. Two pairs support a direction on this host, with limited precision.
- The two specified C runs used 7.6% and 22.6% more peak commitment than A. Their peaks occurred during different frequency overlaps. Historical C used 5.1% more. Worker work, CPU time and driver time measure different things. See [request costs](continuous/costs.csv), [individual frequencies](continuous/frequencies.csv) and [all pair changes](continuous/pairs.csv).
- All within-arm repeats agreed bit for bit. Historical A reproduced the archived B1 output exactly. Every historical run retried 256 HH columns at each of 8, 9 and 10 GHz. The specified retries were 256, 105 and 256. There were no VV retries and none on startup. The timing clocks include this work.

### Reconciling serial and scheduled time

For graded P1 main in round one the ten isolated processes took 666.82 s, of which 653.13 s was solver work. The concurrent desktop frequency clocks summed to 914.59 s while their request took 437.88 s. The 228.94 s difference is approximately 13.69 s outside the isolated solvers, minus 261.46 s of additional worker elapsed time, plus 476.71 s of summed worker time above driver wall. This last term includes scheduling and driver overhead. Placement, worker overlap, resource grants and dense algorithm choices all change.

Each round and arm matched the desktop in eight of ten field fingerprints. Existing desktop reflection LU at 2 and 3 GHz accounts for the differences, at most 4.253e−14 of channel peak. HH at 3 GHz fell back to full LU after its reflection solve failed refinement. Replaying the original desktop policy restored exact agreement. The isolated comparison retains the Linux mirror opt-out. [Reconciliation for all six pairs](isolated/desktop_bridge.csv) · [Factor choices](continuous/dense_methods.csv).

## What improved, and at what cost?

The host was Windows 11 build 26300, AMD Ryzen 7 9800X3D, 8 cores / 16 logical processors, 31,849 MiB RAM, 64-bit Python 3.13.18, NumPy 2.4.6 and SciPy 1.17.1. UCRT64 GCC 16.2.0-3 built the same two native DLLs as the earlier approved Windows build. [Executable identities and environment](inputs/platform.json) · [Measured BLAS pools](inputs/pools.csv).

### Eight transfer families

One thread, 2 GiB, three order-balanced triplets per case and policy. The eight second members were fin, lip, strips, magnet, backed, insert, islands and loose. All 144 timed outputs reproduced passing full-row and dense-field companions. Each percentage below is the median of the eight case medians of paired process changes. Negative means less. [Per-case comparisons](families/cases.csv) · [Full summaries and leave-one-out ranges](families/summary.csv).

| Route | Change | Faster pairs | Process | Assembly | Factorization | Peak commitment |
|---|---|---:|---:|---:|---:|---:|
| Automatic, dense | A to B | 24/24 | −13.40% | −42.77% | −0.06% | −0.18% |
| Automatic, dense | A to C | 24/24 | −13.09% | −44.40% | +0.11% | −0.17% |
| Automatic, dense | B to C | 11/24 | +0.001% | −0.48% | −0.22% | −0.06% |
| Forced compressed | A to B | 24/24 | −12.35% | −29.29% | +0.77% | −0.21% |
| Forced compressed | A to C | 24/24 | −14.36% | −37.29% | +3.90% | −2.84% |
| Forced compressed | B to C | 17/24 | −2.63% | −8.21% | +2.05% | −2.44% |

The adapters executed on all eligible family processes. In the 24 compressed processes **per experimental arm**, counters totaled 127,527 eligible radial calls and 234,696 accepted panels. Compressed C versus B regressed on magnet and islands by case median. Relative to A, C requested 26.22% fewer geometry coefficients while increasing retained operator bytes 10.56% and maximum rank 18.55% by case median. The median change in inverse storage was zero.

Using the ratio of case medians for the same eight members, B saved 13.32% Automatic and 12.37% compressed on Windows, versus 15.59% and 13.60% in [Linux 0071](https://github.com/14cole/20261028_GRIM/blob/343cca17877da8d333f1c599ef6a04941b8dbd8b/research/g2d-0071/README.md). Using medians of paired percentage changes for the eight matched 0068 members, C saved 13.09% and 14.36% here versus 15.20% and 17.83% on Linux. Comparable direction, different magnitude. Do not add the B and C savings.

### Isolated Automatic, one thread

Each entry sums ten independent fresh-process wall times, in seconds, for one round. The graded airfoil used 7 GiB. Duet is an unequal rotated lossy and magnetic pair. Mantle is an asymmetric magnetic coating with an offset impedance core. Both used 3 GiB. All 90 repeat pairs reproduced their own fields exactly.

| Case | Main A | Native B | Combined C | Dense LU coverage per arm and round |
|---|---:|---:|---:|---|
| Graded airfoil | 666.82 / 666.26 | 621.63 / 621.51 | 583.31 / 584.22 | 1–6 GHz, residual only at 7–10 |
| Duet | 219.86 / 218.89 | 206.14 / 205.27 | 206.09 / 205.44 | All 10 |
| Mantle | 221.67 / 220.98 | 201.64 / 200.92 | 200.68 / 201.13 | All 10 |
| **All 30 costs** | **1,108.35 / 1,106.13** | **1,029.40 / 1,027.70** | **990.09 / 990.79** | **26 LU, 4 residual only** |
| **26 LU-checked costs** | **670.25 / 667.81** | **618.70 / 617.00** | **607.72 / 607.48** | **26 LU** |

- Both B and C beat A on all 60 frequency pairs each. B saved 7.12 / 7.09% overall and 7.69 / 7.61% on the LU subset. C saved 10.67 / 10.43% overall and 9.33 / 9.03% on the LU subset. The corresponding [Linux 0068 comparison](https://github.com/14cole/20261028_GRIM/blob/9ea0919b046b35ccc027d9802ffd481b1a54e44c/research/g2d-0068/README.md) saved 11.1% overall on a single observation per frequency. The ten airfoil mesh hashes and backend choices matched Linux. None of the generated duet or mantle mesh hashes did, although the counts matched. Duet 10 GHz selected different backends.
- C reduced total assembly from 476.63 s in each round to 326.97 / 327.29 s. Its condition-estimation cost grew from 85.83 / 85.80 to 110.33 / 110.44 s. On the airfoil alone the estimate rose about 31%. For both dense asymmetric controls the extra changes beyond B were within half a percent of total process time in each round. At individual points some B to C changes were regressions. [All frequencies and slower points](TABLES.md) · [Totals and sensitivity](isolated/totals.csv).
- The airfoil isolated peak was dense 3 GHz at about 3,780 MiB for every arm. At 10 GHz in round one, A to C changed commitment from 2,924 to 3,082 MiB, working set from 2,887 to 3,037 MiB and maximum rank from 67 to 89. Coefficient requests fell from 95,823,016 to 38,411,969 and queries from 2,404 to 757. Retained operator storage grew from 1,418,209,168 to 1,734,660,752 bytes with inverse storage unchanged at 727,544,984 bytes. Aggregate peaks hide these differences. [Per-process measurements](isolated/processes.csv).
- On the compressed family timings, actual operator bytes exceeded the component estimate on 48/48 C factor records versus 15/48 each on A and B. C reached 1.220 times the estimate. A and B reached 1.453 times on the separate talon audit. No recorded inverse or accounted construction overrun in the [summarized cohorts](audit/forecast_summary.csv). Component estimates, admission guards, retained tile caps and native peak commitment have different meanings. **Do not reduce any forecast.**

## Numerical verdict

At every checked angle, the limits were 1e−12 physical and equilibrated backward error and 1e−10 complex-field discrepancy normalized to the dense peak of the same polarization. The direct references used a separate original stock assembly, unsplit CPU LU and direct RHS. Every solution column was scored over every equation row. Blank field entries mark intermediate levels or missing references. A successful production sample alone cannot establish an all-row pass.

### Airfoil

The [coverage map](continuous/coverage.csv) links all 210 pilot and clean frequency exports to exact replay fields and backends. These reduce to 90 distinct profile, arm and frequency cells. The timed requests retained fields only. A bitwise export match links the audit to a delivered result without proving identical internal arithmetic.

| Returned profile | Direct-covered cells | Direct-checked columns | Maximum field discrepancy | Further all-row checks |
|---|---:|---:|---:|---|
| Startup P3 | 30/30 | 21,660 | 3.409e−12 | Also P2 residuals on every point |
| Historical P1 | 18/30 | 12,996 | 4.306e−12 | 8,664 columns at 7–10 GHz |
| Specified P1 | 18/30 | 12,996 | 5.159e−12 | 8,664 columns at 7–10 GHz |

All covered metrics passed. At 7 GHz both P1 direct references stopped at the solver’s live memory check. Larger direct requests were held. The separate upper-band scan evaluated every original coefficient, including attenuated terms, without fitted low-rank products. All 17,328 columns passed with maxima 6.240e−13 physical and 3.438e−13 equilibrated. **There is no dense field verdict for P1 at 7–10 GHz.** At 4 GHz the balanced scan agreed with direct score classifications on both meshes, with scores differing by at most 7.13e−17. The coefficient digests differed. An earlier scan omitted block balancing and is explicitly excluded. [Streamed checks](stream/summary.csv) · [Memory decisions](audit/live_spool.csv) · [Direct matrices](audit/matrices.csv).

### Ordinary and adverse cases

The 34 ordinary compressed fixtures contribute 24,548 columns per arm. Each used identical Windows mesh and RHS digests across arms and reference. The 33 hierarchical cases and one naturally tiled case (cyl192) include high contrast, coatings, magnetic, asymmetric and higher-order examples. All physical errors passed. A and B each missed 4,494 equilibrated and 1,425 field limits across ten cases. C passed all 24,548. Its worst scaled error was 6.620e−13 on cyl192, and its worst complex-field discrepancy was 7.075e−11 on ecc. Linux had 4,490 and 1,391 misses for A and zero for C. Just 21 of 34 [ordinary mesh hashes](audit/linux_vs_windows.csv) were identical across platforms.

| Ordinary compressed arm | VV maximum physical | HH maximum physical | VV maximum equilibrated | HH maximum equilibrated | VV maximum field | HH maximum field |
|---|---:|---:|---:|---:|---:|---:|
| A | 3.396e−13 | 4.065e−13 | 6.083e−10 | 9.900e−12 | 4.345e−9 | 2.827e−10 |
| B | 3.396e−13 | 4.065e−13 | 6.083e−10 | 9.900e−12 | 4.345e−9 | 2.827e−10 |
| C | 5.675e−14 | 6.628e−14 | 6.620e−13 | 3.493e−13 | 7.075e−11 | 9.044e−12 |

**C still fails three 0.9 GHz controls.** All four rows below used P1, one thread, 2 GiB, 361 VV and 361 HH angles, compression and strict product checks. Every returned C solution passed the internal quality flag. Counts show equilibrated / field misses, with overlap. The last column identifies the largest C field error and its VV azimuth.

| Control | Unknowns | A | B | C | C peak / angle |
|---|---:|---:|---:|---:|---|
| [skew400, usual path](audit/columns/audit-skew400.csv) | 2,000 | 722 / 361 | 722 / 361 | 0 / 0 | 6.679e−13 |
| [Same mesh, optional projection](audit/columns/audit-projection.csv) | 2,000 | 722 / 361 | 722 / 361 | 722 / 361 | 4.251e−9 at 322° |
| [Same mesh, forced tile](audit/columns/audit-tiled.csv) | 2,000 | 361 / 218 | 361 / 200 | 361 / 200 | 2.857e−10 at 60° |
| [Additional nearby PEC](audit/columns/audit-pecnear.csv) | 2,257 | 722 / 361 | 722 / 361 | 361 / 181 | 2.404e−10 at 132° |

For the nearby PEC, C’s maximum reported retained and sampled backward errors were both 3.715e−15. Its full equilibrated maximum was 5.622e−11. The optional projection and forced tile controls used the same 2,000-unknown problem that passed C on the usual path. The tiled route does not report a sampled operator statistic. Do not treat the absence of that measurement as a pass.

Across **all direct comparisons**, including controls and repeated configurations, there were 82,308 non-reference solution columns per arm with 72,922 delivered field comparisons per arm. A failed 7,106 distinct arm-columns, B failed the same set, and C failed 1,444, a subset. B removed 18 tiled field misses that still failed equilibration. C removed 5,662 union misses. Neither arm introduced a new failed column on these measured configurations. The inventory includes correlated repeats. Its fractions cannot estimate population risk. [Before and after by metric](audit/transitions.csv) · [All failed angles](audit/all_misses.csv) · [RHS identity](audit/identity.csv).

### Asymmetric endpoints and physical controls

All 43,320 duet and mantle Automatic comparisons passed on Windows. The largest complex-field discrepancy was 8.232e−12 or less. Both 10 GHz endpoints used disk-backed dense residuals with 256-column maximum widths. Duet used 1,300,612,096 scratch bytes and mantle 1,121,446,144. These results depend on scratch availability.

With a separate worker-only denial of disk eligibility, duet switched to hierarchical compression. A and B each missed 22 field limits despite passing both residual limits. C passed with maximum 6.876e−11. Mantle remained dense in memory and cut to 13 columns per batch, 56 actual batches. It passed on all arms. Separately, forced compressed mantle at 3 GHz produced 60 field misses each on A and B and none on C. A normal dense success would obscure these failures. This reproduces route sensitivity without identifying the state of the Linux filesystem.

Against a two-interface circular series, C's finest errors were 7.424e−5 VV and 8.455e−5 HH, improving by factors of 4.002 and 3.976 on the last refinement. These physical discretization errors are far larger than same-mesh solver differences. All 138,240 bistatic samples per arm passed the separate per-incidence, per-channel field comparison. C’s worst discrepancy was 6.141e−13. The 6.792e−5 peak reciprocity defect on islands and a scattering-to-extinction ratio of 1.00000038 on notch also appeared in the direct reference. Preserve them as unresolved physical accuracy limits.

Of 15,176 targeted weak returns per arm, 603 fell below −80 dB. C’s maximum discrepancy in that subset was 7.123e−14 of the respective incident and channel peak. Above the floor its largest changes were 4.812e−9 dB and 3.089e−8 degrees. The complex test retains every sample. [Cylinder](physical/cylinder.csv) · [Angle grids](physical/field_tests.csv) · [Monostatic dynamic range](audit/dynamic_range.csv).

## Failures, resource limits and confidence

**A recovered operator rejection cost real time.** A separate specified main request took 546.218 s. At 8 GHz its worker failed the hierarchical dimensionless check. Tiled recovery requested 3,913,624,560 retained bytes against 3,913,297,336 allowed at tile 41,32. The production scheduler deferred that point and recomputed in the parent on eight CPUs. All fields matched the pilot exactly. The observer expected ten worker receipts and rejected the run after nine. The solver itself exited normally. This is retained as a [recovered request](continuous/recovery_requests.csv), outside the planned quiet comparisons. The difference from the two clean A observations was 108–113 s. It includes any other run-to-run variation.

The original rejected draw was unavailable. On the same 22,794-unknown graded fit, 28 VV and 49 HH positions exceeded the separate 1e−11 operator threshold in A and B. All 49 distinct positions were in one 178-row leaf. A new stratified sample of that **fixed fit** would hit a violating position with probability 49/178, or 27.53%. There were 1,128 hits in 4,096 diagnostic draws. Seed zero independently reproduced the rejection and retained-storage refusal on A and B without delivering a field. C passed and reproduced its nominal output. No violating operator rows appeared on C at 8 GHz or any arm at 9 or 10 GHz. This conditional calculation cannot predict a general desktop failure rate. The HH angular retries persisted independently of this gate. [Reproducer](https://github.com/14cole/20261028_GRIM/blob/74c0cfac324f11430c024172cc471c2620bbeaa5/orchestration/evidence/records/windows/G2D-0070-v001-airfoil8.md) · [Row evidence](sensitivity/rows) · [Seed replay](sensitivity/replay.csv).

**Two memory effects merit separate review.** First, at startup 1 GHz the standalone 7 GiB dense companion differed in 713 of 722 amplitudes per arm by at most 2.435e−15 of peak. An eight-thread preflight before a one-CPU plan changed the cached assembly workspace by 78,238,464 bytes. Recreating that parent sequence restored bitwise agreement. A cold one-CPU plan or standalone grant alone did not. See [planning routes](continuous/startup1_routes.csv). Second, at 7 GHz the historical direct replay had just 57,412,403 bytes available for its spool workspace after the live commitment check. Its one-column requirement was 111,787,904 bytes. Raising a fixed budget would not address the recorded binding constraint. Review workspace reuse and ownership accounting independently. Preserve all guards.

**Timing variation matters.** The first asymmetric 1 GHz triplets cost an extra 0.35–0.78 s per process. Both CPU use and time outside the solver rose. Removing just these two frequencies from both rounds as a sensitivity check left C savings of 10.64% and 10.43%. Main’s first historical repeat was 23.10 s slower than its second, including 14.10 s more assembly and a 1.418 s interval without measurable root CPU progress. A root pause alone does not identify a scheduling or I/O cause. None of the 324 single-frequency clocks had such an interval lasting one second. The original observations remain in [repeat ranges](receipts/repeat_variation.csv) and [resource samples](receipts/resource_seconds.csv).

All **842** starts were serialized under Windows Job containment, including 833 normal observer receipts and nine exceptions or incomplete observations. Three additional startup runs lacked worker activation evidence and were excluded. All original files were rehashed locally. The smallest sampled free RAM and free commitment were 9,612 and 4,421 MiB, respectively. These host samples do not replace the solver’s more restrictive live budget decisions. See [launch history](receipts/jobs.csv) and [the chronology of every exception](LOG.md).

## Recommended next decisions

1. Review B independently for general P1 near assembly. Keep the existing fallback and use an activation check in every spawned worker. Budget no benefit from these routines on the measured P2/P3 startup path.
2. Keep C experimental. Require the nearby PEC, projection and tile reproducers to pass both residuals and the complex test before considering broad use. Investigate why quality checks miss weak scaled rows and why fallback can lose the accuracy improvement.
3. Separately resolve component forecast shortfalls, parent planning context and high-frequency direct-reference admission. Check the remaining P1 fields in an environment with demonstrable headroom. Do not substitute residual-only evidence for field validation.
4. If the numerical and memory blockers clear, prioritize measured continuous completion. Account for condition estimation and worker overlap when evaluating further speedups. The high-frequency angular retries remain a cost in all three P1 arms.

One Windows machine, two timing rounds per sweep and three family repetitions bound these conclusions. No independent exact solution for arbitrary shapes is implied. A review of this frozen evidence is requested separately from any product decision.
