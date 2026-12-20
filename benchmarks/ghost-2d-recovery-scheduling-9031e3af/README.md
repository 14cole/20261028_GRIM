# GHOST 2D · Frequency recovery and scheduling

**Recommendation.** Send the recovery patch for independent review. Validate the scheduler on native Windows under both RAM and commit constraints before general rollout. Both changes are confined to a private local checkout of 14cole/20261028_GRIM at 9031e3af37857db4cd78c330b57722d0f03885a4. No branch under review, hosted CI, persistent session or production default was changed.

## Recovery for direct Automatic calls

The new retry boundary encloses the two polarizations of one frequency. A failed second polarization discards its first partner before retry. The solver retains completed frequencies under one memory budget, preserves request order and records each backend decision. If numerical recovery is exhausted, later frequencies may complete. IncompleteSweepError carries the failure list and any whole frequency pairs, explicitly marked incomplete with a failing quality gate. Terminal resource errors, failed integrity replays and cancellation still stop the call.

One rotated asymmetric dielectric pair, 322 unknowns, one CPU thread, five frequencies in nonmonotone order, 24 azimuths and VV/HH. The fault is one injected linear algebra exception at the entry to the second polarization. Times include actual fallback work. Each row uses six fresh-process pairs, serially timed with alternating order. RSS uses the second three pairs because a duplicate reporting key overwrote RSS in the first set. All wall times were preserved. The visit count includes the failed polarization.

| Failure position | Channel visits, main → candidate | Median seconds, main → candidate | Time change | Median process peak MiB |
|---|---:|---:|---:|---:|
| No failure | 10 → 10 | 1.924 → 1.943 | +1.0% | 121.0 → 117.5 |
| First | 12 → 12 | 2.764 → 2.380 | -13.9% | 125.1 → 118.8 |
| Middle | 16 → 12 | 3.401 → 2.365 | -30.4% | 124.6 → 119.1 |
| Last | 20 → 12 | 4.004 → 2.436 | -39.2% | 124.9 → 119.8 |

A first-frequency failure leaves no completed work to preserve. An early retry can still save time by avoiding a backend switch on the remaining frequencies. The largest savings come late in the request. The candidate's unaffected frequencies matched the clean reference bit for bit. The worst field difference across the isolated candidate runs relative to the clean baseline was 6.68e-13 of the peak. Earlier measurements are retained separately under retry-* and in the logs. They overlap other diagnostic work and are excluded from the table.

This change is for top-level direct Automatic 2D monostatic sweeps. The desktop already recovered one frequency at a time. Single-frequency, certified, bistatic and fixed-backend paths keep their existing behavior.

## Dense sweep scheduling

For fresh Automatic monostatic sweeps, a worker that needs enough RAM to exclude even the smallest neighbor still receives only its share of the CPUs. The candidate compares the forecast cost of these isolated jobs alone with the cost of the full sweep using the parent CPU team. It uses sequential frequency dispatch with multithreaded solves only if the full sweep is cheaper, the dense plans and angle batches agree, and each job fits with the original reservations. It leaves the existing pool decision in place for incomplete, spooled, non-dense or explicitly sized plans. Live memory checks and numerical limits are unchanged. No new user setting is needed.

Each frequency uses its own mesh, both polarizations, P1 and 361 azimuths from 0° to 360° inclusive. Every row has a fixed budget and four available CPU cores. Each scheduled result is compared to a separately computed single-thread dense LU reference without incident-column compression. RSS is sampled for the process tree about every 100 ms. The sum can double-count shared pages and miss short peaks. Proportional and private memory traces are also included.

| Geometry, GHz | Cap GiB | Wall s, main → candidate | Time change | Peak RSS MiB, main → candidate | Worst candidate field vs LU |
|---|---:|---:|---:|---:|---:|
| Airfoil, 0.70–2.45 | 4.5 | 135.26 → 84.82 | -37.3% | 2,037 → 2,949 | 7.59e-13 |
| Asymmetric PEC, 1.2–6.6 | 3.45 | 68.37 → 36.65 | -46.4% | 1,023 → 1,409 | 1.73e-15 |
| Lossy magnetic trapezoid, 8–46 | 3.28 | 30.86 → 24.26 | -21.4% | 921 → 918 | 6.05e-15 |
| Rotated dielectric pair, 6–32 | 3.3 | 30.62 → 23.32 | -23.8% | 882 → 830 | 4.19e-11 |
| Rotated pair control, 0.70–1.65 | 3.2 | 8.46 → 8.38 | -0.9% | 504 → 514 | 3.75e-14 |

Airfoil uses mean wall time and maximum RSS over two runs per version. Its individual times were 130.46 and 140.06 s on main, 81.54 and 88.10 s on the candidate. The remaining scheduled workloads have one run per version. Treat these as exploratory measurements on a shared host. Other lightweight diagnostics overlapped parts of the original series. This six-frequency airfoil test does not establish a 1–10 GHz gain.

**Trade-offs.** The airfoil and asymmetric PEC used more peak memory, within their original caps. The rotated control kept two workers and matched main exactly. An injected 1 GHz worker memory refusal deferred one unit to the parent, with no missing or duplicate samples. A discarded alternative gave individual workers extra cores. It slowed the magnetic case from 30.86 to 38.57 s. Its implementation and traces are retained separately.

The solver may change backend under live worker reservations. On the original scheduler, one magnetic, two asymmetric PEC and one rotated-pair frequency ran hierarchically despite an initially dense plan. The sequential candidate ran those frequencies as dense. The reported timings include this effect. No change to hierarchical memory forecasts, compression tolerances, mesh rules or accuracy checks was needed.

## Numerical and physical checks

* **Scheduling.** All 29 frequency cases passed the 1e-10 field target over 20,938 complex samples. Worst peak-normalized complex error was 4.186e-11. Worst magnitude and phase differences were 4.126e-08 dB and 1.187e-07°. The normalization is per frequency and polarization. No tested point lay below −80 dB of its channel peak. Deep-null behavior remains unverified.
* **Reference comparisons.** On the rotated pair at 18 GHz the two schedules differed by 2.18e-10. Against dense LU, the original result missed the target at 2.14e-10 and the candidate passed at 6.48e-12. At 32 GHz the original matched the reference exactly and the candidate differed by 4.19e-11. Accuracy stayed within the target without improving at every angle. The scheduled reference residuals in the evidence describe dense LU. The following independent recovery tests check the returned candidate solutions on all rows.
* **Recovery.** Seven three-frequency sweeps with a final-frequency retry covered a rotated dielectric pair, narrow-gap sheet bridge, coating at two resolutions, sheet/dielectric junction, magnetic trapezoid and airfoil. All 15,162 columns passed the full same-mesh matrix checks. Worst physical backward error was 4.536e-15, equilibrated error 4.308e-13 and field difference 5.233e-12. Both backward-error limits remained 1e-12.
* **Scattering physics.** An independent PEC-cylinder series at five frequencies included interior Dirichlet and Neumann roots. The worst complex discrepancy dropped from 3.21e-3 to 7.96e-4 as the mesh doubled from 128 to 256 chords. Recovery differed from dense by at most 6.27e-14. For the coated cylinder, the largest 1 GHz error against the existing series reference fell from 2.38e-3 to 4.97e-4. Agreement with dense on an arbitrary mesh tests solution consistency. The cylinder checks additionally test convergence to an analytic result.
* **Integration.** All 203 tests passed, including 15 new regressions for dispatch, memory, partial results, progress, invalid inputs, retries, cancellation and integrity errors. Both patches were applied in order to a clean Git index and the resulting source trees verified.

## Scope and review

Linux x86-64, Debian 13, 4 CPU quota, 16 GiB, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. The scheduler study reaches 7,390 unknowns. No native Windows or macOS run, no naturally occurring out-of-memory event and no extrapolation to larger compressed sweeps. The failure timings use controlled injections. Repeat on Windows with the normal desktop mesh strategy, native commit monitoring, broad material coverage and at least three alternating pairs per workload before rollout.

Apply 01-frequency-recovery.patch and then 02-dense-scheduling.patch. REPRODUCE.md explains how to validate the saved evidence and rerun on clean worktrees. The tree identifiers record the exact code under test.
