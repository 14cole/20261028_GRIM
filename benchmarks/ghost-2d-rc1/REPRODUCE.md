# Reproduction

## Verify the published tables

Run `python3 -I q/verify.py` in this directory. It checks the file inventory, recomputes paired medians and compares counts, fingerprints, thresholds, physics and control records using the standard library. It cannot certify the original measurements or regenerate fields from hashes. Read the miss counts even when verification succeeds.

## Fresh local replay

Use a disposable copy of this directory. Retain the original record for comparison. Supply an existing checkout in `REPO` with the two commits fetched and set `P` to the absolute Python executable. On Linux with NumPy, SciPy and binutils installed, run the following from that copy.

```bash
set -euo pipefail
mkdir stock rc
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4:tools/GHOST | tar -x -C stock
git -C "$REPO" archive bd2e6563600aaa0f3db27dfc3a260e74fa3f165f:tools/GHOST | tar -x -C rc
export P
bash replay.sh
```

This rewrites the tables in the **copy** and puts raw data and logs outside the published inventory. The final data check intentionally skips the old publication hashes. Use an empty scratch directory for each replay. Any missing or failed run invalidates the corresponding paired result. No installer or external compute service is required. Leave experimental environment variables unset. The harness fixes the validation draws for repeatability, uses the normal fit seed unless marked seed1 or seed2, and installs read-only observation hooks for mesh and solution capture. The only injected faults are the explicit guard and kernel tests. The packaged geometry and dense audit helpers come from the pinned [0072 study](https://github.com/14cole/20261028_GRIM/tree/5c5c378061d3f24722961950123d0bfdc8fc8a18/research/g2d-0072) and its predecessors. Dormant prototype imports and alternate runners were omitted. The harness uses the stock entry point in each solver tree.

The replay is serial for portability. The publication used four available CPUs. The 192 single-thread timing runs used two lanes, one process per lane and one pinned CPU per process. The other two CPUs ran independent checks. Three pairs alternated process order with the starting arm balanced by case and policy. Wall time surrounds the entire child process. Process CPU, assembly, factorization and peak resident memory are recorded separately. Other timings, including instrumented all-row captures, are diagnostic. Compare within the same block. Do not add process peaks or treat two concurrent paths as a desktop workload. The two three-frequency sweeps each have a separate set of three reverse-order pairs because other checks shared the host during the initial set.

## Measurement details

- Three hundred sixty-one incident angles per monostatic request, 0° through 360° inclusive, VV and HH. Each full audit checks 722 columns, including the repeated endpoint. Solve batches are 256 and 105. Mesh fingerprints include nodes, element indices and material flags. The 2 GiB policy is common to both arms. The reference is main with dense LU, a 5 GiB allowance and direct right-hand sides. See `challenge/run.py` for both backward errors. All-row audits compare the returned solutions with the original dense matrix. They measure more than sampled production diagnostics.
- Complex discrepancy is absolute field difference divided by the reference peak for the same polarization. Magnitude and wrapped phase use the complex ratio for reference levels at least −80 dB. Below that level the metric is absolute complex error divided by peak. Phase has no defined value at zero. The proposed 0.00001 dB and 0.00001° study stays observational.
- The series uses an independently evaluated cylindrical expansion at 1 GHz. Increasing the series order from 24 to 32 moves the reference by less than 1e−13. The bistatic tests compare reciprocity defects and the extrema of scattering divided by extinction over 24 incidences, 360 observations and two polarizations. Lossy objects can absorb energy. The reported deltas measure the change relative to dense.
- For spot checks use `"$P" q/harness.py hard 0` and `"$P" q/harness.py hard 1` after extraction. The `project` and `tile` groups deliberately force those routes. No accuracy limit is relaxed. Scripts refuse to overwrite numerical dumps. The two guards in `q/resources.sh` and cancellation case require the insert reference from `audit 1`. Full replay uses both lanes.

## Artifacts

For x86-64 Linux, the two changed C sources use GCC 14.2.0 with `-O3 -std=c99 -ffp-contract=off -shared -fPIC` and `-lm`. Windows DLLs were cross-built on Linux with Zig 0.13.0 cc, `-target x86_64-windows-gnu -march=x86_64 -O3 -ffp-contract=off -std=c99 -shared -s` and `-lm`. The four-byte PE timestamp at the PE header offset plus eight is set to zero. Rebuilds were compared on the build host. Exact output may depend on toolchain and flags. Use the **per-library** SHA-256 values on the tagged sources and binaries. The inherited Linux top-level source_commit field is historical and does not describe all current files. Export inspection does not substitute for loading the DLLs and measuring a native Windows run.
