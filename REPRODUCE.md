# Frequency progress validation

This is data for an independent review. No automatic task, credential, benchmark or workflow is embedded in the board. Inspect the sources locally. Only use a private scratch folder. Leave the preserved Windows failure and the reviewer's work untouched.

## Source matrix

Use a clean disposable directory for each experiment. All pins refer to [14cole/20261028_GRIM](https://github.com/14cole/20261028_GRIM).

| Label | Relative solver directory | Exact source |
|---|---|---|
| main | `base` | `9031e3af37857db4cd78c330b57722d0f03885a4` exported from tools/GHOST |
| fix | `tools/GHOST` | `3769283ac2234fd4497ab18578458f3d67334556` |
| pr79 | `p79/tools/GHOST` | `8c343ea738e8a641ecd64e946611808c2e3b58e6` |
| both | `combo/tools/GHOST` | Same PR head plus [frequency-progress.patch](frequency-progress.patch) |
| Geometry panel | `shapes.py` | `7d27d89f497668007a9513abaaad9aaff39474e6:orchestration/tools/portfolio/shapes.py` |

Patch SHA-256 `34ddc380b97cbcdfbf73b00357a5bbbb3825c10053b7222fcbb078c78043d85c`. Panel SHA-256 `18747814bf8d8fd354fd8a82f35f7e2270cb4036ce410b09acf4f03df6da0d83`. Use an independent Git root for the combination. Apply from its repository root. Verify the four exact execution module hashes with [verify_sources.py](verify_sources.py). Confirm the new test is present on both candidates and absent in both baselines. The whole suite is run from the respective tools/GHOST directory with `python -B -m unittest discover -s tests`. A new source root is needed for each variant. Do not run from an active agent checkout.

## Linux reproduction

The Linux research harness uses fork-independent spawned workers and a process group per invocation. The watchdog terminates that invocation if it outlives its deadline. These harnesses are for Linux only. They depend on the existing GHOST Python and native environment. No new packages are required on the test host. Set `PYTHONDONTWRITEBYTECODE=1`, `GHOST_2D_MIRROR_LU=0`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`. Set PYTHONPATH to the pinned panel directory only. Put the Python files next to the source directories listed above. Use a fresh directory for each step because the loggers append. Preserve failures. Timings include interpreter startup in wall time and exclude imports in the inner request timer. CPU and RAM grants inside GHOST remain unchanged.

1. Run `python pairs.py main` and `python pairs.py pr79` with empty bytecode caches. Each script alternates the lead member of each pair. The 70 s watchdog covers a full invocation. The public result modules remain untouched. The lower-level pool test deliberately requires a completely returned set with no deferrals. Its nonzero exits on incompletely admitted worker batches are scored separately. Preserve the matching stderr categories. The first main series preceded the automated source check. Its candidate file was verified against the commit before publication.
2. For warm-import runs precompile the ghost_backend trees once using the same interpreter with `python -m compileall -q` on each tree. Run `python challenge.py pressure` and then `python challenge.py exception` in one private directory. The first generates a baseline field array for local comparison. Do not distribute that generated solution. These runs use a 36 s process watchdog. They ran alongside unit tests. Durations demonstrate the wait mechanism, not unconstrained performance. `lag` holds the original feeder until close and uses only genuine reports. `burst` additionally issues 20,000 terminal updates with 1 KiB of text per worker before solving. With no listener the candidate intentionally supplies no reporting function. The baseline-only rescue drains the pressure cases after one second. The fixed path receives no rescue thread.
3. Separately run `python paired_desktop.py main` and `python paired_desktop.py pr79` in a new precompiled tree. These commands exercise the public run_fresh path for 2D requests. They use the same native settings as the pool cases for retries, plus fully automatic four-frequency sweeps on 5 GiB. The BoR control uses the shared pool directly, two frequencies, an 8 GiB budget and 16 modes. The word desktop denotes API coverage. All runs here are Linux CPU.
4. To check the published tables offline, run `python -B verify_results.py` here. Only the standard library is needed. The verifier reads the published facts, checks pair completeness, hashes, field counts, watchdog returns and control expectations, and prints the medians. It does not re-solve. Compare results with [summary.json](results/summary.json). For a fresh reproduction, keep the same file names in a separate results directory.

## Next native validation

Keep G2D-0006 blocked. Use only a new, separately authorized trial after review. Run the cross-platform tests on both pins with the candidate. Include the no-listener API and a slow GUI callback, independent worker failure, cancellation, recovery, and a full repeated automatic adaptive request. Use a finite external watchdog and verified process-tree cleanup, instrument the actual Windows handle before assigning causality, preserve all failed attempts and never substitute a rerun for B3. Verify all outputs against clean matched runs. No change to precision, memory admission, numerical gates or scheduling is part of this candidate.

## Repeated-client control

Use the precompiled trees. With the selected solver folder and panel on PYTHONPATH, run `python repeat.py base` and then `python repeat.py tools/GHOST` with a separate 75 s external watchdog on each. This changes only the listener between the eight consecutive calls in each interpreter. Append stdout to sequence.jsonl. The test checks the same field ordering via a digest, counts descriptors in /proc/self/fd after garbage collection and verifies no Python worker or extra thread remains after a call. This short check cannot establish stability over an unlimited number of sweeps.

The results here label the first pair series pool-main and pool-pr79 and the second series api-main and api-pr79. The .jsonl files retain both arms. Version 0 is the baseline for that pair, 1 adds the change. The deferrals table retains the memory reasons for every pool-only nonzero exit without local tracebacks. The summary verifier expects this exact observed matrix of pass and deferral counts. Other machines can give different admission outcomes. Preserve those differences separately.
