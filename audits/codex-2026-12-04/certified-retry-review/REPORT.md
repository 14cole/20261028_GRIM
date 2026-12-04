# GHOST certified Automatic recovery review

**Decision. Prioritize retrying the existing Dense solver on the same stalled mesh when a fresh resource check admits it. Keep the 30-degree Compressed regrouping experimental.** The Dense policy recovered three complete certified case/grant combinations that stock lost: a 6 GiB pentagon in our Linux container and two 5.25 GiB strips on hosted Linux. On every rescue, Dense used the original mesh family and passed the existing quality and mesh-convergence checks. These trials do not establish a speedup for jobs that already succeed.

Claude's archived Linux recovery is real. I reproduced the preceding stock failure on the same geometry and product revision. The regrouped retry on my Linux host reached the same cubic system and stalled a second time. The separate remaining-Dense candidate solved that case without enlarging the mesh or changing its ordering.

| Four-thread Linux, pentagon, 6 GiB | End-to-end outcome | Whole-job wall | Peak process-tree RSS |
|---|---|---:|---:|
| Shipping Automatic | Refused on the finer 20,079-unknown cubic mesh | 893 s | 4.52 GiB |
| Claude's per-mesh Compressed regrouping | Same refusal after one regroup on that mesh | 1,415 s | 4.70 GiB |
| Reprice the earlier mesh and retry Dense | **Certified on the original 14,568-unknown cubic mesh** | **700 s** | **4.89 GiB** |

For the remaining-Dense candidate, both original P2 and P3 Compressed attempts stalled. A fresh plan admitted P2 Dense in RAM (3.663 GiB estimated) and P3 Dense with the residual on disk (4.893 GiB estimated). Published TE/TM differences from the funded Dense-on-that-mesh fields were 8.00e-17 / 9.78e-17 across all 180 angles. The maximum reported linear residual was 9.94e-16. The shipping mesh test passed at 0.15649 dB and 6.518e-4 normalized complex difference. The recovered earlier mesh and Claude's recovered finer mesh passed the same shipping policy with different measured mesh changes. They should not be compared as identical discretizations.

## Fresh Linux and Windows observations

I checked 237 product Python and native-library blobs in the local Linux export against the git tree for 5d39208. The solver, inputs and overlays were pinned. There are two independent concepts of agreement here. Field differences compare linear algebra on one mesh. The shipping mesh check compares two discretizations and has its own acceptance thresholds.

**Four-thread Linux, 6 GiB pentagon.** Stock reproduced Claude's failure, taking 892.5 s with peak process-tree RSS of 4.52 GiB. On the initial mesh P2 Compressed stalled. After conservative restart, P2 reached Dense, then final P3 Compressed stalled; Dense was estimated at 7.74 GiB. The exact per-mesh overlay also failed, after 1,415.4 s and 4.70 GiB. It recorded one alternate ordering on the same 20,079-unknown cubic mesh, then stopped at the same finite GMRES condition-probe error. The log never reached the second polarization of the regrouped cubic solve. This was a numerical stop, not a RAM or scratch refusal. The research runner stored no solver objects. The local Linux environment used Python 3.12.14, NumPy 2.3.5 and SciPy 1.17.0. Claude used a different host, Python, NumPy and SciPy. These differences do not isolate the cause of the divergent numerical outcome. Timings are single runs; brief separate planner/assembly probes overlapped part of the regrouped job. No full solvers overlapped in this local comparison.

**Native Windows, requested 6 GiB pair.** On a hosted Windows VM with 2 physical / 4 logical CPUs, 16 GiB of RAM and all three GHOST native DLLs loaded, both stock and overlay certified the pentagon on the original cubic mesh, 4,856 panels / 14,568 unknowns. They took the same P2 and P3 Compressed-then-Dense attempts and produced bit-identical fields. Stock took 782.7 s / 3.69 GiB and the overlay took 780.4 s / 3.68 GiB. The independent score against the matching Linux Dense fields was 2.79e-14 TE / 2.80e-14 TM. The healthy chevron control also certified with identical fields and no extra attempt: 332.6 and 339.7 s. The initial Windows pentagon workflow's release assertion expected the finer Linux mesh. The workflow consequently recorded a failed check even though both solver runs passed. The archived same-mesh rescore establishes the stock-success outcome. The 6 GiB Windows data do not establish that the alternate ordering can recover a Windows stall.

**Why the same numeric grant takes different paths.** On the 382 GHz strip, the 4-thread local vs 2-thread hosted difference in cubic Dense forecast was exactly 663,314,944 bytes. This is two assembly workspaces of 284² pairs at 4,112 bytes per pair. With four threads, the stock quote was 4.8873 GiB; with two it was 4.2696 GiB. The latter is below the 4.80 GiB preferred threshold at a 6 GiB grant. The hosted runs at 5.25 GiB were predeclared after observing that difference, before seeing a 5.25 GiB end-to-end result. That variant tests the gap between the 4.20 GiB preferred threshold and the full 5.25 GiB grant. It is separate from the original 6 GiB comparison.

**Conservative tile pricing.** A local diagnostic on the actual cubic PEC strip reached the first regional quadrature traversal separately in TE and TM. The forecast used a 284-by-284 tile while the constrained disk-backed plan selected a 128-by-128 tile. Retaining the smaller tile and every other charge reduced the estimated strip peak from 4.8873 to 4.1932 GiB; factor and solve then set the peak. The pentagon calculation was 4.8925 to 4.1989 GiB. These are corrected workspace estimates for the pinned plan, not end-to-end RAM savings. A separate planner witness showed that discounting first can make the planner give up the small tile, switch back to an in-memory residual and allow an extra partner matrix. Any future change has to keep the tile, disk and partner decisions it priced and handle explicit overrides. See dense/TILE_ACCOUNTING.md.

## Remaining-Dense experiment on hosted Linux

Each geometry ran in a separate Ubuntu VM. For the 6 GiB study, each candidate run, stock run and funded Dense reference started in a fresh process. A non-retaining hook captured hashes of the panel/node coordinates, primitive keys and connectivity. The separate 5.25 GiB challenge used the same fixtures; where the hashes matched, the previously measured 13 GiB Dense arrays supplied the reference. No lower-budget search was made.

| Grant and geometry | Stock Automatic | Reprice Dense after stall | Peak candidate RSS | Worst error vs matched Dense |
|---|---|---|---:|---:|
| 6 GiB pentagon | Certified | Certified, new retry unused | 5.15 GiB | 9.43e-15 |
| 6 GiB untilted strip | Certified | Certified, new retry unused | 4.84 GiB | 3.66e-15 |
| 6 GiB tilted strip | Certified | Certified, new retry unused | 4.89 GiB | 2.99e-15 |
| 5.25 GiB pentagon | Certified, 505 s | Certified, 510 s, new retry unused | 4.87 GiB | 9.40e-15 |
| 5.25 GiB untilted strip | Refused, 535 s | **Certified, 354 s**; new retry on P3 | 4.77 GiB | 3.66e-15 |
| 5.25 GiB tilted strip | Refused, 352 s | **Certified, 357 s**; new retry on P2 and P3 | 4.78 GiB | 8.28e-15 |

At 6 GiB the stock and candidate fields were bit-identical on all three bodies. At 5.25 GiB, the two rescued strips finished on the earlier 4,852-panel cubic mesh, with the same mesh fingerprint as funded Dense. Every number compares both polarizations and all 180 angles. The tilted strip got a result at roughly the same cost as the old refusal; the untilted strip avoided a costly restart. These are single runs. A general timing advantage has not been established.

**Why the hosted pentagon was already served at 5.25 GiB.** Both alternatives exceeded its 4.20 GiB preferred allowance on that host: Dense was 4.275 GiB and Compressed 4.450 GiB. Since both were inside the hard grant, stock ranked both and retained Dense as a fallback. For the strips, Compressed was inside the preferred allowance; Dense was excluded. Thus changing a RAM grant does not monotonically turn this particular retry on. The other candidate's forecast is part of the decision.

## Evidence already in Claude's study

I rescored the stored arrays at b25a308 directly. Each publication contains 180 complex values in each polarization. On the recovered 500 GHz PEC pentagon, the per-mesh retry and the earlier whole-request retry produced bit-identical fields. Both finished on 6,693 cubic panels (20,079 unknowns). Compared with the funded Dense reference on this mesh, maximum peak-normalized differences were **9.26e-13 TE** and **1.36e-12 TM**. The shipping quadratic-to-cubic mesh check separately recorded 0.01906 dB and 1.01472e-4 complex difference. Its acceptance under the shipped criteria is not an independent guarantee of the physical field error. The funded 13 GiB Automatic comparison finished on 4,856 cubic panels and is a different field reference.

Claude's externally timed 6 GiB stock run failed after 718.6 s. The per-mesh rescue took 1,236.6 s and the request-level rescue 2,151.2 s. The failed strip retries added 83.7 and 150.2 s. Two successful controls had matching attempts and bit-identical fields. The 13 GiB pentagon took 591.6 s measured externally (the report's 588 s is its internal timer). These single wall times cannot resolve small speed differences.

**Baseline correction.** Claude's PLAN.md at b25a308 discloses that the earlier compression-tolerance and regroup-recovery studies used the product tree from 95f8719, 77 commits behind 5d39208. Their numerical outcomes that were independently reproduced on 5d39208 remain valid there. Attribute the old studies' timings, RAM and backend selections to 95f8719. The earlier fixed-mesh 6 GiB failure is withdrawn. This review concerns the new *certified* 6 GiB failure on an exact 5d39208 archive.

## Why the two Dense estimates differ

The initial request prices both quadratic and cubic meshes. The controller reuses that common list of admitted backends for its first two candidates. Failure diagnostics instead estimate just the failed mesh. The 20% headroom applied when another option fits also matters. I independently ran the existing planner for the exact 500 GHz mesh and both degrees on Linux.

| Mesh | Unknowns | Estimated Dense peak at a 6 GiB grant | Current per-mesh decision |
|---|---:|---:|---|
| Initial quadratic | 9,712 | 3.663 GiB, RAM | Fresh per-mesh selection would admit Dense. The inherited request selected only Compressed. |
| Initial cubic | 14,568 | 4.893 GiB, disk-backed residual | Exceeds the 4.800 GiB preferred allowance while Compressed is viable. Fits the full grant if the failed Compressed candidate is removed. |
| Finer quadratic | 13,386 | 3.861 GiB, disk-backed residual | Dense admitted as an alternate. |
| Finer cubic | 20,079 | 7.741 GiB | Dense outside even the full grant. |

Neither the mesh advisory nor a residual file on disk grants a Dense allocation. The separate research candidate recomputes the current mesh, retains the live memory limit, removes the numerically failed Compressed candidate, and applies the existing ranking to the remaining Dense plan. The solver still checks scratch space, current memory, numerical quality and mesh certification. It only experiments on the single-frequency Automatic desktop path and excludes a bound batch-worker plan. The candidate changes no initial selection. This distinction permits a test of the earlier mesh without committing the product to a new backend or a looser solve tolerance.

## Limits of the regroup overlay

The recorded recovery validates a useful capability, but the supplied overlay differs from its plan in several user-visible ways.

- The allowance resets on each candidate degree and each refinement. An injected finite stall triggered P2 stock/regroup and then P3 stock/regroup in one certified request. A single shared retry allowance would retain the observed pentagon recovery. The original plan said once per request.
- It retries on the legacy cost-based adaptive backend policy as well as Automatic. The explicit Compressed case is a separate mode. Any integration should gate on the user's intended policy and keep the order local to the failed numerical build.
- The changed ordering and original failure are fully visible in the research runner's separate journal. Normal product diagnostics, especially a terminal failure, do not preserve both attempts with their order. The product would need to record the mesh, degree, original failure, alternate ordering and outcome in the run record.
- A real controller test with synthetic fields showed that stock can certify after an eligible stall by restarting on a finer mesh. On that constructed schedule stock took three solves and the overlay took four to reach the same certification. The absence of an extra attempt on two successful physical fixtures is a measured observation. It cannot establish a guarantee for all eventually successful jobs. A last-chance retry on a terminal eligible mesh would avoid this particular extra attempt.
- The overlay monkeypatches a process-wide ordering function. A supported implementation would pass the changed partition order explicitly to tree building, use it consistently for resource forecasting, factor rebuilds and cache keys, and preserve physical geometry and all existing gates. Neither a conditioning rejection, cancellation, loss of a worker, nor an out-of-memory error qualifies as the measured finite GMRES condition-probe stall.

## Windows pressure challenge and integration decision

At the predeclared 5.25 GiB grant, three separate native Windows VMs ran the pentagon with stock, regroup and remaining-Dense policies. Every run passed the quality gate and certified on the original 4,856-panel cubic mesh. The three published arrays were bit-identical, and neither experimental recovery fired. Elapsed wall times were 919 s stock, 921 s regroup, and 895 s remaining-Dense. Peak process-tree RSS was 3.68 GiB in all three. This validates ordinary Windows behavior at both grants. Neither Windows comparison exercised the numerical branch that would publish after a previously unavailable recovery. The Windows hosts were virtual machines, not a physical 32 GB workstation.

**Product direction.** Keep the standard ordering and the release branch as they are for this review. Advance accurate per-mesh Dense admission ahead of the 30-degree alternative. Recompute the actual mesh in the original execution ledger, preserve all live RAM and scratch checks, and distinguish the preferred margin from the hard grant. Compare against the smaller, targeted correction that binds the tile forecast to the tile actually reserved, including residual storage and partner eligibility. Both fixes should retain the user's explicit backend choice. HPC schedules, pooled worker bookings, cancellation, diagnostics through a reopened run, and explicit storage or tile overrides require release tests. The trial Dense reranker was deliberately scoped to a single desktop frequency.

If a meaningful set of certified jobs still fails when even a correctly priced Dense solve is outside the grant, there is a narrower place for regrouping: one attempt on the relevant mesh, with an allowance shared across refinements/restarts, after the ordinary recovery options would otherwise terminate. Require an independent real triggered Windows result and test the eventual-success case before enabling it. The evidence does not justify general reordering, angle tuning, a tolerance change, a new user setting or a different mathematical backend.

## Provenance and reproduction

Product main: 5d39208da8635c4390de291b92991aed0ff39937. Claude: b25a308068135c79c6cefb19c9472f11920cb38e. All changes used for these studies were confined to research exports or evidence branches. The production files on main were not edited. The attached archive includes all fields used in the comparisons, including the funded reference fields, solver decisions and refusal records, timing and process-tree RSS, numerical and controller witnesses, native workflow drivers, and SHA-256 checksums. See REPRODUCE.md. No full release suite, physical 32 GB workstation or multi-node test was run.

- Native Windows, requested 6 GiB pair and healthy control. [Actions run 47370388122](https://github.com/14cole/20261028_GRIM/actions/runs/47370388122)
- Native Windows, predeclared 5.25 GiB challenge. [Actions run 47376011993](https://github.com/14cole/20261028_GRIM/actions/runs/47376011993)
- Independent hosted Linux, three paired 6 GiB controls and funded reference fields. [Actions run 47370552760](https://github.com/14cole/20261028_GRIM/actions/runs/47370552760)
- Independent hosted Linux, predeclared 5.25 GiB challenge. [Actions run 47374140114](https://github.com/14cole/20261028_GRIM/actions/runs/47374140114)
