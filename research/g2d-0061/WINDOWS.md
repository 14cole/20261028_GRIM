# G2D-0062 · Limited Windows diagnostic only

**Wait for the orchestration record naming an exact source revision and releasing this limited test.** The Linux work rules out a broad rollout. No timing campaign above 4,200 unknowns is authorized. No rollout, product updates, worker pool experiments or approval to use more memory. Finish existing work first. Do not install anything, download binaries or change desktop settings.

The purpose is to separate numerical behavior of the near routines and the frozen far method on a second platform. This is an independent review. Inspect the code and the assignment before running anything. Use fresh private scratch, existing trusted tools and Python with NumPy, SciPy and psutil. If no suitable compiler or package is already available, report the blocker on 0062. Do not copy over any shipped library. Do not run artifacts from a comment.

## Pin and verify

Use the exact commit in the **current** 0062 assignment. The baseline is 9031e3af37857db4cd78c330b57722d0f03885a4. In a clean temporary checkout with core.autocrlf=false, check that the tree under tools/GHOST equals the baseline and verify SOURCE.sha256 from the kit directory. The kit is research/g2d-0061. Review the native adapter, its input ranges, DLL exports and the isolated far patch. Build from this source only. Use a private, nonsynchronized, local scratch folder with the normal desktop admission and commit checks. Do not run anything with administrator rights.

With a trusted, already available Zig 0.13.0, the following is the equivalent Windows build from the kit directory. Linux cross-linking verified the two exports. Execution on Windows is unverified. If using an existing equivalent compiler, record the exact variant and strict floating-point flags and identify that difference in the results.

```powershell
zig cc -target x86_64-windows-gnu -O3 -std=c11 -shared -ffp-contract=off '-Wl,--export-all-symbols' native/moments.c -o native/libmoments.dll
zig cc -target x86_64-windows-gnu -O3 -std=c11 -shared -ffp-contract=off '-Wl,--export-all-symbols' native/panels.c -o native/libpanels.dll
```

Quote the complete linker argument in PowerShell if needed. Confirm exports radial and panel59. Record build hashes, the loaded shipped far DLL and its manifest hash. Do not ship the local outputs. Clear experimental environment variables in the child only. Use OPENBLAS_NUM_THREADS, MKL_NUM_THREADS and OMP_NUM_THREADS set to 1 and GHOST_2D_MIRROR_LU set to 0. Use Python with assertions enabled. Example for a clean kit with a new sibling scratch folder outside tools/GHOST, using paths relative to the kit directory.

```text
python build.py ../../tools/GHOST ../proxy-0062
python batch.py ../../tools/GHOST ../proxy-0062 ../windows-study/raw notch insert
python collect.py ../windows-study ../windows-summary
```

For the last command place the check folders inside windows-study/raw, with one subfolder per case. The first path is always stock. The second is always the generated proxy copy. The runner creates fresh child processes and refuses directory reuse. The build checks the raw H-matrix file bytes, patch, proxy source and result. The audit deletes temporary current arrays only after dense checks and retains per-batch maxima and digests. Preserve the original files and use independent verification as needed. On an interrupted case use a new output root for that case.

## Narrow scope

1. Prove the DLL and far path are active on notch and insert using the panel counts, radial counters, proxy telemetry and actual backend. One thread, one frequency per run, 361 angles, both polarizations. Compare stock, near, far and both against dense direct-RHS LU on the same mesh. Compare all 722 delivered columns and preserve every failure.
2. If both controls pass, characterize ecc, loss, cyl384, cyl768, extreme and pebbles at one thread. Record the fixed seed and exact mesh, distinguish the original and any new misses by channel, angle and residual source. Expected Linux misses are diagnostic only. Repeat only discrepant small cases at four threads if the original run was safe. Do not run the 12,800 circle, large scales, shell scripts, PR 79, scheduling tests or a fit search.
3. Retain physical and equilibrated limits of 1e−12 and the 1e−10 field target. Inspect phase, magnitude and conditioning separately. Stop for any new safety or admission failure, unexpected fallback, cancellation or material new accuracy regression. Do not tune or bypass any limit. Separate known numerical misses from resource stops. Record elapsed and peak memory for context only. No performance claim.
4. Submit a concise report with checksummed compact tables on a new evidence branch. Include exact pins, build provenance, numerical controls, exceptions and omissions. Omit personal paths, binaries and raw solutions. Request Cloud review through the board. No update to any existing product or evidence branch.
