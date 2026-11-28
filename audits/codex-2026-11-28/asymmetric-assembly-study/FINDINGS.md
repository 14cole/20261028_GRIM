# GHOST solver experiments on asymmetric geometries

**Keep the current scheduler and coefficient sampler.** Neither prototype delivered a repeatable end-to-end benefit across the asymmetric cases. A separate change removed real temporary allocations during angle compression. It produced identical fields, but neither the smaller physical cases nor the 11,434-unknown certified case showed a reproducible reduction in whole-process peak RAM. Keep it as an unapplied research patch. There is no candidate from this study to merge for desktop performance.

The study used the production code and distributed Linux kernels at `fd73eb9dfc51f7397d8b809b912cf538a0efa3a3`, the reviewed PR #8 head. Every experiment solves both polarizations and 180–360 monostatic angles unless explicitly identified as a matrix or allocation diagnostic. Each geometry and solve starts fresh. The trial code runs only in the research processes. [Base revision](https://github.com/14cole/20261028_GRIM/commit/fd73eb9dfc51f7397d8b809b912cf538a0efa3a3)

## Scheduling distant interactions

The production Compressed builder keeps one outstanding task per worker and admits each result in submission order. The prototype admits completed distant-interaction results as workers finish so that another task can start immediately. It preserves the cap, the sampling seeds, and the order of the final numerical blocks. The experiment verified cancellation, worker exceptions and admission failure. It did not change close-panel integration, factorization or angle batch sizing.

| Specified P1 geometry | Largest system per polarization | Baseline → trial median job time | Baseline → trial median peak RSS |
|---|---:|---:|---:|
| Two unequal eccentric PEC cores in distinct lossy dielectric coatings, 10 GHz, 180 angles | 4,416 | 23.35 → 22.80 s | 613.9 → 618.7 MiB |
| Asymmetric indented, lossy magnetic dielectric, 4 GHz, 360 angles | 3,072 | 13.04 → 13.50 s | 356.9 → 354.4 MiB |

Each two-core comparison had two clean runs per version plus separate traces. Both timing ranges overlapped, and the median change reversed sign between geometries. All 18 public numeric columns matched bit for bit, including the residuals. A fresh Dense comparison on the dielectric and a same-input archived Dense comparison on the coated pair agreed with Compressed to within 1.43e−12 and 3.77e−11 of the peak complex field respectively.

The four-core reference used the supplied airfoil with additional camber so its upper and lower surfaces give different monostatic responses. All 360 directions were solved separately at 10 GHz. Standard certification accepted P2 then P3 on 2,502 panels, with 11,434 unknowns in the largest system. Linux loaded `libghost_far.so` and `libghost_table.so`. Reflecting the full result about the x axis would give peak-normalized errors above 1.15 for each polarization.

Across the 16 parallel far-interaction waves (231 tasks), the reference had tasks occupying 85.1% of worker slots and the ready-first trial reached 93.4%. In that diagnostic pair, elapsed time inside those waves grew from 42.07 to 46.16 s. Aggregate time spent inside individual tasks grew from 141.08 to 170.19 worker-seconds. Worker-slot occupancy includes time a worker spends inside a task waiting for CPU or resources. This measurement cannot identify the underlying hardware bottleneck. Replaying the recorded reference task durations with their costs artificially held fixed predicted 41.98 s under ordered admission and 39.25 s under ready-first dispatch. The real measurement demonstrates the limit of using that prediction to prioritize a production change.

The full traced jobs took 93.91 s with the original scheduler and 102.53 s with ready-first. The clean ready-first job took 98.79 s against 96.22 and 95.15 s for the clean baseline runs. For the final paired operator build, both schedulers reported 27,813,019 coefficients in 1,007 queries. Retained sizes, maximum ranks, sampled-row errors, mesh decisions and all 18 public numeric columns matched. Keep the existing scheduler.

## Reusing row–column intersections in Compressed assembly

The Compressed builder requests selected rows and columns to represent distant panel interactions. Its samples overlap at their intersections. The trial reuses training entries already retained during the current build and continues to compute validation entries independently. On a sufficiently attenuating material, restricting the rows in a query can change how the existing code omits weak contributions. A conservative eligibility test avoids this change.

| Geometry | Unknowns | All construction entries | Reusable share with original checks |
|---|---:|---:|---:|
| Irregular PEC body, 180 angles | 1,536 | 1,159,488 | 1.47% |
| Lossy, asymmetric dielectric with an offset PEC body, 180 angles | 1,920 | 2,481,960 | 1.32% |
| More strongly attenuating mixed case | 1,920 | 2,195,520 | 0% eligible |
| Larger irregular PEC body, baseline count | 4,096 | 3,997,312 | 0.80% potentially reusable |

On the mixed case the clean median moved from 10.17 to 10.08 s, with overlapping ranges. The PEC result depended on run order. Peak RSS stayed within about 0.3 MiB on the clean comparisons. Independent full-row checks gave relative discrepancies up to 1.58e−12 both before and after the change. The largest change in any output amplitude was 7.13e−15 of that polarization's peak. All 18 numeric columns in the strong-loss guard case were identical. Close this trial.

## Removing temporary arrays in angular compression

When incident fields first enter the angular solver, the retained basis can have zero columns. Multiplying by that empty basis still materializes full arrays of complex zeros. In the prototype, QR takes ownership of the private scaled incident-field buffer directly. It preserves two projections when a basis already exists and also releases unneeded buffers after a basis restart. The trial leaves angle selection, compression acceptance and physical residual checks intact.

At 17,086 unknowns by 256 incident columns, the traced peak up to the first QR fell from 200.36 to 67.00 MiB, a 133.36 MiB reduction. A separate experiment ran the entire production angular routine on a controlled diagonal operator with asymmetric plane-wave data. Its traced peak fell by 28.45 MiB when the basis was accepted and by 66.74 MiB when it was rejected. These are allocation measurements within the measured parts of the program. 

Eighteen fresh 1,152-unknown physical dielectric solves covered Dense and Compressed, successful and rejected compression, and the Dense direct-solve control. All 18 numeric output columns and the exported complex fields were bit-identical across versions. Complete-job time and RSS ranges overlapped in the repeated Dense runs. Independent regression probes on a separate nonsymmetric complex matrix checked for accidental input mutation, basis restart, zero columns, numerical residuals and nonfinite input rejection.

On the larger certified cambered airfoil, the default angle-compression setting accepted two batches per polarization on the final mesh, so the changed code ran in the ordinary workflow. Four clean jobs ran trial–baseline–baseline–trial, one job at a time on the same four-core allocation. All seven certified runs across the two investigations preserved both meshes and their decisions, the largest operators' ranks and sampled-row errors, and all 18 numeric output columns. There were 720 complex amplitudes per run.

| 10 GHz, 360 directions, 11,434 unknowns | Fresh complete-job times | Peak process RSS |
|---|---:|---:|
| Baseline | 96.22, 95.15 s | 1,421.6, 1,441.4 MiB |
| Angular buffer trial | 94.58, 99.78 s | 1,465.0, 1,427.3 MiB |

The order reversal and overlapping ranges leave no demonstrated whole-job time or RAM gain. The 133.36 MiB figure describes the controlled pre-QR allocation. If the solver later has a reproducible RAM-limited physical job whose process high-water mark occurs during this work, the archived patch can be evaluated directly. The measurements here used one Linux host with a 16 GiB cgroup and one to four CPUs. Windows, workloads above 11,434 physical unknowns and a 32 GiB desktop at its memory limit were outside this comparison.

## Evidence

Raw fields, full-row checks, per-process measurements, input hashes, worker trace events, the unapplied angular trial patch and the experiment drivers are included in the evidence archive. The component reports distinguish specified meshes, Standard mesh certification, and controlled allocation diagnostics. [Reproduction instructions](REPRODUCE.md) · [Evidence archive](EVIDENCE.tar.xz)
