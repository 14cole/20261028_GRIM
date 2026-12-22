# G2D-0071 · Native assembly and high-contrast accuracy

**Cloud research on Linux, 22 December 2026** · [Review of Opus and Persistent](REVIEWS.md) · [Reproduce](REPRODUCE.md) · [Orchestration](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration)

**Recommendation.** Advance the two native P1 routines to desktop validation as a small, separable change. Keep the weak-row corrections in independent review. There is no production change here. The timing study isolates assembly. Its gains cannot be added to the percentage from the earlier combined candidate.

## What the airfoil took

**21m 35s was cumulative serial work on this Linux worker.** The [G2D-0068 run](https://github.com/14cole/20261028_GRIM/blob/9ea0919b046b35ccc027d9802ffd481b1a54e44c/research/g2d-0068/README.md) timed a fresh one-thread process per frequency, one successful observation per arm, 1–10 GHz by 1 GHz. Each observation used global P1, 361 azimuths, VV and HH. The machine was shared. The total excludes refused attempts. It does not measure elapsed time for one continuous desktop request.

| Measurement | Reference | Candidate |
|---|---:|---:|
| Linux 0068 sum of wall seconds | 1,295.23 | 1,137.60 |
| Linux time inside the solver | 1,283.90 | 1,125.43 |
| Linux H-matrix assembly or dense operators | 769.97 | 530.52 |
| Linux condition estimation | 126.65 | 176.75 |
| Earlier Windows PR 63, continuous sweep mean seconds | 414.80 | 402.03 |

[Recomputed per-frequency Linux times and mesh checks](results/airfoil.csv) · [Windows source at 91462597](https://github.com/14cole/20261028_GRIM/blob/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63/README.md)

On the Linux baseline the ten process boundaries and other outside-solver work account for only 11.34 s. The 157.64 s saving is 12.17% within that experiment. On the native Ryzen 7 9800X3D, 32 GiB Windows machine, the earlier four-thread compressed sweeps took 416.47 and 413.13 s on the PR 63 parent, 396.12 and 407.95 s on PR 63. These are different revisions and profiles. Linux Automatic used dense LU through 3 GHz then hierarchical compression, with a 7 GiB budget. Windows used compression throughout. [Rebuilding all meshes](results/mesh.csv) reproduced all 20 unknown counts, with and without grading. The 10 GHz counts are 28,466 and 28,402 respectively. The evidence does not identify a single cause of the host difference. Persistent has the matched continuous test in [G2D-0070](https://github.com/14cole/20261028_GRIM/blob/ghost-2d/orchestration/orchestration/assignments/G2D-0070-v001.json).

## Isolating the native routines

[All timings](results/clocks.csv) · [Paired medians](results/paired.csv) · [Native checks](results/kernels.json) · [Integrated results](results/installed.csv)

The timed arms were main [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4) and the same code with only the two G2D-0061 native routines enabled. These compute radial moments on eligible touching linear elements and the 16-point tensor rule for eligible separated near pairs. They preserve the graded acute, out-of-range and higher-order paths. There is no proxy construction, fit policy, fallback, scheduling or factorization change in this comparison.

On a shared Xeon Platinum 8573C host with four CPU slots, each run used one pinned CPU, one BLAS thread, 2 GiB admission, P1, 361 monostatic azimuths and both polarizations. Two timing lanes shared the machine with the audit lanes. Three pairs per case and policy, alternating order, 192 new processes in the main comparison. Each percentage below takes a median per arm within each case, then the median percentage across cases. Assembly is the outer H-matrix assembly timer where available, otherwise the operators timer. Timers can be nested.

| Policy on the 16 cases | Faster elapsed pairs | Median elapsed | Median assembly | Median peak RSS | Sum of case median times |
|---|---:|---:|---:|---:|---:|
| Automatic, selected dense here | 47/48 | −15.59% | −35.09% | −0.10% | 93.96 → 79.44 s |
| Forced compression | 44/48 | −13.79% | −22.75% | −0.15% | 146.35 → 126.57 s |

Two shapes in each family cover PEC, impedance, sheets, dielectrics, coatings, nested regions, multiple objects and sheet/body junctions. All Automatic case medians improved. Compressed strips regressed 1.44% elapsed even though assembly improved 9.91%. Peak RSS ranged from −1.84% to +1.22% across both panels. Small deltas are unresolved at three repeats. These relatively small cases do not establish the saving on a large compressed or multi-worker sweep.

[Private loader](stage_native.py) stages a separate copy with fixed local paths and hashes of the two Linux builds. It keeps the Python implementation for unavailable kernels, status failures and nonfinite output. It adds no user settings. Direct coefficient tests exercised real, complex and out-of-range arguments, both normals and S/K choices. Worst discrepancy was 1.05e−14 across 60 serial probes, with matching results from 480 threaded evaluations. The installed-copy checks are numerical comparisons. They are not used as primary performance samples. Windows packaging, integrity of build inputs and deployment remain separate work.

## Accuracy and adverse routes

[All-row audits](results/audits.csv) · [Pinned reference rows](results/baseline.csv) · [Source hashes](results/identity.json)

For each ordinary compressed case, the audit collected all unknowns, excitation digests and mesh identities. A fresh dense LU on that identical mesh supplied the full operator for both backward errors and the far-field comparison. All 34 reference digests and mesh fingerprints matched G2D-0068. The main counts below are from those pinned records. The other two sets were executed here. The 34 cases include 12 transfers and six material controls beyond the timing panel, P1–P3 and 768–4,172 unknowns. Each row covers 24,548 columns. The miss counts overlap.

| Arm | Physical above 1e−12 | Equilibrated above 1e−12 | Complex above 1e−10 of channel peak | Worst complex |
|---|---:|---:|---:|---:|
| Main | 0 | 4,490 | 1,391 | 4.25e−9 |
| Native alone | 0 | 4,490 | 1,392 | 4.25e−9 |
| 0068 plus broader row protection and tile checks, repair | 0 | 0 | 0 | 7.08e−11 |

The extra native-only field miss was on the pebbles case, three to four columns. This trade-off precludes claiming that native integration alone fixes the compressed solver. The worst ordinary repair physical and equilibrated residuals were 6.89e−14 and 6.56e−13. Most of the gain versus main already existed in 0068. This study targeted its exceptions.

- **Mixed PEC.** [build.py](build.py) counts transmitting interfaces even alongside a conducting core. Weak-row protection is available without a nested plan. On pecnear the field discrepancy fell from 2.43e−10 to 1.24e−11 and the equilibrated error from 5.62e−11 to 1.61e−13. Median elapsed rose 1.11%, peak RSS 1.80%.
- **Tiled fallback.** The repair arm checks each row against its original tile before discarding the exact data and retains an exact tile on failure. It extends retained-system equilibration to the affected transmission systems. On skew400 this cut the equilibrated error to 3.85e−13 but left a 2.76e−10 field error. The guard arm requests one earlier correction above 1e−15 in those systems and preserves all release limits. Nine forced tiled runs cleared all three targets, worst field 3.41e−13. On skew400 and extreme, respectively, median elapsed changed −5.53% and −0.52%, RSS +2.89% and +7.08%, retained storage +11.64% and +10.11%. This can approach full storage. The prototype reuses sheet diagnostics for correction and needs distinct transmission labels before product use.
- **Projection enabled.** Keep the projection comparison active. Broader row protection by itself failed on the extreme cylinder. [focus.py](focus.py) tests paired sampling and a smaller recompression allowance when all targets are protected and the nested plan is unavailable. The intermediate stable arm still missed the field target in 202 columns across 11 challenge runs while both residual checks passed. The refined arm additionally uses one tenth of the fit tolerance for that branch only. All 14 projection runs passed, including three fit seeds on each of four cases and two additional controls. Worst field 1.48e−11, worst equilibrated residual 3.50e−13. Two ordinary overlap checks also passed. At seed 2 the P2 case used 235 vs 149 MiB of operator storage, with rank 115 vs 54 relative to the intermediate arm. In three alternating timing pairs per shape against 0068, refined cost **15.47% more time and 14.27% more peak RSS** on pecnear, and **10.29% more time and 0.67% more peak RSS** on skew400. The comparator missed the field limit on both. These costs buy accuracy on this exceptional path. Do not enable this fit everywhere.
- **Scope.** These are incremental research arms. The 34-case row represents repair. It is not a full rerun of every variant and seed combination. The stricter fit is exercised on the non-nested route, and early correction changes tiled solves. [Additional compressed airfoil checks](results/airfoil_spots.csv) at 1 and 3 GHz both passed against saved dense arrays authenticated by the 0068 numerical digests. Those checks use one timing each and cannot quantify a sweep speedup.

## Separating performance from accuracy

The 16-case panel timed 1,331–2,127 unknowns. The solution and stage files use these labels. There were 228 fresh timed processes including adverse paths. The numerical diagnostics used separate runs.

| Files | Interpretation |
|---|---|
| automatic, compressed | stock against native, 16 matched geometries per policy |
| paired_mixed, paired_tile, paired_proj | shared (0068) against guard, including a diagnostic projection case |
| projection_cost | shared against narrow, an alias of refined for this runner |
| confirm, proj0, proj1, margin0, margin1 | Projection kept on. Seed variation includes both fit and validation choices |
| overlap | Additional tests on the smallest cylinder and P1 airfoil |

The broad test supports native near assembly as the efficiency priority. It provides no reason to trade general runtime for lower storage or to make a tighter tolerance universal. Keep exception handling and timing baselines separate. On a memory-constrained machine measure the number of frequency workers and total elapsed time together before permitting higher peak allocations.

## Physical and operational evidence

[Series convergence](results/convergence.csv) · [Reciprocity and energy](results/physics.csv) · [Nulls](results/nulls.csv) · [Resources](results/resources.csv) · [Failure probes](results/pressure.json) · [Suites](results/suite.csv)

The concentric material series uses a 0.100 m outer radius and 0.045 m inner radius with shell permittivity 3.4−0.08i and core 100. The maximum channel discrepancy drops from 1.33e−3 to 3.36e−4 to 8.45e−5 for 192, 384 and 768 sides. This is consistent with second-order geometry convergence. Discretization dominates the solver discrepancy.

Eight bistatic cases compared 24 incident directions, 360 observation angles and both polarizations to dense LU. Worst complex difference was 1.36e−11 for native alone and 5.58e−13 for guard. The maximum changes in reciprocity defect and scattering-to-extinction extrema were 3.32e−12 and 5.18e−12 for native, 1.18e−13 and 9.65e−14 for guard. These are changes against dense, not absolute conservation errors. Absorption is expected in lossy media.

On four targeted null fixtures, each arm covers 15,176 complex comparisons, including 603 below −80 dB. Above that floor the worst magnitude and phase deviations were 1.16e−7 dB and 2.13e−6 degrees for native, 4.80e−9 dB and 2.96e−8 degrees for guard. The worst absolute errors below the floor were 3.76e−12 and 6.43e−14 of peak. The 0.00001 dB and 0.00001 degree proposal remains a diagnostic. No angle is certified against physical truth by matching a fixed mesh.

A 0.01 GiB admission probe stopped before assembly. An injected retained-storage refusal recovered on tiles within 1.01e−13 of dense at four angles. Cancellation propagated. Synthetic checks included rejection of a bad correction and nonfinite inputs. These probes do not demonstrate recovery from OS memory exhaustion. No new forecast, default or selection rule is authorized by this study.

## Verification and next decision

Each of four Linux suites passed 188 tests, covering main, the native research hooks, the private integrated build and the guard combination. All 16 integrated compressed cases reproduced the corresponding native fields bit for bit. With both new libraries absent the dielectric and sheet/body controls reproduced stock fields exactly. The suite durations are diagnostics and include different system loads.

Keep product settings and forecasts unchanged. The next decision depends on the recorded desktop request profile, Windows native comparisons and the independent [condition-estimation study](https://github.com/14cole/20261028_GRIM/blob/ghost-2d/orchestration/orchestration/assignments/G2D-0069-v001.json). Before product integration, independently review the exceptional fallback and memory margin at larger sizes. The field comparison remains strict. No arithmetic savings are inferred from loosening that target.
