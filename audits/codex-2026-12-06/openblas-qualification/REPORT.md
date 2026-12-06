# Does OpenBLAS 0.3.34 fix the GHOST Dense crash?

**Release decision: hold the dependency change.** The candidate terminated with SIGSEGV during the first 23,319-by-23,319 complex LU in both the original certified request on an Intel Xeon using Haswell dispatch and a same-mesh public survey on a native AMD EPYC 9V74 using SkylakeX dispatch. A working alternative must complete this case as well as the original Haswell-dispatch case. The wheel candidate produced no field on those target runs. A separate managed Linux build completed both large factorizations on a native AMD EPYC 7763. Identical OpenBLAS release numbers do not identify the numerical library binaries that ran. The project installer and product files were unchanged during the study.

## Experiment

The product tree is main at `b541b71`. The study kept SciPy 1.17.1 and NumPy 2.4.6, the 5.65 m asymmetric channel in meters, 15 GHz, and 180 monostatic angles per polarization. For the LP64 wheel experiment we replaced SciPy's private provider in an isolated copy. We resolved the complex LU symbol against the loaded SciPy LAPACK module, mapped the symbol's address back to its library, verified the binary hash and recorded its runtime kernel and thread count inside each LU call. NumPy's provider was recorded independently. The original stock crash and funded fields are Claude's archived measurements; this study did not rerun the large workload on the old failing library.

The certified request at 13 GiB should finish its 23,319-unknown base solve and decline its larger 34,966-unknown reference mesh normally. The funded control calls the public single-mesh API for exactly that base mesh. Its normal outcome would be a publication with passing discrete quality gates. The validation threshold was a maximum complex amplitude difference of 1e-9 of the reference peak per polarization, and residual below 1e-10.

## Certified 15 GHz Linux channel

The normal certified, forced-Dense public runner on the Intel Xeon Platinum 8573C used 2 CPU cores, two BLAS threads and the Haswell kernel. It reached the first P1 reference solve requested by certification. At 2,104.93 seconds the observer recorded entry to the 23,319 LU. The process terminated by signal 11 before returning. The elapsed time was 2,106.17 seconds (35.1 minutes); process-tree peak RSS was 10.25 GiB against 13 GiB and the cgroup reported zero OOM kills. The Python fatal trace shows SciPy's `lu_factor` called from GHOST's `DenseFactor._factor_double`. The final fine-mesh memory refusal was never reached, and no final field was published.

Nine earlier polarization/mesh fields were present. I compared each complex array with the independently archived reference on the identical mesh digest. Their largest difference was 2.98e-15 of peak. The archived original working configuration had two additional fields from the P1 solve. Neither P1 field exists on this candidate run. Field arrays, the process exit, the actual binding, the stack and per-stage comparison are in `results/linux-haswell/`.

## Native Linux funded control

| Host and run | Outcome | Peak tree RSS | Elapsed |
| --- | --- | ---: | ---: |
| AMD EPYC 9V74, same reference mesh, 23,319 unknowns | Signal 11 inside the observed call to SciPy LU; no fields | 8.38 GiB | 325.5 s |
| Intel Xeon 6975P-C, 23,291 unknowns | Both fields computed; algebraic gate passed; excluded from same-mesh scoring | 8.87 GiB | 812.9 s |

Both runs resolved SciPy's LU to the wheel provider with SHA-256 `b2dfe24b9aa11cf1d1cec8edbca9423b50cfd186b486d59dd4efe45826261a98`, version `0.3.34.0.0`, 2 threads, native dispatch `SkylakeX`. For the AMD run, GHOST's normal panel grading generated the exact stored reference mesh. The harness checked the digest `878f141c41918e6bed97fc7220d6c6b977fa0bf020eb45970793e861e5ceb930` before assembly. The final instrumentation record is the entry into the 23,319 complex128 factorization. The external process monitor then recorded return code -11. The shell exit status was 245. No native stack trace was obtained for this run. This observation by itself cannot identify the crashing LAPACK instruction, attribute it to a specific upstream change, or show a regression from the older library on this CPU.

I initially disabled panel grading for the survey. That produced 28 fewer panels on the Intel run. The wrong fixture failed the harness's panel-count criterion even though the solve completed with a maximum residual of 2.35e-15. I restored the controller's actual base-mesh settings and added a digest check before LU. The Intel fields and the pre-correction harness result are retained separately from the matched comparison. The large-stock reference consists of field arrays from completed intermediate solves in a certified request that ultimately ended with a RAM refusal.

## Package-managed Linux distribution

The conda-forge environment pinned NumPy 2.4.6, SciPy 1.17.1 and OpenBLAS 0.3.34 with the OpenBLAS providers selected for both BLAS and LAPACK. SciPy's complex LU resolved to the pthread LP64 binary with SHA-256 `f1424288e9ac125331102c0150b66fbd244560987779552e0e97d5cfd9de572b`. The runner was a native AMD EPYC 7763. Its two-core grant used the Haswell kernel with two threads at the large LU calls.

Both 23,319 base-mesh polarizations completed. All 11 archived stage fields matched at the same mesh digests, with maximum complex error 3.60e-15 of peak. The 34,966-unknown fine reference then declined with a controlled MemoryError (18.85 GiB needed, 13 GiB requested and 12.85 GiB usable under live memory pressure). The monitored runner ended normally in 2,913 s with 10.19 GiB peak RSS. This certified request did not publish a final field. A separate funded 4,228-panel quadratic TE case published; its peak-normalized difference was 1.43e-15 and its residual was 2.74e-15.

The original CI status is red because the harness expected the literal string `13.00 GiB` in the refusal. Live admission reduced the available limit. The child's exit record, actual refusal and independent offline field comparison establish the numerical outcome. Original job status and logs were retained. On the same Intel Xeon 8573C and Haswell/two-thread dispatch where the wheel candidate failed, the managed Linux build then published both fields through the public specified-mesh solver. The mesh digest and both 23,319-unknown LU returns matched. Against the archived fields, TE differed by 1.34e-15 and TM by 1.32e-15 of peak. The maximum residual was 3.00e-15. The solve took 1,647.9 s and peaked at 8.89 GiB. Its positive algebraic gate and explicit single-mesh status distinguish this actual publication from the certified request's intermediate base fields. Data are in `results/managed-linux-funded/`.

The package-managed environment also changes how NumPy, SciPy and the main BLAS libraries are built, so this comparison does not isolate an upstream OpenBLAS source change.

## Managed desktop checks

All 121 repository GHOST tests passed on fresh Linux and Windows runners. On Linux the suite used the pinned desktop environment, the four shipped native library manifests/exports were verified, a numerical check exercised the native 2-D and body-of-revolution kernels, and the GRIM/GHOST interface opened and closed in offscreen mode. The bare Ubuntu runner needed the standard Qt graphics runtime, including EGL.

On a native Windows AMD EPYC 7763, a 3 GHz lossy magnetic pentagon certified on a 606-panel mesh. All 180 complex angles agreed with the stock distribution to 1.34e-15 TE and 2.38e-15 TM of peak, with both native GHOST far/table DLLs active. The managed provider selected Zen on this job. Its `_flapack.pyd` imports complex LU through `liblapack.dll`, which forwards it to a separate `openblas.dll`; the runtime check verified the actual DLL export and hash. These tests use the managed Windows Python 3.11 desktop lock; the primary Linux matched case used Python 3.13.18.

On Windows Server 2025, a separate EPYC 7763 runner using the pinned managed environment, Haswell dispatch and two threads attempted the full certified channel. It produced nine intermediate fields matching the archive within 1.21e-14 of peak. At the subsequent base stage, GHOST's existing `admit_spool` guard refused to allocate Dense's disk-residual workspace within the remaining budget. There was no 23,319 LU entry in the trace. The managed run took 1,980 s, peaked at 8.28 GiB, and did not publish a final field. The error is a controlled resource refusal. It provides no evidence of a Windows native crash or successful factorization at the target order. The small Windows suite and dielectric example remain valid. The immutable runner artifact ID was 16010464526, ZIP SHA-256 `c023e2713e56b629b28bab15e8d948476e48f01831fda0d0f11103f16fa3fa15`; raw fields and timed results are archived on the separate research branch `codex/ghost-managed-openblas-windows-qualification`.

A fresh Windows Server 2025 process on an EPYC 7763 also ran the public P1 specified-mesh control with the full 13 GiB request. Its preflight recorded the exact 23,319-panel reference digest. The same `admit_spool` guard refused the residual workspace before LU. Wall time was 239.1 s and peak process-tree RSS was 8.26 GiB. The checked artifact is ID 16011526845, SHA-256 `8ed45573a27eee72091737c9240100cd5689ccc557656b81fa095007ca1360c5`. Its terminal state is in `results/windows-specified/`. Neither Windows target attempt qualified the managed DLL at the large factorization order.

Windows managed evidence: `codex/ghost-managed-openblas-windows-qualification`, commit `4750515`, `audits/codex-2026-12-06/openblas-034-windows/`. [Windows reports, runtime evidence and archived fields](https://github.com/14cole/20261028_GRIM/tree/4750515/audits/codex-2026-12-06/openblas-034-windows)

The original project bootstrap uses a pip-managed `.venv`. Installing a separate provider alongside the existing SciPy wheel does not change where SciPy resolves LU. The managed environment uses distinct NumPy and SciPy builds as well as OpenBLAS. Project-wide adoption entails an installer and launcher decision, plus distribution testing on physical machines. The Linux native manifest also sets a glibc 2.35 minimum.

Linux managed evidence: `codex/ghost-openblas034-conda-2026-12-06`, commit `08ebfc9`, `audits/codex-2026-12-06/openblas034-conda/REPORT.md`. [Package locks, runtime bindings, suite and raw solves](https://github.com/14cole/20261028_GRIM/tree/08ebfc9/audits/codex-2026-12-06/openblas034-conda)

## Independent funded numerical control

The shipped two-dielectric shell/core example at 0.8 GHz, 180 angles, passed certified Automatic mesh refinement with forced Dense on both stock SciPy and the isolated wheel candidate. The final mesh had 124 panels and 248 unknowns. I compared the raw arrays directly. All 360 published complex values and all four base/fine per-polarization arrays were bit-identical. Both runs had condition estimate 798.12 and maximum residual 4.13e-14. The public small-matrix policy used one LU thread within a two-CPU grant. This covers ordinary field accuracy at small order. It does not establish large parallel LU reliability.

The six early native-hardware probes found four Xeon 6975P-C, one Xeon 8573C and one AMD EPYC 9V45. These probes stopped after reporting the CPU and are excluded from solver run counts. The small-control results and hardware probes are on branch `codex/ghost-openblas034-native-linux-2026-12-06` at `d03fa5d`. [Fields, mesh digests and check scripts](https://github.com/14cole/20261028_GRIM/tree/d03fa5d/audits/codex-2026-12-06/openblas034-native-linux)

## Recommendation

Keep the present release pins and launchers. Reject the isolated wheel substitution for deployment. Retain the locked conda-forge environment as a candidate: it passed on the affected Linux CPU and on the same Intel CPU where the wheel candidate failed. Windows passed the small numerical control and all tests, while both hosted large-mesh attempts stopped at normal RAM admission before LU. A source-level OpenBLAS cause has not been isolated.

For the next deployment decision, use the physical 32 GB Windows workstation. Run the managed, exact 23,319-panel specified mesh with normal automatic memory budgeting, capture both LU returns and compare all 360 amplitudes against the archive. Then run the full certified request and distinguish a certified result from a normal resource refusal. Record the live budget, scratch availability and peak RSS. If Windows completes the base solve and matches fields, the next decision is whether to ship the managed environment through the installer or maintain a separately built SciPy wheel that can pass the same workload. The latter is a separate binary requiring its own qualification.

This investigation measures reliability and numerical agreement. Elapsed times come from single runs with different hosts, packaging and terminal outcomes; they do not support a speedup claim. macOS and a physical 32 GB workstation were not tested. No further work on custom LU, thread caps or retry policy was performed in this dependency study.

## Reproduction and archived evidence

`PLAN.md` contains the stated criteria. `REPRODUCE.md` documents the isolated numerical control. `reference/sources.json` lists original blobs and digests. `results/funded-exact/` and `results/funded-different-mesh/` include process-tree samples, CPU model, package lists, per-call linkage and outcome. Source GitHub Actions artifact IDs and ZIP hashes sit beside the unpacked files.
