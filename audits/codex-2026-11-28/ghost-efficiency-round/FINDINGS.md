# GHOST efficiency after the November 28 merges

GHOST now shares row memberships when several requests use the same dielectric region. This reduces the memory held by the plan. The effect on peak solver-process RAM depends on the geometry. Claude measured median savings of 0.25–1.13% in the three comparisons with disjoint observed ranges. Four comparisons overlapped. The earlier 4.85% saving applies to one 32-region fixture. The change was merged in PR #6. The narrow Local mesh experiment and native 32 GB Windows Dense qualification retain their separate status. [Integration and independent measurements](REGIONAL_REVIEW.md)

| Item | Location |
|---|---|
| Baseline | `main` at `38ce928f01784518ab2a569e850af3cd58613956` |
| Reviewed regional RAM change, merged in PR #6 | `codex/ghost-regional-membership-ram-2026-11-28` at `e65851369080952987c35f501e90a85dbb955b0d` |
| Merge commit on main | `c11417f7d6b4afe548e8125b29828884b81ab5b1` |
| Evidence only | `codex/ghost-efficiency-round-2026-11-28`, adjacent `EVIDENCE.zip` |
| Local, assembly and Windows experiments | Source patches, drivers, fixtures, per-process measurements and numerical outputs in the archive |

## Where Compressed spends time

These are fresh one-thread Linux measurements. Each job evaluated both polarizations at every requested **incident** direction. The repository airfoil used its original geometry in inches, 15 GHz, Standard adaptive mesh certification, recovery and final GRIM export. Its two certification meshes produced systems of 11,394 and 17,086 unknowns. The second fixture used two off-center PEC ellipses with different lossy dielectric shells, an overall extent of 0.564 × 0.264 m, 10 GHz, and a specified linear mesh of 2,784 panels and 4,416 unknowns per polarization. It used the public solve entry point with its discrete quality gate.

| Profiled workload | Monostatic angles | Complete elapsed time (s) | Compressed assembly (s) | Factorization (s) | Process peak (GiB) |
|---|---:|---:|---:|---:|---:|
| Airfoil | 180 | 261.6 | 172.7 | 23.0 | 1.57 |
| Airfoil | 360 | 343.4 | 221.0 | 24.5 | 1.73 |
| Two layered bodies | 180 | 35.9 | 26.6 | 3.7 | 0.56 |
| Two layered bodies | 360 | 47.1 | 28.7 | 5.4 | 0.60 |

The airfoil's hierarchical build issued exactly the same query counts on both grids: 192 near-block requests, six for scaling, and 2,954 in far-block construction across the two certified meshes. Each grid solved both polarizations. Additional angles expand the right-hand sides. They do not multiply the number of assembly queries. Nested phase clocks measure different levels of the same work. The 360-angle airfoil profile collected more counters; on this shared, quota-limited host the table cannot establish a wall-time multiplier for doubling the angles.

The layered 180-angle run spent 23.9 seconds fetching coefficients, including 13.5 seconds in far integration. On the 360-angle airfoil the far-block phase took 131.2 seconds. Preparing regional destinations took 52.2 seconds there, including 33.5 seconds constructing combined-field routes. Computing the requested coefficients took 50.6 seconds there. These two models point to different opportunities within assembly.

The fresh half-circle airfoil matched the archived signed-grid Codex result exactly across all 360 complex samples. The fresh full-circle run agreed with Claude's separate-host 180-direction reference within 7.60 × 10⁻¹³ of the reference channel peak. The fresh half- and full-circle results agreed within 3.03 × 10⁻¹⁴ on their common directions after accounting for angle wrapping. On the layered fixture a complete same-mesh Dense solve independently checked all 360 requested directions and both polarizations. The largest Dense/Compressed difference was 3.77 × 10⁻¹¹ of peak. The archive retains the numerical fields, residuals and angular axes for inspection.

## Which assembly changes helped complete solves?

| Experimental change | Measured outcome | Decision |
|---|---|---|
| Reuse immutable near-element data | A single clean 15 GHz airfoil pair on CPU 1 went from 262.04 to 235.74 s elapsed and 246.69 to 232.77 s process CPU. Peak RSS rose by 2.32 MiB. The layered near-data trial had overlapping repeated wall times, a 0.33 s difference in median CPU on a 42 s solve and essentially flat peak RSS. A separate main airfoil run accumulated only about 230 CPU s. | Numerically equivalent on all tested cases. The airfoil pair is encouraging, but job-to-job variability and the second geometry do not establish a general gain. Keep as an experiment. |
| Prepare combined regional routes once per active oracle | At 3 GHz the two main repetitions spent 3.64–3.69 CPU s preparing routes versus about 2.70 s on the trial. In the matched traced 15 GHz pair the far-list preparation stage fell from 42.32 to 25.88 s wall, but whole-process sampled CPU was 229.59 versus 230.19 s. On CPU 2 an uninstrumented candidate-first pair reversed the apparent gain. Main took 212.33 s wall / 210.48 s CPU and the trial took 226.85 s wall / 224.12 s CPU. On the independent 360-angle layered pair, main → candidate was 41.40 → 41.10 s wall, 41.16 → 40.63 s CPU and 0.6033 → 0.6048 GiB RSS. | The candidate saves work in a real phase. The full-job result does not repeat across order or geometry. Stop this prototype and keep it off main. |
| Change evaluation order across four independent native interpolation channels | Every tested kernel value and full solve field matched, but four of six isolated cases slowed. The 3 GHz solve used 40.60 CPU s on main and 41.74 s on the trial. The baseline library built byte-identically to the distributed Linux library. | Stop this trial. Keep the shipped native libraries. |
| Delay and share source-node lookup for partial-coating endpoint corrections | Six 3 GHz airfoil jobs and 18 direct P1–P3 endpoint tests preserved the numerical output. Median CPU at 180 angles increased from 38.12 to 39.67 s; the 360-angle pair took 40.65 and 41.36 s. | Stop this trial. |

The route trial's 8 MiB allowance covers retained array data **per eligible polarization**. It excludes Python object overhead, temporary construction arrays and worker replicas. The measured paired fine airfoil layout retained 3.60 MiB total and the full layered case retained 1.78 MiB. A separate spawned worker reproduced ten tile digests exactly, including reciprocal tiles, and preserved read-only arrays. The timed prototype propagated an allocation failure when building the optional tables. An independently tested follow-up catches allocation failure only while creating the optional tables. It falls back when one or both polarizations cannot allocate and matches all ten reference worker tiles; failures in mandatory solver work still propagate. The follow-up is archived separately from the exact timed source. These tests do not justify raising a solve limit.

## One RAM change for many-region solves

The candidate changes one planning function. Requests for a source in the same physical medium can share an immutable set of destination rows. If two different media share a wavenumber, the function unions only the memberships required by the individual request. It uses no disk cache or history from earlier solves.

| Measured quantity | Merged main | Trial |
|---|---:|---:|
| Complete Compressed job, peak RSS in order main → trial | 430.14 MiB | 408.39 MiB |
| Complete Compressed job, peak RSS in order trial → main | 428.49 MiB | 408.57 MiB |
| Unique membership storage in a plan on that job | 10.23 MiB | 0.19 MiB |
| Separate 65,536-unknown plan, peak traced allocation during layout and planning | 215.04 MiB | 25.44 MiB |

The complete job used 32 disjoint lossy dielectric interfaces, 3,072 unknowns per polarization and 180 monostatic angles. On this fixture the median reduction in solver-process peak RSS was 20.83 MiB (4.85%). Since the original study, a second host and different geometries showed smaller or unresolved differences. The release carries no general percentage claim for peak RAM. All 18 numeric columns, including angle-by-angle residuals, matched byte for byte. Small mixed-material Dense and Compressed controls showed essentially flat process memory. The larger 65,536-unknown measurement ended before assembly. Existing admission limits should stay in place.

A separate review derived memberships independently for 30 TE/TM requests. The case included equal wavenumbers, partially overlapping memberships and weighted conductors. The production tile worker executed in a separate spawned process. All ten returned coefficient matrices matched across revisions. A separate Standard-certified test of the published candidate on the 15 GHz airfoil reached 17,086 unknowns and 360 incident angles. All 24 saved numerical arrays matched merged main byte for byte, including the 720 complex samples and stored residuals. The maximum stored residual was 2.49 × 10⁻¹⁴. Different instrumentation and process affinity make the airfoil comparison a field-regression check only.

## Local mesh sizing can save a solve when geometry qualifies

The prototype lets the existing Local sizing rule treat several names on one smooth, closed convex PEC contour as a single physical contour. The actual elements and material assignments in the input remain available to the solver. The trial skips ineligible boundaries, including nearby surfaces, sharp corners, impedance transitions and narrow or nonconvex outlines.

On one separated smooth PEC/dielectric fixture, the real Standard-certified solve dropped from 596 to 408 accepted panels and from 812 to 624 unknowns. In three alternating complete 180-angle runs per arm, median elapsed time fell from **4.63 to 3.16 seconds**, and median process peak from 129.51 to 119.85 MiB. The largest field error against a denser reference changed from 2.71 × 10⁻⁵ to 2.80 × 10⁻⁵ of peak. Unlike assembly-only changes, remeshing changes the answer slightly. Both public certification and the refined-grid comparison matter.

On a second asymmetric smooth contour the fixed-mesh experiment dropped from 394 to 284 panels and stayed within 7.66 × 10⁻⁵ of the reference. Across seven fixtures, independently refined P2 Dense and Compressed references agreed within 5.31 × 10⁻⁶ of peak. Close-gap, coated, sharp-corner, narrow-body and material-transition controls retained identical panels and output columns. The prototype's first certification run exposed an empty optional geometry property that prevented an eligible fine mesh from being recognized. The corrected prototype and both sets of observations are archived.

The distributed airfoil has only one Type 2 segment. On its existing Local mesh at both 5 and 15 GHz, all 19 segment wavelengths and the ordered panel endpoints matched. No airfoil benefit can be claimed from this option. Pursue the restricted Local change only if split smooth PEC contours occur in the geometries being distributed. Keep the current default.

## Dense under Windows memory pressure

The environment available for this work was Linux with a 16 GiB cgroup and a four-core CPU quota. There was no native 32 GB Windows target. The previous 23,936-unknown Linux result with large disk-read reductions is the reason to test Windows. It cannot establish Windows working-set behavior.

The updated runner checks the exact merged sources and compares three arms. It compares main, the prototype that asks Windows which matrix pages are resident, and the guarded implementation that grants zero new page credit on Windows. Six small Linux 180/360-angle runs verified the harness, axes, fields, per-angle residuals and candidate dispatch. The largest residual was 1.75 × 10⁻¹³. The Windows working-set Valid bit alone does not establish private backing. The native comparison must measure job admission, both memory budgets, batch widths, private commit, reads from the physical disk and complete complex fields under ordinary conditions and under pressure. Detailed commands are in `windows/README.md` inside the archive. Keep shipped Dense policy in place pending that test.

## Evidence and scope

All 528 tracked files of the tested main export matched GitHub blob hashes. Numerical experiments used isolated worktrees or per-process instrumentation. The implementation candidate contains the one regional membership change and no audit artifacts. The evidence branch contains research artifacts. Machine timings include varying CPU contention. Matched CPU comparisons, repeated run orders, full numerical fields and checks of intermediate stages are reported where available. Whole-process high-water RSS, allocations in one build phase and bytes actually read from disk answer different questions.

The experiments address fresh solves at a single frequency per job. They do not establish a capacity ceiling for an arbitrary 20-foot model on 32 GB, validate Windows, or benchmark all large multi-frequency schedules. The current results support retaining Dense and Compressed. A further FMM or storage-format investigation would be justified by a repeatable workload that cannot be served by the existing backends.

The replay bundle contains 335 files plus its integrity manifest. All eleven numerical comparison summaries reproduced from a fresh extraction. Archive SHA-256 is `06fb6820a6e42a51825e23c4bc62c556f5ab6932bb062c28a873366a776a5441`.
