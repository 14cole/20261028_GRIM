# Desktop airfoil sweep concurrency

The released desktop 2D monostatic solver at `9160d4d` limits automatic frequency scheduling to two processes, even on machines with resources for four. PR 17 lets a fresh sweep run up to four frequencies. The scheduler recalculates thread shares, solve forecasts and interpreter overhead at widths of four, three and two, then uses the existing single-process path when necessary. The setting applies to both mesh workflows and to Automatic, Dense and Compressed backend selection. The desktop bistatic path runs sequentially. BoR and legacy checkpoint Automatic still cap the frequency pool at two. Batch and Slurm drivers have separate resource planners.

## Complete Linux desktop sweeps

Each run opened the released Qt Solver tab offscreen, set the root `airfoil.geo` to inches, and used the ordinary Run button, run-owned recovery and final .grim export. All ten frequencies from 1 through 10 GHz used 181 monostatic angles (−90° through 90°), both polarizations, Automatic backend selection, and Standard automatic mesh convergence. Three packaged Linux native libraries loaded and matched by SHA-256 across trees. Four physical Xeon Platinum 8573C cores were available under a four-CPU quota and a 16 GiB container limit. No previous fields were loaded.

| Run in execution order | Peak simultaneous worker PIDs | CPU slots per worker | Run through export | Peak summed process-tree RSS |
|---|---:|---:|---:|---:|
| Release 1 | 2 | 2 | 373.77 s | 6.55 GiB |
| Revised 1 | 4 | 1 | 325.53 s | 8.27 GiB |
| Revised 2 | 4 | 1 | 332.19 s | 8.31 GiB |
| Release 2 | 2 | 2 | 358.32 s | 6.49 GiB |

The mean completion time fell from 366.05 to 328.86 seconds, a 10.2% reduction. Four frequency calls overlapped for 109.5 and 102.9 seconds in the two revised runs. Process-level CPU samples showed four PIDs each consuming at least 75% of a core simultaneously for about 84 and 98 seconds respectively. Each run stayed within four granted CPU slots throughout. Summed RSS can count shared pages in multiple processes. Some forecast work shared CPU time with the first pair of runs. The second pair ran separately from that modeling. Two observations per version establish the result on this host and workload.

The first revised run started 10, 9, 8 and 3 GHz. Including a 0.5 GiB allowance for each worker, their 13.15 GiB reservation fit the 13.39 GiB solver budget. Substituting 7 GHz for 3 GHz would have raised the reservation to 15.45 GiB. The 8 GHz Dense solve reserved 4.03 GiB, while the 10 GHz Compressed solve reserved 3.03 GiB. Estimated cost and backend choice matter alongside frequency. The pool can accept a smaller waiting frequency when a more expensive one would exceed the remaining budget.

![Observed worker intervals for the first Linux run of each version](linux-overlap.png)

## Numerical comparison

The four Linux sweeps each exported 3,620 finite complex amplitudes, with identical angles and frequency ordering. Every frequency passed both quality and mesh convergence checks. All runs selected P3 and the same panel counts, ranging from 414 at 1 GHz to 2,502 at 10 GHz. The largest difference between the first release run and either candidate run was 7.864e-12 of the released peak for the respective frequency and polarization. The two candidate exports had bit-identical field arrays. The two release exports themselves differed by up to 7.864e-12. At 1 GHz the first release run finished with Compressed after a live memory check, while both candidate runs finished with Dense. All other final backend choices matched in the first comparison. The field check measures the effect of scheduling. It uses no external scattering reference.

## Limited-memory numerical control

On the same four-core Linux host, a fresh 1–4 GHz sweep on the final candidate declared a 4.5 GiB allocation through the existing Slurm memory input. The solver calculated a 3.869 GiB budget. It priced four, three and then two workers. It ran two real processes with two CPU slots each, overlapping for 23.4 seconds, and reserved at most 3.785 GiB including interpreters. All four frequencies certified, with a maximum difference of 7.864e-12 from the corresponding release fields. The imposed allocation exercises resource admission without filling the machine with unrelated data.

## Apple-silicon desktop sweep

The same GUI workflow ran on a hosted Apple-silicon Mac with three cores, 7 GiB installed, macOS 26.7.2, and NumPy/SciPy linked to Apple Accelerate. The released code had about 2.67 GiB available to the solver when it priced the pool. Two frequency reservations plus the interpreters did not fit. The parent completed all ten frequencies sequentially in 483.67 seconds with peak process-tree RSS of 1.72 GiB.

The revised build had a 3.10 GiB solver budget, rejected a three-worker pool and admitted two. It ran the 1 and 2 GHz frequency workers together for 7.86 seconds and finished 8–10 GHz in the parent. Its largest concurrent reservation was 3.091 GiB. The full sweep took 456.15 seconds with peak process-tree RSS of 2.13 GiB. This single pair had different starting memory budgets, so it establishes the scheduler's behavior on the Mac and cannot isolate a Mac speedup. A physical 32 GiB MacBook was not tested.

All ten Mac frequencies passed both gates with the same published meshes. The largest difference across 3,620 complex field values was 4.20e-12 of the relevant peak. Automatic selected Compressed at 2–5 GHz in the revised run and Dense in the release run. The study's original validator assumed every successful solve ran in a child process and raised a KeyError on the released serial run after the field comparison. The revised validator accounts for serial and parent-completed frequencies. It passed on the original exports both in CI and in a separate local reanalysis. The source archive's SHA-256 is `ba5243f307fcd39751446915dac336e96521a910eb697a5f39a4c0df18466fce`.

[Original Mac records and both field arrays](macos-original.zip) · [Verification results](macos-verified.json) · [Independent reanalysis job](https://github.com/14cole/20261028_GRIM/actions/runs/46791736827)

## CPU and RAM sensitivity

The independent forecast script used the GUI geometry parser, setup preflight, solver request and numerical resource estimator. At the observed release budget it reproduced all ten CPU-cost and memory-reservation forecasts. At two usable cores even the revised pool peaked at two. The table gives modeled pool capacity and initially launched frequencies for four usable cores. Both 181 and 361 angles gave the same counts, though their per-frequency costs and first frequency sets differed.

| RAM available to the solver after headroom | Pool slots | Frequencies admitted initially | Possible peak in this schedule |
|---|---:|---:|---:|
| 4 GiB | 2 | 1 | 2 |
| 6 GiB | 3 | 2 | 2–3 |
| 8 GiB | 4 | 2 | 2–4 |
| 12 GiB | 4 | 3 | 3–4 |
| 16 GiB | 4 | 4 | 4 |
| 24 GiB | 4 | 4 | 4 |

The possible peak spans completion orders for successful jobs with run-owned recovery. It counts submitted jobs. The separate numerical runs instrument the actual child processes. On this geometry the four highest-priority frequencies require about 15.45 GiB at 181 angles and 16.11 GiB at the desktop default of 361 angles. Cheaper combinations can start with less. Pool sizing uses available RAM and includes solver safety margins, interpreter reservations and CPU availability. Changes in external memory use can still trigger the solver's ordinary live admission checks and parent retry.

## Decision

The revised scheduler reliably used four frequencies on the tested four-core host, reduced elapsed time in both Linux comparisons, and reduced concurrency under tight allocations. The 30 repository tests passed on Linux, macOS Apple silicon and macOS Intel. The results support enabling the four-worker ceiling for fresh desktop 2D monostatic sweeps. The study does not establish optimal worker counts for every geometry or a speed percentage for another machine.

[Production PR 17](https://github.com/14cole/20261028_GRIM/pull/17) · [macOS distribution and regression checks](https://github.com/14cole/20261028_GRIM/actions/runs/46789546384)

## Reproduction

The production branch is `codex/ghost-airfoil-frequency-concurrency-2026-12-02`. Linux repeated sweeps used revision `28f9c8d`. The final candidate `1832a7b` also supplies the child CPU ceiling to Apple's Accelerate before NumPy or SciPy loads, respecting a smaller explicit BLAS setting or inherited thread limit. The evidence branch contains the scripts and raw exports separately from the production PR.

[Reproduction commands](REPRODUCE.md) · [Pre-comparison criteria](PROTOCOL.md) · [Forecast method](forecast/FORECAST.md) · [Linux numerical records, fields and modeled scenarios](evidence.zip)
