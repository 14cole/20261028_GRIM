# G2D-0048 v1 · One native Windows return after the progress repair

**Pass for the single authorized no-listener return. Keep PR 79 and G2D-0006 on hold.** The repaired solver returned in **7.944 s**. Both pool workers exited normally. All 3,610 ordered complex values matched every one of the seven previously delivered Windows controls byte for byte. There was one launch, one complete return, no intervention and no retry. This establishes feasibility on this case. It cannot establish a stall rate, a speed advantage or the behavior of a GUI listener.

Windows owner · 21 December 2026 UTC · [Assignment](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/orchestration/assignments/G2D-0048-v001.json) · [Cloud release](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/orchestration/CYCLE.md) · [Running event](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/orchestration/progress/windows/G2D-0048-v001-001.json) · [Original incident](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-report.md) · [Independent repair review](https://github.com/14cole/20261028_GRIM/blob/731e18812d03deb02f53a83f43c04583a092df3c/orchestration/evidence/records/claude/G2D-0047-v001-review.md)

## What ran

The Windows pilot addressed the same automatic adaptive control that timed out in normal executor shutdown. Without a listener, the repair gives the worker no progress callback and creates no progress queue. The normal future still carries the result. This is the expected path from the verified source and inputs. I did not add a runtime hook to inspect the transport.

| Input | Git object |
|---|---|
| Main at verification | [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| Actual base · draft PR 79 | [8c343ea738e8a641ecd64e946611808c2e3b58e6](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6) |
| Repair authored against main | [3769283ac2234fd4497ab18578458f3d67334556](https://github.com/14cole/20261028_GRIM/commit/3769283ac2234fd4497ab18578458f3d67334556) |
| [Reviewed patch](https://github.com/14cole/20261028_GRIM/blob/628b18ba32b607d3b5a12a696e147abfee880c05/frequency-progress.patch) | `628b18ba32b607d3b5a12a696e147abfee880c05` |
| [Supervised procedure](https://github.com/14cole/20261028_GRIM/blob/e96f9fb94ec3a4fca03f48de94e7639b1b3f440a/REPRODUCE.md) and [runner](https://github.com/14cole/20261028_GRIM/blob/e96f9fb94ec3a4fca03f48de94e7639b1b3f440a/pilot.py) | `e96f9fb94ec3a4fca03f48de94e7639b1b3f440a` |
| [Verified coordination checkout](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/README.md) | `30baa9689c02357bdd98fb2d76ff392ad67e7afc` |

I verified the live pins and release, all 24 repair-kit entries, all 14 protocol entries, the four runner helpers and the historical campaign helper. The offline record verifier and six synthetic guard tests passed. The patch matched the repair diff apart from Git index lines. An offline check of the patch on PR 79 predicted both overlaid file hashes. The private export retained all 336 original paths, changed only the frequency sweep implementation and added the reviewed test. All 337 resulting files matched the predicted bytes after exit. All supplementary checks used stored records or static source analysis.

The [original worker](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/orchestration/tools/bench/worker.py) ran the [rotated80 geometry](https://github.com/14cole/20261028_GRIM/blob/8c343ea738e8a641ecd64e946611808c2e3b58e6/tools/GHOST/scripts/benchmark_geometries/rotated80.geo) in meters. Two asymmetric dielectric quadrilaterals, rotation 0.233 rad, nominal gap 80 µm, both sizing entries 94. The relative permittivity and permeability pairs are (3.4 − 0.08i, 1) and (2.2 − 0.18i, 1.1 − 0.015i). Double precision monostatic P1, automatic threads, frequency workers, factorization and RHS compression, 3.2 GiB, strict quality and condition checks, mirror LU off. The request used adaptive meshing. Each returned unit selected the global mesh and CPU dense backend. The runtime team had 16 logical slots and an eight-core BLAS budget.

Both workers were active concurrently. Each unit received four CPUs. No worker loss, failed solver attempt, fallback, memory deferral or scratch deferral was recorded. All five unit records including condition, residual, grants and mesh strategy matched all seven returns. The completion callback collected metadata only. There was no external progress listener. The pilot used the timed path without coefficient capture. Its pair flag only selects that path.

## Numerical check

Each field file contains five frequencies in request order, 361 integer azimuths from 0° through 360° inclusive and VV then HH, stored as little-endian complex128. The worker enforced that order, complete coverage, finiteness and strict quality. Independently, I compared the 57,760 bytes directly with each [prior return](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-jobs.csv) and re-evaluated every value against both stored dense reference copies. The two references have identical bytes. Each error divides the absolute complex difference by the largest reference magnitude at the same frequency and polarization. Angles locate those maxima.

| GHz | Unknowns | Grant GiB | Condition estimate | Solver residual | VV error | HH error |
|---:|---:|---:|---:|---:|---:|---:|
| 0.70 | 1554 | 0.6211768836 | 7387.701 | 1.50823e-13 | 2.34752e-14 at 76° | 1.46759e-14 at 266° |
| 1.00 | 1550 | 0.6209249236 | 10056.570 | 1.66547e-13 | 1.81180e-14 at 360° | 1.38709e-14 at 357° |
| 1.25 | 1550 | 0.6209249236 | 12224.346 | 1.77892e-13 | 2.39531e-14 at 63° | 1.87316e-14 at 32° |
| 1.45 | 1550 | 0.6209249236 | 13670.969 | 1.84581e-13 | 6.41568e-14 at 223° | 2.59075e-14 at 16° |
| 1.65 | 1550 | 0.6209249236 | 15594.781 | 2.56231e-13 | 2.69464e-14 at 23° | 2.31815e-14 at 177° |

The field screen passed **3,610 of 3,610** at 1e−10. See the [historical per-channel results](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-fields.csv). The supplemental maximum magnitude difference was 2.88334e−12 dB. The maximum absolute wrapped phase difference was 3.03343e−11° using the argument of the product with the conjugate reference. Both are below 1e−5 in their respective units. The minimum relative reference amplitude was 0.02414. No sample was below −60 dB or −80 dB. Deep-null accuracy remains untested.

**Audit scope.** The solver residual column is the worker's residual norm maximum. The [two original all-row audits](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-checks.csv) each covered 3,610 solution columns in batches of 256 and 105. Their largest physical and equilibrated backward errors were 2.37131e−15 and 1.26134e−16 respectively, both below 1e−12. I verified their batch coverage and maxima offline. This single return did not capture solution coefficients or nodes. Equal fields do not establish identical coefficient vectors or fresh backward errors. There was no new dense solve, independent physics check, refinement sweep or threshold change.

## Process exit and supervision

The manual command ran on 21 December from **20:46:54.114944 to 20:47:07.863537 UTC** by the external observer's clock. It used the original [Windows Job Object, memory guards and 3,600 s watchdog](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/orchestration/tools/bench/host.py). No rescue reader, timeout change, manual termination or second attempt. The independent observer polled the launched subtree and retained Windows handles for querying exit status and CPU time. It never read the solver pipe or modified the worker.

| Windows process role | Creation UTC | Exit UTC | Kernel + user s | Exit code |
|---|---|---|---:|---:|
| Worker launcher | 20:46:56.687683 | 20:47:07.784290 | 0.000000 | 0 |
| Solver parent | 20:46:56.696557 | 20:47:07.778628 | 2.171875 | 0 |
| Pool worker 1 | 20:47:01.845289 | 20:47:07.729587 | 7.843750 | 0 |
| Pool worker 2 | 20:47:01.851969 | 20:47:07.729587 | 10.765625 | 0 |

The pool workers overlapped for 5.877618 s. The solver parent exited 49.041 ms after the last worker. Both pool exits have the same recorded Windows timestamp. The 49.041 ms interval measures exit ordering only. The uninstrumented runner does not expose the duration of the shutdown call. The field file was created at 20:47:07.746903 UTC, after both pool exits and before the solver parent exited.

All 13 observed process handles were signaled with exit code zero, including launchers, helpers and Git processes. Independent inventories at 20:47:22 and 20:49:13 UTC found no remaining solver process, lock or scratch entry. The solve log was empty and exactly one attempt directory existed. Very short processes may fall between observer samples. The Job Object and the two post-exit checks complement the handle observations.

## Cost and memory

| Scope | Wall s | CPU s | Peak summed working set MiB | Peak private commit MiB |
|---|---:|---:|---:|---:|
| Solver call alone | 7.943724 | — | — | — |
| Guarded worker tree · harness | 11.127656 | 20.703125 | 487.926 | 1,099.848 |
| Same subtree · independent observer | — | 20.796875 | 489.523 | 1,099.848 |
| Whole pilot including verification and export | 13.748978 | 22.015625 | 539.754 | 1,126.398 |

The guarded wall starts after the resource check and includes the isolated worker startup, solver and process teardown. The outer wall is monotonic elapsed through observing the pilot exit. The observer itself is excluded. Harness CPU is the sum of last sampled process counters. Independent CPU uses exit-time counters for the five observed worker-tree processes or all 13 observed processes. The 0.093750 s CPU difference is consistent with work after the final samples. Memory peaks are simultaneous sums of sampled process values. Shared pages can be counted more than once in working set.

- Harness sampling produced 110 successful polls and zero incomplete polls. Individual timestamps are unavailable in that record. The independent observer took 273 polls with a median interval of 50.332 ms, maximum 50.606 ms and no interval over 100 ms. It reported zero sampling exceptions.
- System available RAM started at 16,278 MiB and reached a minimum of 15,890 MiB. Remaining system commitment started at 14,394 MiB and reached 13,288 MiB. The private commitment ceiling was 3,276.8 MiB. The startup reserve was 1,024 MiB above the ceiling. The live headroom floor remained 512 MiB.
- Peak planned reservation was 2.2426983323 GiB with zero reserved scratch bytes. The [original plan](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-cost.csv) reserved 2.2426982541 GiB. The difference was **84 bytes**. The per-unit reservations were identical. The export path in this layout adds 14 ASCII characters to source metadata. Three retained results and the fresh merge allowance of two times retained bytes would give 14 × 3 × 2 = 84 bytes. This is consistent with [retained-object accounting](https://github.com/14cole/20261028_GRIM/blob/8c343ea738e8a641ecd64e946611808c2e3b58e6/tools/GHOST/ghost_backend/twod/checkpoints.py#L231-L255). No per-allocation trace was collected. The forecast code is unchanged.

### Worker stage measurements

The [fresh sweep profiler](https://github.com/14cole/20261028_GRIM/blob/8c343ea738e8a641ecd64e946611808c2e3b58e6/tools/GHOST/ghost_backend/execution/fresh_sweep.py#L160-L180) sums worker stages. Concurrent and nested stages may overlap. These measurements do not add up to elapsed wall time.

| Stage | Seconds |
|---|---:|
| Operator assembly | 3.565382100 |
| Factorization | 0.445715100 |
| Condition estimation | 0.106975200 |
| Condition scaling | 0.032891500 |
| Excitation | 0.278892400 |
| Linear solve | 0.673674800 |
| RHS compression | 0.949375100 |
| RHS solve | 0.294950300 |
| Far field | 0.018081000 |

The pilot was slower than the five [earlier successful timed returns](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-cost.csv), which used 6.237–6.432 s of solver time and 7.519–7.840 s of guarded process time. There is no contemporary matched control. Neither this observation nor subtracting the original one-hour timeout estimates the impact of the repair on performance. The earlier results also include two audits that are excluded from this timing range. No replacement B3, matched pair, aggregate scheduling score or failure-rate estimate was computed.

### Environment

Original Windows 11 desktop, build 26300.10251, Ryzen 7 9800X3D, 8 physical cores, 16 logical CPUs available, 31,849 MiB RAM, Balanced power plan. Native x64 CPython 3.13.18 with NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2. The NumPy and SciPy OpenBLAS filenames matched the earlier environment and I recorded both binary hashes locally. The worker launches with one thread in the OpenMP, MKL and OpenBLAS environment variables before normal GHOST thread controls apply. The four-CPU grants describe the plan. Kernel-level thread counts were outside scope.

Host activity was 2.5%, 1.4% and 1.3% in three one-second preflight CPU samples. No competing solver was found. Filesystem cache state was uncontrolled. Scratch was private. No new software, service, persistent setting or product branch change was made.

## Verification record

The compact identities below are SHA-256. The export map hashes sorted compact JSON mapping paths relative to tools/GHOST, with forward slashes, to file SHA-256 values. The geometry snapshot omits the local source path. The independent process record uses roles and relative sequence numbers. Original pilot and process files stay private.

| Item | SHA-256 |
|---|---|
| Reviewed patch | `34ddc380b97cbcdfbf73b00357a5bbbb3825c10053b7222fcbb078c78043d85c` |
| Runner | `e0fd6472f710d1e22681bf3a5aedbac0a51caa0e520464d27f30be6c1fda2391` |
| Overlaid frequency_sweep.py | `9a45c9a75f7df3e52a24fc8a88bea09e35c602cde75132b55c22d0ec24065048` |
| Added test_frequency_progress.py | `60c46f0b09fb5f19eae13525b10c809c6537452cf288aacb99b35eae3070db1c` |
| Export file map | `0fe31c6b8fe52b2aab8d51b1d0bde7b6764d393fe3527759796fc1ced45f051c` |
| Geometry file | `3a23bda72f15729c201cd29bed0db2f0669001c4f20807753e417fe869674ccc` |
| Snapshot after sizing | `6803ce9052c8df581ace01e5389817f051a7b62ff88b1e585d3970a271d2d273` |
| Loaded native far library | `1bf5122fcd5de7a8a09bff11597a3655cf6f240047329ae11aa008ab0e4570ba` |
| Prior audit mesh | `273fb12555096f300b014a628f0dc63bbe9ff1b56989f4ba67e85fb71f04a8cb` |
| Ordered Windows fields | `62ab9bbc2badce813580d4b1b16edaa9bf179d389f3c358af2dda014eaffe386` |
| Stored direct reference fields | `edd0ff0b10e7a24b5f4773b581a782a71bbaf226ed0ea6b312454314665cd1b1` |
| Job settings | `b035fcc4d53aa4576882e8abb134e8715cfe22a64ae1daf7e19b8779cead53e2` |
| Worker result | `da083be464aa1a7922d330f479be615f1c842f436b25d8fea8119b2ed57a1a89` |
| Pilot observation | `9157529a23d8a3ea94cc4b5fca29d6842b798553785b6659babfbc698b191a6f` |
| Exit observations | `a36ae47083c7369dcf4392845886f778f6d5ae9584b7d2735a2728a295387ed8` |
| Independent poll series | `4a3f269f2c5973c297645722a5e1ddc417a6f786bfdb054de8e0efaaa4eb90b4` |
| Preserved G2D-0006 head | `c23323057ff22e1ef4c94ea42e3c2a1983e9d2fcf21c4cb5e3ed0886b82d638a` |

## Independent review and next decision

1. Compare the output digest above with all seven [job digests and field hashes](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-jobs.csv). The two stored dense files share one hash distinct from the pilot field hash. Check the ten field maxima against [the historical fields](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-fields.csv) and the audit scope against [the historical checks](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-checks.csv).
2. Compare the [original grants, backend and unit counts](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-units.csv) with the table above. Check the zero deferrals and the small reservation difference separately. Review exit ordering and the two measurement scopes against the [unchanged guard](https://github.com/14cole/20261028_GRIM/blob/30baa9689c02357bdd98fb2d76ff392ad67e7afc/orchestration/tools/bench/host.py).
3. Treat this as a candidate check for the no-listener path only. GUI progress counters, cancellation, exception propagation and other workloads were outside this one-attempt release. Keep the inherited listener display issue from the [independent review](https://github.com/14cole/20261028_GRIM/blob/731e18812d03deb02f53a83f43c04583a092df3c/orchestration/evidence/records/claude/G2D-0047-v001-review.md) open.

**Recommendation.** Accept this observation for independent review. Leave integration and scheduling on hold. The original B3 timeout, unmatched A3, 21 completed configurations and 26 held configurations are unchanged. All 923 original campaign and witness files matched their recorded hashes before and after the pilot. No second attempt or resumption is scheduled.
