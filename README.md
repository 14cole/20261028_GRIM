# G2D-0058 · Windows memory during shared P1 sheet assembly

**Light reduced peak working set and process commit in all six matched pairs on the 15,220-unknown cards case.** At one thread, the median savings were 178.05 MiB of working set and 178.28 MiB of commit. At four threads, they were 116.96 MiB and 105.52 MiB. The end-to-end timing advantage was small, and two processes took longer with light.

**Recommendation.** Retain the shorter array lifetimes and deferred projection copy as a research candidate. Leave default dispatch, admission budgets and forecasts unchanged. A separate, approved replication on another large asymmetric sheet geometry should precede any wider memory claim. These data do not justify a speed claim or integration.

Windows owner · 22 December 2026 UTC · [Assignment](https://github.com/14cole/20261028_GRIM/blob/1c1fcef1c3aaf1d9048cb02ba20561739f397999/orchestration/assignments/G2D-0058-v001.json) · [Small-audit checkpoint](https://github.com/14cole/20261028_GRIM/blob/75e63c842214e1110d76926f8f0a7f575e061191/orchestration/progress/windows/G2D-0058-v001-002.json) · [Method and reproduction](REPRODUCE.md) · [Research log and limitations](NOTES.md) · [Checksums](SHA256SUMS)

## What changed

The stock arm assembled independently. The paired arm shared eligible P1 sheet coefficient queries for the two polarizations. Light retained that same pairing, released temporary arrays earlier, performed selected arithmetic in place, limited relative-error work to blocks of 32 columns and delayed the TE projection copy until the original endpoint values were needed. All arms used the same shipped Windows kernels. The comparison used standard fitting throughout and excluded the experimental radial kernel.

The timing question is the incremental cost of **light versus paired**. Both performed shared assembly. The small stock runs are accuracy controls. There is no large stock timing, no large dense reference and no cross-platform speed ratio.

| Source | Immutable revision |
| --- | --- |
| Main | [`9031e3af37857db4cd78c330b57722d0f03885a4`](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| Standalone comparison kit | [`9f84c262075accdf78937785053ebffbbb1bf9a8`](https://github.com/14cole/20261028_GRIM/commit/9f84c262075accdf78937785053ebffbbb1bf9a8) |

Windows 11 x64 build 26300.10251, Ryzen 7 9800X3D, 8 cores / 16 logical processors, 31,849 MiB RAM, Balanced power plan, CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2. Two OpenBLAS pools reported the requested budget in each solve. The compressed inverse builder and the small-product solve used one BLAS thread internally even at the four-thread budget. [Verified environment and digests](data/environment.json)

## Matched memory and timing observations

The two warped strips in `cards` were measured at 16 GHz with P1, 361 monostatic azimuths per polarization and a 2 GiB solver budget. Every invocation used a fresh native interpreter. The three pairs per budget ran serially in the order below. Deltas are light minus paired. Percentages are computed within each pair before taking the median. Ranges are empirical minima and maxima.

| Threads | Metric | Median Δ | Median Δ% | Range of Δ% | Lower with light |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | Working set | -178.05 MiB | -15.76% | -15.76 to -15.64 | 3/3 |
| 1 | Commit | -178.28 MiB | -15.24% | -15.24 to -15.16 | 3/3 |
| 1 | Solver | -0.472 s | -1.45% | -1.94 to -0.71 | 3/3 |
| 1 | Process | -0.166 s | -0.49% | -1.00 to +0.15 | 2/3 |
| 1 | CPU | -0.125 s | -0.37% | -0.83 to +0.51 | 2/3 |
| 4 | Working set | -116.96 MiB | -10.29% | -10.52 to -10.12 | 3/3 |
| 4 | Commit | -105.52 MiB | -6.77% | -6.81 to -6.66 | 3/3 |
| 4 | Solver | -0.464 s | -2.17% | -2.20 to -0.80 | 3/3 |
| 4 | Process | -0.129 s | -0.57% | -0.73 to +0.62 | 2/3 |
| 4 | CPU | -0.078 s | -0.17% | -1.95 to +0.61 | 2/3 |

Every numeric pair below is **paired / light**, including when light ran first. P means paired, L means light. Process seconds use Windows process creation and exit timestamps. CPU is user plus kernel time. The solver timer excludes interpreter startup and kit setup.

| Threads | Pair | Order | Working set MiB | Commit MiB | Solver s | Process s | CPU s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | P → L | 1130.02 / 951.91 | 1169.99 / 991.64 | 32.785 / 32.148 | 34.096 / 33.757 | 33.828 / 33.547 |
| 1 | 2 | L → P | 1129.87 / 951.82 | 1169.85 / 991.57 | 32.496 / 32.024 | 33.800 / 33.634 | 33.625 / 33.500 |
| 1 | 3 | P → L | 1128.98 / 952.36 | 1169.23 / 991.97 | 32.372 / 32.142 | 33.701 / 33.751 | 33.484 / 33.656 |
| 4 | 1 | P → L | 1137.76 / 1018.07 | 1559.48 / 1455.66 | 21.338 / 21.167 | 22.630 / 22.769 | 45.734 / 45.656 |
| 4 | 2 | L → P | 1135.95 / 1020.98 | 1557.71 / 1452.20 | 21.403 / 20.932 | 22.708 / 22.543 | 46.500 / 45.594 |
| 4 | 3 | P → L | 1136.65 / 1019.70 | 1558.24 / 1452.18 | 21.445 / 20.980 | 22.729 / 22.600 | 45.766 / 46.047 |

[All measurements](data/runs.csv) · [Process accounting](data/processes.csv) · [Individual differences](data/pairs.csv) · [Medians and ranges](data/summary.csv) · [Stage durations](data/stages.csv)

### Costs and regressions

- All six solver timings favored light. End-to-end process time increased by 0.050 s in one-thread pair 3 and 0.140 s in four-thread pair 1. CPU time increased in one pair at each budget. Three pairs per budget, with two paired-first starts, give limited information about order, noise and repeatability.
- The interval from kit module initialization to the solver timer grew by a median 0.298 s at one thread and 0.313 s at four. This interval includes imports, setup and installation of the experimental Python changes. The records cannot isolate their individual costs.
- Far-field time increased in every pair. The median increases were 19.27 ms at one thread and 17.89 ms at four. Restoring the endpoint projection later is a plausible contributor. Four-thread factorization and condition estimation also rose in all three pairs, by medians of 11.73 and 5.30 ms. The stage timers include nested work.
- The 2 GiB budget stayed binding. The recorded compressed solve requirement was 1.8123 GiB in both arms. Peak process commit reached 84.03% of that figure. A smaller observed peak is insufficient reason to lower a forecast covering other inputs. No scratch files were observed in the private temporary directories. Sampling can miss short-lived files. [Resource checks](data/memory.csv)

## Numerical audit

Thirty-two small runs covered four geometries, four arms and two thread budgets. The three compressed arms were each compared with independently assembled dense LU on the same mesh. **All 17,328 compressed columns passed** both full-row tests and the complex field check. That covers 28,378,932 equation entries for each backward-error metric. The limits remained `1e-12` physical and equilibrated and `1e-10` for peak-normalized complex field error. The table gives maxima across the three compressed arms and both polarizations, with a separate light field column.

| Case | Threads | Unknowns | Physical | Equilibrated | Field | Light field |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ramp` | 1 | 1,422 | 1.506e-13 | 3.047e-14 | 2.481e-13 | 1.147e-13 |
| `strips` | 1 | 1,331 | 1.543e-13 | 2.202e-14 | 7.217e-13 | 2.177e-13 |
| `fansmall` | 1 | 1,743 | 3.472e-13 | 3.428e-14 | 2.244e-13 | 7.620e-14 |
| `loose` | 1 | 2,055 | 2.981e-14 | 1.153e-14 | 4.684e-12 | 4.684e-12 |
| `ramp` | 4 | 1,422 | 1.506e-13 | 3.047e-14 | 2.479e-13 | 1.146e-13 |
| `strips` | 4 | 1,331 | 1.543e-13 | 2.202e-14 | 7.221e-13 | 2.166e-13 |
| `fansmall` | 4 | 1,743 | 3.472e-13 | 3.428e-14 | 2.243e-13 | 7.642e-14 |
| `loose` | 4 | 2,055 | 2.981e-14 | 1.153e-14 | 4.683e-12 | 4.683e-12 |

- The worst physical error was `3.47183e-13` on stock `fansmall` VV at 66° and one thread. The worst equilibrated error was `3.42814e-14` on stock `fansmall` HH at 158° and four threads. The largest field discrepancy was `4.68375e-12` on `loose` VV at 93° and one thread, shared by all three arms.
- At each budget, the small paired and light solution arrays and complex fields were byte-identical. Their full operator records matched. The mixed sheet and dielectric control `loose` never requested joint assembly or endpoint restoration. Its stock, paired and light solution and operator records matched. Small one-off peaks varied, including a 24.69 MiB increase in light commit versus paired on the four-thread mixed control.
- There were no sweep fallback batches, dense fallback reasons, GMRES columns or failed native guards. Routine iterative refinement remained active. Every run retained the expected open-sheet endpoint warning. The [first post-run accounting stop](NOTES.md#first-capture-accounting) is preserved. No solver invocation was repeated to replace an observation.

[Per-batch maxima, azimuths and array hashes](data/batch_audit.csv) · [VV and HH fields, phase and magnitude](data/field_audit.csv) · [Channel records](data/channels.csv)

## What stayed fixed on cards

All 12 timings produced the same ordered complex field SHA-256, `fc82e7549151fb2eacc625df48c02c1d592f09f76fa1df27850e3d046076fd88`. Within each matched pair, all operator records and inverse numerical records agreed. Each run served 24,573,409 shared coefficient requests in 1,091 chunks, counted once across both channels. Each light run deferred and restored both endpoint projections. Both channels retained their own inverse and operator.

| Channel | Input / factor columns | Operator rank | Inverse rank | Operator MiB | Inverse MiB | Condition estimate | Sampled solution error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| VV | 361 / 91 | 18 | 43 | 198.32 | 104.86 | 58572.847 | 2.091e-13 |
| HH | 361 / 90 | 18 | 38 | 201.51 | 97.30 | 348.999 | 8.094e-14 |

The 2,048 inverse rank ceiling is separate from the observed ranks. The 722 requested columns used 181 factor columns after angular compression. Each channel accepted two batches, reused a basis once, used six refinement steps and recorded zero fallback batches.

The solver checked exact sample rows. The timing checker compared the field hashes and solver statistics. It does not save the large solution arrays. The maximum sampled **solution** backward error was `2.09059e-13` against `1e-12`. The unscaled **operator approximation** diagnostic reached `1.41354e-12` against its own `1e-11` limit. Each channel sampled 128 rows. These observations give no full-row or independent physical accuracy guarantee on the large mesh.

The matching storage and numerical work support a temporary workspace explanation. A single complex128 array of 15,220 rows and 256 columns occupies 59.45 MiB. The measured working-set savings are roughly three such arrays at one thread and two at four. This is a scale comparison only. No allocation trace isolates the contribution of each edit.

## Decision boundary

This is a targeted Windows comparison on one large geometry with four small controls. No large fan, solver scheduling campaign or independent physical convergence study was authorized. Hold integration and preserve the 1,024 cutoff, all checks, defaults and resource protections. PR 79, G2D-0006, B3, unmatched A3, G2D-0024 and all 26 deferred settings remain held. Cloud review of this evidence is separate from the G2D-0056 review.
