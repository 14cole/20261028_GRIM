# GHOST improvement study, independent cross-examination

Claude studied `5fe7469` and published at `969d6af` on `claude/stoic-johnson-3i6k4f`. I tested against `cd7b51d`, which also includes the shared scratch repair in PR 21. PR 22 (strip reuse) and PR 23 (legacy pairing) merged separately. The resulting production main is `043e9c8ad97cc63ad45bbcf2dc9612b05ff69bd0`. The two fixes touch two Python modules, add four tests and require no native rebuild. The work here covers the two-dimensional monostatic solver. Numerical agreement at a fixed mesh measures the effect of the implementation change. It does not establish the physical error of that mesh.

| Claude item | Decision | Evidence that matters |
|---|---|---|
| 1. Repeated magnetic-layer strips | Accept, PR 22 | Removing redundant evaluations cuts 45–48% from matched complete jobs on a different geometry. |
| 2. Automatic routing of large thin layers | Confirm the misranking on the tested configuration. Defer the proposed general rule. | The hierarchical flag can mix formulations and frequencies. Disk-backed Dense has a different cost. |
| 3. Relaxed mixed-LU condition probes | Reject | The default quality gate can accept nearly 100% error in a manufactured solution with a tiny residual. |
| 4. Frequency-pool width | Confirm that a remainder can go unused. Retain the current policy pending workload-specific evidence. | Two frequencies on a three-CPU grant differ from a full ten-frequency airfoil sweep. |
| 5. Conductor crossover | Retain the 10,000-unknown starting preference | The time crossover depends on the geometry, hardware and CPU grant. |
| 6. Native hierarchical assembly | Profile further only with a specific candidate | Assembly dominates the large job. The share spent in Python bytecode or holding the GIL was not measured. |
| 7. Legacy `auto` paired assembly | Accept, PR 23 | Real LU, hierarchical factors, a one-byte admission boundary and a forced fallback behaved as expected. |
| 8. Native far-kernel batching | Close this implementation | Byte-identical on the archived tile and no reproducible portable speed advantage. |

## 1. Reuse within one Compressed solve

The nonlocal thin-layer coefficient operator had one column-strip slot. Successive row tiles explicitly requested the same columns, and the operator discarded and reconstructed the slot. PR 22 checks the validated, ordered copy of the IDs before releasing the previous value. The oracle fixes the matrix geometry, frequency, material law and polarization for its lifetime. The two polarizations have separate results. Invalid columns still raise, changing column order rebuilds the strip, changing a returned tile does not modify it, and an interrupted replacement can be retried. The ordinary regional reciprocal and child-process tile paths use a different oracle. Nothing is stored between runs.

I used an open, asymmetric spiral arc at 3.4 GHz with relative permittivity 2.9−0.08i, relative permeability 1.27−0.025i and 0.37 mm layer thickness. The fixed-P1 Linux runs used the packaged native libraries and two assigned CPUs to compute both polarizations at 180 monostatic angles. Times include interpreter start. In order, stock / candidate / candidate / stock took **59.11 / 32.80 / 32.56 / 62.95 s** at 820 panels (1,642 unknowns). Strip builds fell from 48 to 24, and successful native far-block calls from 1,536 to 1,248. All 360 complex field values matched bit for bit in each repeat. The maximum residual was 1.84e-15 in all four. The measured RSS ranges overlapped, 200–204 vs 204–218 MiB rounded.

At 1,510 panels (3,022 unknowns), 544 requests needed 58 strip builds. The additional builds occur across changing ordered groups and separate per-polarization operators. The process option was explicitly enabled. With 16 groups and 256 tiles the worker count would have been two for a process-capable oracle. This `NativeOracle` reported ineligible and zero child PIDs were observed. Candidate Compressed took 58.33 s and 337.6 MiB. Dense on precisely the same mesh took 11.83 s and 430.0 MiB. Worst complex field difference was 4.06e-15 of the corresponding polarization peak.

For a positive process control I ran the public PEC-backed coating at 1 GHz, 160 panels/240 unknowns, 180 angles, both polarizations. The research harness disabled hierarchical assembly and set tile width 16 to qualify 256 tiles on this small geometry. Both versions used two distinct child PIDs. They split 136 tasks, including all 120 reciprocal off-diagonal tasks and 16 diagonals. All complex fields and residuals matched bit for bit. That establishes the child and reciprocal paths were actually exercised on an eligible oracle.

In Claude’s 1,500-panel archive the 406.38 s stock run was profiled and the 44.58 s candidate run was not. Those are unsuitable for an exact speedup. The reported separate 376/48-second pair has no matching raw timer output in that archive. The archived complex fields agree within 1.20e-15. At 6,000 panels, the archived completed jobs give 726.76 s and 2,797 MiB for repaired Compressed versus 121.79 s and 4,844 MiB for Dense. The archived field difference is at most 1.18e-13. The original Compressed attempt stopped at 97 minutes, so there is no measured complete stock time for that comparison.

## 2. What Automatic knows

The source and product documentation state a general size preference across admitted backends. The historical measurements justifying large-system Compressed tested hierarchical assembly on conductors. They do not establish a speed crossover for a nonlocal tiled magnetic layer. On Claude’s 12,002-unknown layer, the three-CPU stage scores are 24.92 Dense and 25.12 Compressed. Both are eligible with ample RAM. The size preference overrides the slightly cheaper Dense score. Stage scores are relative work units, not predicted seconds.

| Configured solve budget, GiB | Actual desktop planner selection | Dense plan | Explanation |
|---:|---|---|---|
| 3.5 | Compressed | 2.85 GiB + disk | Neither fits the 20% margin and both fit the hard ceiling. |
| 4 | Dense | 2.85 GiB + disk | Only Dense fits with the margin. |
| 5 and 6 | Compressed | 2.85 GiB + disk | Both fit with the margin. |
| 32 configured on Linux | Compressed | 4.97 GiB in RAM | Live availability capped the effective budget around 13.4 GiB. |
| 32 actually available, simulated | Compressed | 4.97 GiB in RAM | Same route as above. This is a planner simulation. |

Compressed forecast about 3.52 GiB with ample RAM. The disk-backed Dense plan requires a temporary file of 2.15 GiB. Forcing in-memory residuals leaves only Compressed admitted at the 3.5/4/5/6 GiB budgets, including the normal 20% preference. A raw `hmatrix` flag is insufficient for retuning. Turning hierarchical assembly off on a regular 10,000-unknown conductor makes the proposed general rule change its backend too. A nonmagnetic strip control has a nonlocal TE tile system and a local hierarchical TM system under one aggregate `hmatrix=true` flag. A conductor sweep also aggregates a small tiled and a large hierarchical frequency. The narrow routing experiment worth extending is a fully nonlocal thin layer in all selected systems, with the Dense residual resident in RAM and the normal memory and scratch checks intact. Desktop and execution-node batch decisions must use the same evidence.

### Windows native comparisons

Dedicated Windows Server 2025 hosted machines exposed two physical cores, four logical CPUs and 15.995 GiB RAM. Each row compares full 180-angle, two-polarization solves on the same machine. The 12,002-unknown jobs used stock Dense and the thin-strip cache candidate through Automatic, which selected tiled Compressed. Both modes used the shipped DLLs. One run per configuration.

| Thin-layer fixture | Dense seconds / peak RSS GiB | Cached tiles seconds / peak RSS GiB | Maximum relative difference, TE / TM |
|---|---:|---:|---:|
| 12,002 unknowns, original | 97.98 / 4.65 | 441.96 / 2.70 | 3.94e-15 / 1.20e-13 |
| 12,002 unknowns, reduced material contrast | 139.89 / 4.62 | 908.58 / 2.67 | 3.42e-15 / 2.36e-14 |
| 3,002 unknowns, reduced material contrast | 13.01 | 56.82 | ≤3.15e-14 |

At 3,002 unknowns, unpatched Compressed took 517.41 s and produced byte-identical fields to cached Compressed. That is a matched 9.1× speedup in this Windows case. The large cases demonstrate that the *repaired* tiled path is still 4.5–6.5× slower than in-memory Dense there, using about 2 GiB less RSS. The Windows timing candidate used Claude’s equivalent cache hit test; the final product additionally avoids allocating its row indices on a hit. The exact product branch was separately regression-tested.

## 3. Why the faster condition estimator fails

The patch allows relaxed solves of the trial right-hand sides that probe the inverse. It decides whether to refine those probes using the estimate they just produced. In a seeded search on synthetic 24×24 matrices, relaxed probes picked two innocuous columns and skipped tighter refinement. On the same stored coefficients, shipping mixed precision fell back to double and discovered the nearly dependent columns. Two fixed examples can be replayed directly with `condition_witness.py` in this directory. The reference solves the exact stored weak 2×2 block and right-hand sides at 75 decimal digits. The metric is a linear-solution error, not a scattered-field error.

| Fixed witness | Equilibrated condition from high precision | Shipping estimate, refused | Patched estimate, accepted | Peak solution error of accepted result | Relative residual |
|---|---:|---:|---:|---:|---:|
| 136 | 1.17e15 | 1.20e15 | 3.41434 | 96.78% | 9.80e-15 |
| 251 | 2.34e14 | 2.35e14 | 3.41434 | 100.00% | 3.40e-13 |

The Linux and Windows replays produced the same estimates and decisions for every witness, and both failures occurred on each of two complete solves of 181 right-hand sides. On real sector and slot fixtures with the stock default gate the two trees agreed on admission, including measured conditions just below 1e6 and just above it. In two tests with valid custom thresholds the sector acceptance flipped, in opposite directions. All 70 pre-existing tests passed on the rejected patch. Retain the shipping strict probes and double fallback. The reported 10,000-unknown mixed-LU speed benchmark was not needed to decide this change.

## 4. CPU allocation and the airfoil

The current planner divides the CPU grant by the frequency-pool size and grants that many CPUs per worker. For two jobs and three CPUs that gives one CPU each. Three 1-CPU workers are feasible on the full 1–10 GHz airfoil. On four previously completed GUI runs the process-tree samples averaged 2.90–2.97 CPUs from start through export, and three workers overlapped for 92.6–94.4% of elapsed time. The current planner replay agreed with that configuration. A shorter 9/10 GHz job admits two 1-CPU workers and leaves a remainder of one CPU.

Backend-specific stage work already exists. The cold model divides parallelizable terms nearly inversely by thread count for both backends. It is a ranking prior without a measured backend-specific scaling curve. For Claude’s two Dense pentagon jobs, the model favored serial and the measurements favored serial. For four magnetic-layer Compressed jobs on four CPUs it predicted roughly 2.4% improvement over serial compared with 31–37% in the recorded jobs. Predicting a modest speedup and predicting the best number of concurrent workers are different claims. Any scheme reallocating leftover CPU requires new RAM and scratch admission for the increased worker team.

I then completed six **fresh** 9 and 10 GHz airfoil GUI jobs, in serial / 1+1 / 2+1 / 2+1 / 1+1 / serial order, on a Linux allocation with four distinct physical cores available and three granted to the solver. Each job paid for mesh certification, both frequencies, 181 angles, both polarizations and export. The unequal-grant harness repriced the 10 GHz worker for two CPUs and checked its RAM and scratch admission before starting it. All six jobs certified P3 with hierarchical Compressed, and their 724 complex values matched bit for bit.

| CPU allocation | Complete job, seconds | First publication, seconds | Peak process-tree RSS, GiB |
|---|---:|---:|---:|
| One frequency at a time, 3 CPUs | 186.73 / 195.89 | 93.54 / 98.99 | 1.42 / 1.79 |
| Shipping pool, 1 CPU each | 108.16 / 105.46 | 96.34 / 98.61 | 2.13 / 2.03 |
| Research pool, 2 CPUs + 1 CPU | 112.38 / 103.59 | 98.82 / 98.19 | 2.23 / 2.09 |

The shipping pool completed the pair 44.2% sooner on the mean of these two runs. Adding the leftover CPU moved wall time +3.9% in one pair and −1.8% in the other. The worker really used the additional CPU, but its grant did not reproducibly shorten this job. A scheduler that used the uncalibrated costs to serialize this case would have made an inferior choice. The small sample does not support a universal allocation rule. The research branch `codex/ghost-airfoil-cpu-schedules-2026-12-02` at `24246e5` has the harness and scalar records.

## 5. When Dense or hierarchical Compressed wins on a conductor

Claude’s exact small-host observations were Dense 8.1 vs Compressed 11.2 s at ~3,000, 28.9 vs 24.8 s at 6,000 and 85.3 vs 50.6 s at 10,000. Only the 6,000 case demonstrates a measured loss from the sub-10,000 preference on that ladder (about 17% relative time). At 10,000, where the measured ratio is 1.69, Automatic already chooses Compressed. The older shipping-documentation PEC cylinder comparison favored Dense at 10,000. Neither establishes a universal threshold.

I repeated the three sizes using the archived input coordinates and 180 angles, a fresh process for each mode, on separate Linux VMs. Each Dense/Compressed pair shared its VM. The second run reversed the order of each pair but GitHub supplied a different host model. The two hosts exposed two physical and four logical CPUs. Reported entries below are **Dense / Compressed wall seconds**, measured by the same unprofiled driver. The `4` is a logical CPU budget. In the instrumented second run GHOST actually used two assembly and two BLAS threads for that grant and one of each for the single-CPU grant. The host difference prevents treating these rows as timed repeats on one workstation.

| Linux host | CPU grant | ~3,000 | 6,000 | 10,000 |
|---|---:|---:|---:|---:|
| Azure | 1 | 16.15 / 13.73 | 66.67 / 30.09 | 220.99 / 59.44 |
| AWS | 1 | 10.18 / 9.25 | 39.67 / 20.18 | 123.32 / 39.81 |
| Azure | 4 | 7.99 / 7.66 | 30.56 / 16.35 | 99.35 / 32.45 |
| AWS | 4 | 5.83 / 6.60 | 22.09 / 13.78 | 67.80 / 27.43 |

Compressed won at 6,000 and 10,000 on every comparison. At 3,000 under the larger grant the winner switched hosts. Across all 12 comparisons the worst peak-normalized field difference was 2.15e-12. The 2,999 / 6,000 / 10,000 actual unknown counts correspond to the named polygon fixtures. The separate eight-physical-core question remains open.

## 6–8. Assembly overhead, legacy pairing and native batching

- **Hierarchical assembly.** The reported 20,000-unknown case really spent 108.30 of 152.34 s inside hierarchical assembly. The source 10,000-unknown three-CPU record gives 70.17 user plus 11.67 system CPU-seconds over 50.63 s, or 1.62 CPU equivalents over the whole solve. In a fresh 10,000-unknown one-CPU instrumented case the hierarchical operator took 52.81 of 67.28 s, including 42.64 s in 1,140 assembler calls. The 3,603 far C calls accounted for 24.29 s and 28,824 native scatter calls another 1.23 s. The remainder includes planning, allocations, Python, NumPy, SciPy and BLAS. Time spent holding the Python GIL remains unmeasured. Consider a native query entry point only with exclusive profile evidence and a complete-job benchmark.
- **Legacy `auto`.** Public `automatic` already chooses a concrete backend before multiregion assembly. The two-predicate fix in PR 23 only extends optional pairing to an explicitly requested legacy `auto` factorization. A second polarization matrix costs `16 N²` bytes, credited when TM consumes it. A real 624-unknown LU/HODLR control admitted a 6,230,016-byte partner at the exact boundary and declined it one byte lower. In 13 completed comparisons the largest field change was 1.34e-14 relative to the polarization peak. Conventional disk-backed LU declined pairing. If a legacy HODLR build unexpectedly fails after admission, fallback LU can discover a disk requirement at runtime. This existed on both revisions and the live capacity check still applies. No speed gain from this change should be attributed to the ordinary GUI setting.
- **Far-kernel batch.** Recompiled Claude’s C variants with GCC 14.2, both portable and AVX2, and checked every output buffer over 160 timed calls using the captured tile. All output digests matched. In the fixed-output-buffer series portable stock took 38.92 ms vs batched 39.62 ms. AVX2 stock and batched took 39.93 and 38.34 ms. The ordering varied with builds and the margin was small. Retain the shipped kernel and platform flags.

## Integration, evidence and next work

PR 22 carries the strip change at `24bfaad`; PR 23 carries the legacy pairing change at `6c21cf3`. On integrated main `043e9c8` the full 74-test suite passed with native libraries loaded on Windows Server 2025 x64 and Ubuntu 24.04 x64. The integrated Intel and Apple Silicon macOS workflows also rebuilt the native libraries and passed all 74 tests on each architecture. Research harnesses, faulty candidate patches and field archives belong to the evidence branches.

The one routing experiment I would prioritize is a physical 32 GB Windows or Linux workstation with at least eight physical cores. Compare fully nonlocal thin layers on more than one shape, with both in-memory and disk-backed Dense, then repeat the fixed-mesh conductor ladder at actual 4- and 8-core grants. Check complete-job time, peak memory and complex fields at every angle. Log funded candidates and actual BLAS/assembly threads. Support a narrow routing change only if it wins when the residual is resident and preserves the lower-memory option when required. The current evidence gives no reason to open a new numerical backend or alter the field-quality gate. Bodies of revolution and bistatic solves were outside this study.

Reproduction commands are in `REPRODUCE.md`. The following IDs are formatted for copying.

```text
Repository                 14cole/20261028_GRIM
Source study               claude/stoic-johnson-3i6k4f at 969d6af
Independent report branch  codex/ghost-improvement-cross-examination-2026-12-02
Report                     audits/codex-2026-12-02/improvement-cross-examination/REPORT.md
Product                    main at 043e9c8
Strip reuse                PR 22, merge 58e606de
Legacy pairing             PR 23, merge 043e9c8
Windows thin-layer report  2c85b83, audits/codex-2026-12-02/windows-thin-layer/REPORT.md
Windows numerical run      46957966618
Regional worker control    3264a85, run 46961687590
Condition witness replay   46960824034
Conductor ladder           46958647433, 46960657896
Integrated Linux/Windows   46961656317
Integrated macOS           46961584225
```
