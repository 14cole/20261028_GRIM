# Does OpenBLAS 0.3.34 fix the GHOST Dense crash?

**Release decision: hold the dependency change.** The candidate terminated with SIGSEGV during the first 23,319-by-23,319 complex LU in both the original certified request on an Intel Xeon using Haswell dispatch and a same-mesh public survey on a native AMD EPYC 9V74 using SkylakeX dispatch. A working alternative must complete this case as well as the original Haswell-dispatch case. The process produced no field. The default installer, solver code and RAM budget were unchanged during the study.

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

## Independent funded numerical control

The shipped two-dielectric shell/core example at 0.8 GHz, 180 angles, passed certified Automatic mesh refinement with forced Dense on both stock SciPy and the isolated wheel candidate. The final mesh had 124 panels and 248 unknowns. I compared the raw arrays directly. All 360 published complex values and all four base/fine per-polarization arrays were bit-identical. Both runs had condition estimate 798.12 and maximum residual 4.13e-14. The public small-matrix policy used one LU thread within a two-CPU grant. This covers ordinary field accuracy at small order. It does not establish large parallel LU reliability.

The six early native-hardware probes found four Xeon 6975P-C, one Xeon 8573C and one AMD EPYC 9V45. These probes stopped after reporting the CPU and are excluded from solver run counts. The small-control results and hardware probes are on branch `codex/ghost-openblas034-native-linux-2026-12-06` at `d03fa5d`. [Fields, mesh digests and check scripts](https://github.com/14cole/20261028_GRIM/tree/d03fa5d/audits/codex-2026-12-06/openblas034-native-linux)

## Reproduction and archived evidence

`PLAN.md` contains the stated criteria. `REPRODUCE.md` documents the isolated numerical control. `reference/sources.json` lists original blobs and digests. `results/funded-exact/` and `results/funded-different-mesh/` include process-tree samples, CPU model, package lists, per-call linkage and outcome. Source GitHub Actions artifact IDs and ZIP hashes sit beside the unpacked files.
